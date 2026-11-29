import hashlib
import json
from collections import Counter
from datetime import timedelta
from uuid import UUID

from sqlalchemy import func, select, text

from .auth import fail
from .db import (
    Agent,
    AgentConfig,
    AuditEvent,
    Department,
    Job,
    Organization,
    Run,
    Task,
    TaskEvent,
    WorkerHeartbeat,
    now,
)
from .schemas import TaskView
from .plugins.contracts import PluginError, Strategy
from .plugins.registry import REGISTRY
from .plugins.runtime import build_plan

TEMPLATES = {
    p.template: (p.manifest.departments[0], p.role, p.manifest.name)
    for p in REGISTRY.all()
    if isinstance(p, Strategy) and p.default
}
TERMINAL = {"succeeded", "failed", "cancelled"}


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            default=str,
        ).encode()
    ).hexdigest()


def event(db, org_id, event_type, task=None, **payload):
    org = db.scalar(
        select(Organization).where(Organization.id == org_id).with_for_update()
    )
    org.event_cursor += 1
    ev = TaskEvent(
        org_id=org_id,
        org_seq=org.event_cursor,
        task_id=task.id if task else None,
        type=event_type,
        payload=payload,
    )
    db.add(ev)
    return ev


def audit(db, identity, action, target, request_id, **details):
    db.add(
        AuditEvent(
            org_id=identity.member.org_id,
            actor_id=identity.user.id,
            action=action,
            target_ref=str(target),
            request_id=request_id,
            details=details,
        )
    )


def visible_tasks(identity):
    conditions = [Task.org_id == identity.member.org_id]
    if identity.member.role != "owner":
        conditions.append(Task.department_key.in_(identity.member.department_scopes))
    return conditions


def get_task(db, identity, task_id, lock=False):
    query = select(Task).where(Task.id == task_id, *visible_tasks(identity))
    if lock:
        query = query.with_for_update()
    task = db.scalar(query)
    if not task:
        fail(404, "NOT_FOUND", "任务不存在或无权访问")
    return task


def require_write(identity, task):
    if not identity.can_write(task.department_key):
        fail(403, "FORBIDDEN", "当前角色没有此部门的操作权限")


def check_revision(entity, expected):
    if entity.revision != expected:
        fail(409, "REVISION_CONFLICT", "内容已更新，请刷新后重试")


def change_status(db, task, status, reason=None):
    transitions = {
        "queued": {"running", "cancelling", "failed"},
        "running": {
            "waiting_input",
            "waiting_dependencies",
            "waiting_approval",
            "in_review",
            "failed",
            "cancelling",
        },
        "waiting_input": {"queued", "cancelling"},
        "waiting_dependencies": {"queued", "failed", "cancelling"},
        "waiting_approval": {"queued", "failed", "cancelling"},
        "in_review": {"succeeded", "queued", "waiting_input", "failed", "cancelling"},
        "failed": {"queued"},
        "cancelling": {"cancelled"},
    }
    if status not in transitions.get(task.status, set()):
        fail(409, "STATE_CONFLICT", "当前任务状态不允许此转换")
    previous = task.status
    task.status, task.blocked_reason = status, reason
    task.revision += 1
    task.updated_at = now()
    event(
        db,
        task.org_id,
        "task.status.changed",
        task,
        previous=previous,
        status=status,
        revision=task.revision,
        reason=reason,
    )


def enqueue(db, task, attempt=1, checkpoint=None):
    if not task.execution_plan:
        task.execution_plan = build_plan(
            db, task.org_id, task.template_key, legacy=True
        ).model_dump()
    run = Run(
        org_id=task.org_id,
        task_id=task.id,
        agent_config_id=UUID(task.config_snapshot_refs["agent_config_id"]),
        attempt=attempt,
        checkpoint=checkpoint or {},
    )
    db.add(run)
    db.flush()
    db.add(Job(org_id=task.org_id, run_id=run.id))
    return run


