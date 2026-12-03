"""Run separately: python -m app.worker. The database owns queue and checkpoints."""

import asyncio
import json
import logging
import os
import re
import signal
import socket
import time
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import and_, func, or_, select

from .db import (
    Agent,
    AgentConfig,
    Approval,
    Artifact,
    Job,
    Membership,
    Run,
    Task,
    ToolCallRecord,
    User,
    WorkerHeartbeat,
    now,
    transaction,
)
from .providers import DeterministicDemoProvider, Final, NeedInput, ToolCalls
from .plugins.contracts import PluginError
from .plugins.runtime import build_plan, check_plan, read_data
from .services import change_status, digest, event
from .storage import save_file

LOG = logging.getLogger("linkstar.worker")
WORKER_ID = f"{socket.gethostname()}:{os.getpid()}:{uuid4().hex[:8]}"
STEP_LABELS = [
    "核对输入与岗位权限",
    "读取授权演示资料",
    "生成并校验结构化成果",
    "保存文件并提交真人验收",
]


def heartbeat():
    with transaction() as db:
        row = db.get(WorkerHeartbeat, WORKER_ID)
        if row:
            row.observed_at = now()
        else:
            db.add(WorkerHeartbeat(id=WORKER_ID, observed_at=now()))


def claim_job(owner=WORKER_ID):
    with transaction() as db:
        job = db.scalar(
            select(Job)
            .where(
                or_(
                    and_(Job.status == "queued", Job.available_at <= now()),
                    and_(Job.status == "running", Job.lease_until < now()),
                )
            )
            .order_by(Job.available_at, Job.created_at)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if not job:
            return None
        job.status, job.lease_owner = "running", owner
        job.lease_until = now() + timedelta(seconds=30)
        job.fencing_token += 1
        job.attempts += 1
        return job.id, job.fencing_token, owner


def guarded_job(db, claim):
    job_id, token, owner = claim
    job = db.scalar(select(Job).where(Job.id == job_id).with_for_update())
    if (
        not job
        or job.status != "running"
        or job.fencing_token != token
        or job.lease_owner != owner
        or job.lease_until <= now()
    ):
        return None
    return job


def permitted(db, task):
    user = db.get(User, task.created_by)
    member = db.scalar(
        select(Membership).where(
            Membership.user_id == task.created_by, Membership.org_id == task.org_id
        )
    )
    agent = db.get(Agent, task.assigned_agent_id)
    return bool(
        user
        and not user.disabled
        and member
        and agent
        and agent.enabled
        and member.role in {"owner", "operator", "supervisor"}
        and (member.role == "owner" or task.department_key in member.department_scopes)
    )


def process_claim(claim):
    # Read frozen request and authorize without holding a row lock during model/tool work.
    with transaction() as db:
        job = db.get(Job, claim[0])
        run = db.get(Run, job.run_id)
        task = db.get(Task, run.task_id)
        if task.status in {"cancelled", "cancelling"}:
            result = {"cancel": True}
        elif not permitted(db, task):
            result = {"error": "PERMISSION_REVOKED"}
        else:
            step = run.checkpoint.get("step", 0)
            request = {
                "template_key": task.template_key,
                "input": task.input,
                "execution_plan": task.execution_plan,
            }
            checkpoint = dict(run.checkpoint)
            config = db.get(AgentConfig, run.agent_config_id).config
            org_id, attempt = task.org_id, run.attempt
            result = None
    if result is None:
        try:
            if not request["execution_plan"]:
                # Old queued tasks acquire a visible v1 binding once; never fabricate past versions.
                with transaction() as db:
                    adopted = db.scalar(
                        select(Task).where(Task.id == task.id).with_for_update()
                    )
                    if not adopted.execution_plan:
                        adopted.execution_plan = build_plan(
                            db, adopted.org_id, adopted.template_key, legacy=True
                        ).model_dump()
                        event(db, adopted.org_id, "plugin.legacy.adopted", adopted)
                    request["execution_plan"] = adopted.execution_plan
            with transaction() as db:
                check_plan(
                    db, org_id, request["template_key"], request["execution_plan"]
                )
            max_models = min(
                int(os.getenv("TASK_MAX_MODEL_CALLS", "12")),
                config.get("max_model_calls", 12),
            )
            max_tools = min(
                int(os.getenv("TASK_MAX_TOOL_CALLS", "20")),
                config.get("max_tool_calls", 20),
            )
            if checkpoint.get("model_calls", 0) >= max_models and step in {1, 2}:
                raise ValueError("MODEL_CALL_LIMIT")
            if step == 0:
                if request["input"].get("missing_language"):
                    result = {"waiting": "缺少目标语言，请补充 language"}
                else:
                    result = {"next_step": 1}
            elif step == 1:
                if request["input"].get("simulate_failure") and attempt == 1:
                    raise ValueError("DEMO_REQUESTED_FAILURE")
                reply = asyncio.run(DeterministicDemoProvider().generate(request))
                if not isinstance(reply, ToolCalls):
                    raise ValueError("UNEXPECTED_MODEL_REPLY")
                if checkpoint.get("tool_calls", 0) + len(reply.calls) > max_tools:
                    raise ValueError("TOOL_CALL_LIMIT")
                call = reply.calls[0]
                if call.name not in config["tools"]:
                    raise ValueError("TOOL_NOT_ALLOWED")
                with transaction() as db:
                    fresh_task = db.get(Task, task.id)
                    if not permitted(db, fresh_task) or fresh_task.status in {
                        "cancelled",
                        "cancelling",
                    }:
                        raise ValueError("PERMISSION_REVOKED_OR_CANCELLED")
                    tool_result = read_data(
                        db,
                        org_id,
                        request["template_key"],
                        request["execution_plan"],
                        call.name,
                        call.arguments,
                    )
                result = {
                    "next_step": 2,
                    "tool_result": tool_result,
                    "tool": call.model_dump(),
                    "model_calls": 1,
                    "tool_calls": 1,
                }
            elif step == 2:
                request["tool_result"] = checkpoint["tool_result"]
                reply = asyncio.run(DeterministicDemoProvider().generate(request))
                if isinstance(reply, NeedInput):
                    result = {"waiting": "; ".join(reply.questions)}
                elif isinstance(reply, Final):
                    result = {
                        "next_step": 3,
                        "final": reply.model_dump(),
                        "model_calls": 1,
                    }
                else:
                    raise ValueError("FINAL_REQUIRED")
            elif step == 3:
                result = {"finish": checkpoint["final"]}
            else:
                raise ValueError("CHECKPOINT_INVALID")
        except Exception as exc:
            # Only a bounded code is persisted; provider payloads/secrets never enter logs.
            result = {
                "error": str(exc)[:100]
                if isinstance(exc, ValueError)
                and re.fullmatch(r"[A-Z][A-Z0-9_]{2,80}", str(exc))
                else type(exc).__name__
            }

    with transaction() as db:
        # Consistent mutation lock order: task -> job -> organization cursor.
        candidate = db.get(Job, claim[0])
        candidate_run = db.get(Run, candidate.run_id)
        task = db.scalar(
            select(Task).where(Task.id == candidate_run.task_id).with_for_update()
        )
        job = guarded_job(db, claim)
        if job is None:
            return False  # A reclaimed job's old owner cannot write anything.
        run = db.get(Run, job.run_id)
        task = db.scalar(select(Task).where(Task.id == run.task_id).with_for_update())
        if "error" not in result and "cancel" not in result:
            try:
                check_plan(db, task.org_id, task.template_key, task.execution_plan)
            except PluginError as exc:
                result = {"error": str(exc)}
        if task.status in {"cancelled", "cancelling"} or result.get("cancel"):
            if task.status != "cancelled":
                change_status(db, task, "cancelled")
            run.status, job.status = "cancelled", "done"
        elif not permitted(db, task) or "error" in result:
            code = result.get("error", "PERMISSION_REVOKED")
            change_status(db, task, "failed", code)
            run.status, run.error, job.status = "failed", {"code": code}, "done"
        elif "waiting" in result:
            if task.status == "queued":
                change_status(db, task, "running")
            change_status(db, task, "waiting_input", result["waiting"])
            run.status, job.status = "waiting_input", "paused"
        else:
            if task.status == "queued":
                change_status(db, task, "running")
            run.status = "running"
            step = run.checkpoint.get("step", 0)
            event(
                db,
                task.org_id,
                "task.step.started",
                task,
                step=step,
                label=STEP_LABELS[step],
            )
            if "tool" in result:
                call = result["tool"]
                event(db, task.org_id, "tool.started", task, name=call["name"])
                db.add(
                    ToolCallRecord(
                        org_id=task.org_id,
                        run_id=run.id,
                        call_id="inspect-1",
                        tool_name=call["name"],
                        arguments=call["arguments"],
                        result=result["tool_result"],
                        status="completed",
                    )
                )
                event(
                    db,
                    task.org_id,
                    "tool.completed",
                    task,
                    name=call["name"],
                    rows=len(result["tool_result"]["data"]),
                )
            if "finish" in result:
                final = result["finish"]
                version = (
                    db.scalar(
                        select(func.max(Artifact.version)).where(
                            Artifact.task_id == task.id,
                            Artifact.kind == task.template_key,
                        )
                    )
                    or 0
                ) + 1
                artifact = Artifact(
                    org_id=task.org_id,
                    task_id=task.id,
                    kind=task.template_key,
                    version=version,
                    title=final["content"]["title"],
                    content=final["content"],
                    source_refs=final["source_refs"],
                    validation={
                        "passed": True,
                        "mode": "deterministic_demo",
                        "execution_plan": task.execution_plan,
                    },
                )
                db.add(artifact)
                db.flush()
                export = {
                    "artifact_id": str(artifact.id),
                    "task_id": str(task.id),
                    "version": version,
                    "data_mode": "demo",
                    "model_mode": "demo",
                    "execution_plan": task.execution_plan,
                    **final,
                }
                save_file(
                    db,
                    org_id=task.org_id,
                    owner_id=task.created_by,
                    task_id=task.id,
                    artifact_id=artifact.id,
                    name="linkstar-demo-package.json",
                    mime="application/json",
                    data=json.dumps(export, ensure_ascii=False, indent=2).encode(),
                )
                markdown = f"# {artifact.title}\n\n> 合成数据 / 演示模型 / 未执行任何外部动作\n\n```json\n{json.dumps(final['content'], ensure_ascii=False, indent=2)}\n```\n"
                save_file(
                    db,
                    org_id=task.org_id,
                    owner_id=task.created_by,
                    task_id=task.id,
                    artifact_id=artifact.id,
                    name="linkstar-demo-package.md",
                    mime="text/markdown",
                    data=markdown.encode(),
                )
                db.add(
                    Approval(
                        org_id=task.org_id,
                        task_id=task.id,
                        artifact_id=artifact.id,
                        payload_hash=digest(
                            {
                                "id": str(artifact.id),
                                "version": version,
                                "content": artifact.content,
                            }
                        ),
                        expires_at=now() + timedelta(days=7),
                    )
                )
                event(
                    db,
                    task.org_id,
                    "artifact.created",
                    task,
                    artifact_id=str(artifact.id),
                    title=artifact.title,
                )
                event(
                    db,
                    task.org_id,
                    "approval.requested",
                    task,
                    artifact_id=str(artifact.id),
                )
                change_status(db, task, "in_review")
                run.status, job.status = "completed", "done"
                run.checkpoint = {**run.checkpoint, "step": 4}
            else:
                cp = {**run.checkpoint, "step": result["next_step"]}
                for key in ["tool_result", "final"]:
                    if key in result:
                        cp[key] = result[key]
                for key in ["model_calls", "tool_calls"]:
                    cp[key] = cp.get(key, 0) + result.get(key, 0)
                run.checkpoint = cp
                job.status = "queued"
                job.available_at = now() + timedelta(seconds=0.5)
            event(
                db,
                task.org_id,
                "task.step.completed",
                task,
                step=step,
                label=STEP_LABELS[step],
            )
        job.lease_owner, job.lease_until = None, None
    return True


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    LOG.info("Independent demo worker started")
    while not stopping:
        heartbeat()
        claim = claim_job()
        if claim:
            try:
                process_claim(claim)
            except Exception:
                LOG.error(
                    "Job execution interrupted; lease will recover job_id=%s", claim[0]
                )
        else:
            from .knowledge import claim_sync, process_sync

            knowledge_claim = claim_sync()
            if knowledge_claim:
                try:
                    process_sync(knowledge_claim, heartbeat)
                except Exception:
                    LOG.error("Document sync interrupted; its lease will recover")
            else:
                from .knowledge_collections import claim_summary, process_summary

                summary_claim = claim_summary()
                if summary_claim:
                    try:
                        process_summary(summary_claim, heartbeat)
                    except Exception:
                        LOG.error(
                            "Knowledge model call interrupted; review before retry"
                        )
        time.sleep(0.5)


if __name__ == "__main__":
    main()