def create_task(db, identity, body, key, request_id):
    if not key or len(key) > 128:
        fail(422, "IDEMPOTENCY_REQUIRED", "需要长度不超过 128 的 Idempotency-Key")
    department, role, _ = TEMPLATES[body.template_key]
    if not identity.can_write(department):
        fail(403, "FORBIDDEN", "没有此部门的任务创建权限")
    lock_key = int(digest([str(identity.user.id), key])[:15], 16)
    db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": lock_key})
    canonical = {
        "template_key": body.template_key,
        "goal": body.goal,
        "input": body.input,
    }
    if body.strategy_id is not None:
        canonical["strategy_id"] = body.strategy_id
    if body.connector_id is not None:
        canonical["connector_id"] = body.connector_id
    if body.strategy_config:
        canonical["strategy_config"] = body.strategy_config
    body_hash = digest(canonical)
    previous = db.scalar(
        select(Task).where(
            Task.org_id == identity.member.org_id,
            Task.created_by == identity.user.id,
            Task.dedup_key == key,
        )
    )
    if previous:
        if previous.request_hash != body_hash:
            fail(409, "IDEMPOTENCY_CONFLICT", "相同幂等键对应的任务内容不同")
        return previous
    # M1 only consumes synthetic records. Unknown data/authorization inputs are rejected.
    allowed = {
        "product_key",
        "language",
        "market",
        "duration_seconds",
        "candidate_limit",
        "simulate_failure",
        "missing_language",
    }
    if set(body.input) - allowed:
        fail(422, "INPUT_UNSUPPORTED", "M1 仅支持界面列出的演示输入字段")
    from .providers import DemoInput
    from pydantic import ValidationError

    try:
        DemoInput.model_validate(body.input)
    except ValidationError:
        fail(422, "INPUT_INVALID", "输入字段类型或范围无效")
    try:
        plan = build_plan(
            db,
            identity.member.org_id,
            body.template_key,
            body.strategy_id,
            body.connector_id,
            body.strategy_config,
        )
    except PluginError as exc:
        fail(422, str(exc), "插件未启用、参数无效或与当前任务不兼容")
    role = REGISTRY.get(plan.strategy.id).role
    agent = db.scalar(
        select(Agent).where(
            Agent.org_id == identity.member.org_id,
            Agent.role_key == role,
            Agent.enabled.is_(True),
        )
    )
    if not agent:
        fail(503, "AGENT_UNAVAILABLE", "岗位已停用或未配置")
    task = Task(
        org_id=identity.member.org_id,
        goal=body.goal,
        template_key=body.template_key,
        department_key=department,
        assigned_agent_id=agent.id,
        created_by=identity.user.id,
        input=body.input,
        dedup_key=key,
        request_hash=body_hash,
        config_snapshot_refs={"agent_config_id": str(agent.active_config_id)},
        execution_plan=plan.model_dump(),
    )
    db.add(task)
    db.flush()
    enqueue(db, task)
    event(
        db,
        task.org_id,
        "task.created",
        task,
        goal=task.goal,
        data_mode="demo",
        model_mode="demo",
        strategy_id=plan.strategy.id,
        connector_id=plan.connector.id,
    )
    audit(db, identity, "task.create", task.id, request_id)
    return task


def worker_online(db):
    return bool(
        db.scalar(
            select(func.count())
            .select_from(WorkerHeartbeat)
            .where(WorkerHeartbeat.observed_at > now() - timedelta(seconds=20))
        )
    )


def snapshot(db, identity):
    # Caller starts a REPEATABLE READ transaction to align snapshot entities and cursor.
    org = db.get(Organization, identity.member.org_id)
    tasks = list(db.scalars(select(Task).where(*visible_tasks(identity))))
    query = (
        select(Agent)
        .where(Agent.org_id == org.id)
        .order_by(Agent.created_at, Agent.role_key)
    )
    if identity.member.role != "owner":
        query = query.where(Agent.department_key.in_(identity.member.department_scopes))
    online = worker_online(db)
    agents = []
    for agent in db.scalars(query):
        own = [t for t in tasks if t.assigned_agent_id == agent.id]
        counts = Counter(t.status for t in own)
        if not agent.enabled or not online:
            status = "offline"
        elif counts["failed"] or counts["needs_reconciliation"]:
            status = "needs_attention"
        elif counts["waiting_approval"]:
            status = "needs_approval"
        elif counts["running"] or counts["cancelling"]:
            status = "working"
        elif counts["in_review"]:
            status = "review"
        elif counts["waiting_input"] or counts["queued"]:
            status = "waiting"
        else:
            status = "idle"
        active = next((t for t in own if t.status not in TERMINAL), None)
        config = db.get(AgentConfig, agent.active_config_id)
        agents.append(
            dict(
                id=agent.id,
                role_key=agent.role_key,
                name=agent.name,
                department_key=agent.department_key,
                supervisor_id=agent.supervisor_id,
                enabled=agent.enabled,
                active_config_id=agent.active_config_id,
                status=status,
                counters=dict(counts),
                current_task=TaskView.model_validate(active) if active else None,
                tools=config.config.get("tools", []) if config else [],
            )
        )
    departments = [
        dict(id=d.id, department_key=d.department_key, name=d.name, color=d.color)
        for d in db.scalars(
            select(Department)
            .where(Department.org_id == org.id)
            .order_by(Department.created_at)
        )
        if identity.can_read(d.department_key)
    ]
    return dict(
        departments=departments,
        agents=agents,
        counters=dict(Counter(t.status for t in tasks)),
        cursor=org.event_cursor,
        worker_online=online,
    )


def events_after(db, identity, after, limit=100):
    # Read event rows first; advance only through examined rows, including filtered rows.
    rows = list(
        db.scalars(
            select(TaskEvent)
            .where(
                TaskEvent.org_id == identity.member.org_id, TaskEvent.org_seq > after
            )
            .order_by(TaskEvent.org_seq)
            .limit(limit)
        )
    )
    visible = []
    for row in rows:
        if row.task_id:
            task = db.get(Task, row.task_id)
            if not task or not identity.can_read(task.department_key):
                continue
        visible.append(
            dict(
                event_id=str(row.id),
                cursor=row.org_seq,
                task_id=str(row.task_id) if row.task_id else None,
                type=row.type,
                occurred_at=row.created_at.isoformat(),
                payload=row.payload,
            )
        )
    return {"items": visible, "cursor": rows[-1].org_seq if rows else after}
