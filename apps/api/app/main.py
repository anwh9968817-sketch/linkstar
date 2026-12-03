import asyncio
import json
import secrets
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Query, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .auth import (
    AppError,
    current_identity,
    db_session,
    fail,
    identify,
    identity_view,
    login,
)
from .db import (
    Approval,
    Artifact,
    AuditEvent,
    DemoRecord,
    FileRecord,
    Job,
    Run,
    SessionLocal,
    Task,
    TaskEvent,
    engine,
    now,
)
from .schemas import (
    ApprovalPage,
    ApprovalView,
    ArtifactView,
    AuthView,
    DecisionRequest,
    FileView,
    InputRequest,
    LoginRequest,
    OfficeSnapshot,
    RevisionRequest,
    TaskCreate,
    TaskDetail,
    TaskPage,
    TaskView,
)
from .services import (
    TERMINAL,
    audit,
    change_status,
    check_revision,
    create_task,
    digest,
    enqueue,
    event,
    events_after,
    get_task,
    require_write,
    snapshot,
    visible_tasks,
    worker_online,
)
from .settings import DEVELOPMENT, session_secret
from .storage import file_path, save_file
from .business import router as business_router
from .plugins.api import router as plugins_router
from .knowledge import router as knowledge_router
from .knowledge_collections import router as collections_router
from .knowledge_api import router as knowledge_api_router
from .weknora import router as weknora_router

app = FastAPI(
    title="LinkStar AI Office",
    version="0.1.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)
app.include_router(business_router)
app.include_router(plugins_router)
app.include_router(knowledge_router)
app.include_router(collections_router)
app.include_router(knowledge_api_router)
app.include_router(weknora_router)


@app.middleware("http")
async def response_metadata(request, call_next):
    request.state.request_id = uuid4().hex
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.exception_handler(AppError)
async def app_error(request, exc):
    return JSONResponse(
        status_code=exc.status,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
                "request_id": request.state.request_id,
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    errors = [
        {"loc": list(e["loc"]), "type": e["type"], "message": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "请求字段不符合要求",
                "details": errors,
                "request_id": request.state.request_id,
            }
        },
    )


@app.get("/api/v1/health/live")
def live():
    return {"status": "ok"}


@app.get("/api/v1/health/ready")
def ready():
    try:
        session_secret()
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
            online = worker_online(db)
        return JSONResponse(
            status_code=200 if online else 503,
            content={
                "status": "ready" if online else "degraded",
                "database": "ok",
                "worker": "online" if online else "offline",
            },
        )
    except Exception:
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "message": "数据库、迁移或 secret 尚未就绪；请运行初始化步骤",
            },
        )


@app.post("/api/v1/auth/login", response_model=AuthView)
def auth_login(
    body: LoginRequest, request: Request, response: Response, db=Depends(db_session)
):
    token, identity = login(db, request, body.login, body.password)
    response.set_cookie(
        "linkstar_session",
        token,
        httponly=True,
        secure=not DEVELOPMENT,
        samesite="strict",
        max_age=8 * 3600,
        path="/api",
    )
    audit(db, identity, "auth.login", identity.user.id, request.state.request_id)
    # Persist the new session before its cookie can be used by the next request.
    # Request-scoped yield dependencies may finalize after the response is sent.
    db.commit()
    return identity_view(identity)


@app.get("/api/v1/auth/me", response_model=AuthView)
def me(identity=Depends(current_identity)):
    return identity_view(identity)


@app.post("/api/v1/auth/logout", status_code=204)
def logout(
    response: Response,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    identity.session.revoked = True
    audit(db, identity, "auth.logout", identity.user.id, request.state.request_id)
    response.delete_cookie("linkstar_session", path="/api")


@app.get("/api/v1/office/snapshot", response_model=OfficeSnapshot)
def office(request: Request, identity=Depends(current_identity)):
    with engine.connect().execution_options(
        isolation_level="REPEATABLE READ"
    ) as connection:
        with Session(connection) as db:
            current = identify(db, request.cookies.get("linkstar_session"))
            return snapshot(db, current)


@app.get("/api/v1/agents")
def agents(request: Request, identity=Depends(current_identity)):
    return {"items": office(request, identity)["agents"], "next_cursor": None}


@app.get("/api/v1/agents/{agent_id}")
def agent_detail(agent_id: UUID, request: Request, identity=Depends(current_identity)):
    agent = next(
        (a for a in office(request, identity)["agents"] if a["id"] == agent_id), None
    )
    if not agent:
        fail(404, "NOT_FOUND", "岗位不存在或无权访问")
    return agent


@app.get("/api/v1/tasks", response_model=TaskPage)
def task_list(
    status: str | None = None,
    department: str | None = None,
    q: str = Query(default="", max_length=200),
    cursor: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=100),
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    query = select(Task).where(*visible_tasks(identity))
    if status:
        query = query.where(Task.status == status)
    if department:
        query = query.where(Task.department_key == department)
    if q:
        query = query.where(Task.goal.ilike(f"%{q}%"))
    rows = list(
        db.scalars(
            query.order_by(Task.created_at.desc(), Task.id)
            .offset(cursor)
            .limit(limit + 1)
        )
    )
    return {
        "items": rows[:limit],
        "next_cursor": str(cursor + limit) if len(rows) > limit else None,
    }


@app.post("/api/v1/tasks", status_code=202, response_model=TaskView)
def task_create(
    body: TaskCreate,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    return create_task(
        db,
        identity,
        body,
        request.headers.get("Idempotency-Key"),
        request.state.request_id,
    )


def artifact_view(db, artifact):
    task = db.get(Task, artifact.task_id)
    files = db.scalars(select(FileRecord).where(FileRecord.artifact_id == artifact.id))
    return {
        "id": str(artifact.id),
        "task_id": str(artifact.task_id),
        "kind": artifact.kind,
        "title": artifact.title,
        "version": artifact.version,
        "status": artifact.status,
        "content": artifact.content,
        "source_refs": artifact.source_refs,
        "validation": artifact.validation,
        "data_mode": task.data_mode,
        "model_mode": task.model_mode,
        "files": [FileView.model_validate(f) for f in files],
    }


def approval_view(db, approval):
    task, artifact = (
        db.get(Task, approval.task_id),
        db.get(Artifact, approval.artifact_id),
    )
    return {
        "id": str(approval.id),
        "task_id": str(task.id),
        "artifact_id": str(artifact.id),
        "title": artifact.title,
        "goal": task.goal,
        "department_key": task.department_key,
        "purpose": approval.purpose,
        "payload_hash": approval.payload_hash,
        "state": approval.state,
        "revision": approval.revision,
        "expires_at": approval.expires_at,
        "comment": approval.comment,
        "can_decide": False,
    }


@app.get("/api/v1/tasks/{task_id}", response_model=TaskDetail)
def task_detail(
    task_id: UUID, identity=Depends(current_identity), db=Depends(db_session)
):
    task = get_task(db, identity, task_id)
    runs = list(
        db.scalars(select(Run).where(Run.task_id == task.id).order_by(Run.attempt))
    )
    artifacts = list(
        db.scalars(
            select(Artifact)
            .where(Artifact.task_id == task.id)
            .order_by(Artifact.version.desc())
        )
    )
    approvals = [
        approval_view(db, a)
        for a in db.scalars(select(Approval).where(Approval.task_id == task.id))
    ]
    for a in approvals:
        a["can_decide"] = a["state"] == "pending" and identity.can_approve(
            task.department_key
        )
    writable = identity.can_write(task.department_key)
    return {
        "task": TaskView.model_validate(task),
        "runs": [
            {
                "id": str(r.id),
                "attempt": r.attempt,
                "status": r.status,
                "step": r.checkpoint.get("step", 0),
                "error": r.error,
            }
            for r in runs
        ],
        "artifacts": [artifact_view(db, a) for a in artifacts],
        "approvals": approvals,
        "allowed_actions": {
            "cancel": writable and task.status not in TERMINAL,
            "retry": writable and task.status == "failed",
            "input": writable and task.status == "waiting_input",
        },
    }


@app.get("/api/v1/tasks/{task_id}/events")
def task_events(
    task_id: UUID,
    cursor: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    task = get_task(db, identity, task_id)
    rows = list(
        db.scalars(
            select(TaskEvent)
            .where(TaskEvent.task_id == task.id, TaskEvent.org_seq > cursor)
            .order_by(TaskEvent.org_seq)
            .limit(limit + 1)
        )
    )
    return {
        "items": [
            {
                "id": str(r.id),
                "cursor": r.org_seq,
                "type": r.type,
                "payload": r.payload,
                "occurred_at": r.created_at,
            }
            for r in rows[:limit]
        ],
        "next_cursor": str(rows[limit - 1].org_seq) if len(rows) > limit else None,
    }


@app.post("/api/v1/tasks/{task_id}/cancel", status_code=202, response_model=TaskView)
def task_cancel(
    task_id: UUID,
    body: RevisionRequest,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    task = get_task(db, identity, task_id, lock=True)
    require_write(identity, task)
    check_revision(task, body.expected_revision)
    if task.status in TERMINAL:
        fail(409, "STATE_CONFLICT", "已结束任务不能取消")
    change_status(db, task, "cancelling")
    # M1 has only local deterministic tools; cancel can be finalized without external reconciliation.
    change_status(db, task, "cancelled")
    for run in db.scalars(select(Run).where(Run.task_id == task.id)):
        job = db.scalar(select(Job).where(Job.run_id == run.id))
        if job and job.status != "done":
            job.status = "done"
            run.status = "cancelled"
    for approval in db.scalars(
        select(Approval).where(Approval.task_id == task.id, Approval.state == "pending")
    ):
        approval.state = "cancelled"
        approval.revision += 1
    audit(db, identity, "task.cancel", task.id, request.state.request_id)
    return task


@app.post("/api/v1/tasks/{task_id}/retry", status_code=202, response_model=TaskView)
def task_retry(
    task_id: UUID,
    body: RevisionRequest,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    task = get_task(db, identity, task_id, lock=True)
    require_write(identity, task)
    check_revision(task, body.expected_revision)
    if task.status != "failed":
        fail(409, "STATE_CONFLICT", "只有明确失败的任务可以重试")
    previous = db.scalar(
        select(Run).where(Run.task_id == task.id).order_by(Run.attempt.desc()).limit(1)
    )
    cp = dict(previous.checkpoint) if task.blocked_reason != "POLICY_REJECTED" else {}
    enqueue(db, task, previous.attempt + 1, cp)
    change_status(db, task, "queued")
    audit(db, identity, "task.retry", task.id, request.state.request_id)
    return task


@app.post("/api/v1/tasks/{task_id}/input", status_code=202, response_model=TaskView)
def task_input(
    task_id: UUID,
    body: InputRequest,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    task = get_task(db, identity, task_id, lock=True)
    require_write(identity, task)
    check_revision(task, body.expected_revision)
    if task.status != "waiting_input":
        fail(409, "STATE_CONFLICT", "当前任务没有等待输入")
    if set(body.input) != {"language"} or body.input["language"] not in {
        "zh-CN",
        "en-US",
        "es-US",
    }:
        fail(422, "INPUT_INVALID", "请补充有效目标语言")
    task.input = {
        **task.input,
        "language": body.input["language"],
        "missing_language": False,
    }
    run = db.scalar(
        select(Run).where(Run.task_id == task.id).order_by(Run.attempt.desc()).limit(1)
    )
    job = db.scalar(select(Job).where(Job.run_id == run.id))
    job.status, job.available_at = "queued", now()
    run.status = "queued"
    change_status(db, task, "queued")
    return task


@app.get("/api/v1/approvals", response_model=ApprovalPage)
def approvals(
    state: str = "pending", identity=Depends(current_identity), db=Depends(db_session)
):
    rows = db.scalars(
        select(Approval)
        .join(Task, Approval.task_id == Task.id)
        .where(Approval.state == state, *visible_tasks(identity))
        .order_by(Approval.created_at)
        .limit(100)
    )
    items = []
    for row in rows:
        view = approval_view(db, row)
        view["can_decide"] = (
            identity.can_approve(view["department_key"]) and row.state == "pending"
        )
        items.append(view)
    return {"items": items, "next_cursor": None}


@app.post("/api/v1/approvals/{approval_id}/decision", response_model=ApprovalView)
def approval_decide(
    approval_id: UUID,
    body: DecisionRequest,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    # Lock task before approval, matching cancellation's lock order.
    candidate = db.get(Approval, approval_id)
    if not candidate or candidate.org_id != identity.member.org_id:
        fail(404, "NOT_FOUND", "审批不存在或无权访问")
    task = get_task(db, identity, candidate.task_id, lock=True)
    approval = db.scalar(
        select(Approval).where(Approval.id == approval_id).with_for_update()
    )
    if not identity.can_approve(task.department_key):
        fail(403, "FORBIDDEN", "只有有权限的真人主管或负责人可以验收")
    check_revision(approval, body.expected_revision)
    if (
        approval.state != "pending"
        or approval.expires_at <= now()
        or task.status != "in_review"
    ):
        fail(409, "APPROVAL_EXPIRED", "审批已处理、已过期或任务状态已改变")
    artifact = db.get(Artifact, approval.artifact_id)
    current_hash = digest(
        {
            "id": str(artifact.id),
            "version": artifact.version,
            "content": artifact.content,
        }
    )
    if (
        not secrets.compare_digest(approval.payload_hash, body.payload_hash)
        or current_hash != approval.payload_hash
    ):
        fail(409, "PAYLOAD_CHANGED", "审批对象版本或内容已变化")
    approval.state = "approved" if body.decision == "approve" else "rejected"
    approval.revision += 1
    approval.decided_by, approval.comment = identity.user.id, body.comment
    artifact.status = "accepted" if body.decision == "approve" else "rejected"
    change_status(
        db,
        task,
        "succeeded" if body.decision == "approve" else "failed",
        None if body.decision == "approve" else "POLICY_REJECTED",
    )
    event(
        db,
        task.org_id,
        "approval.decided",
        task,
        approval_id=str(approval.id),
        decision=body.decision,
    )
    event(
        db,
        task.org_id,
        "artifact.reviewed",
        task,
        artifact_id=str(artifact.id),
        status=artifact.status,
    )
    audit(
        db,
        identity,
        "approval.decide",
        approval.id,
        request.state.request_id,
        decision=body.decision,
    )
    return approval_view(db, approval)


@app.get("/api/v1/tasks/{task_id}/artifacts")
def task_artifacts(
    task_id: UUID, identity=Depends(current_identity), db=Depends(db_session)
):
    task = get_task(db, identity, task_id)
    return {
        "items": [
            artifact_view(db, a)
            for a in db.scalars(select(Artifact).where(Artifact.task_id == task.id))
        ]
    }


@app.get("/api/v1/artifacts/{artifact_id}", response_model=ArtifactView)
def artifact_get(
    artifact_id: UUID, identity=Depends(current_identity), db=Depends(db_session)
):
    artifact = db.get(Artifact, artifact_id)
    if not artifact or artifact.org_id != identity.member.org_id:
        fail(404, "NOT_FOUND", "成果不存在或无权访问")
    get_task(db, identity, artifact.task_id)
    return artifact_view(db, artifact)


@app.post("/api/v1/files", status_code=201, response_model=FileView)
async def upload(
    file: UploadFile, identity=Depends(current_identity), db=Depends(db_session)
):
    if identity.member.role not in {"owner", "operator", "supervisor"}:
        fail(403, "FORBIDDEN", "当前角色没有上传权限")
    from pathlib import Path

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".txt", ".md", ".csv", ".json"}:
        fail(
            422,
            "FILE_TYPE_UNSUPPORTED",
            "M1 仅接收 TXT、Markdown、CSV 和 JSON；业务导入将在 M2 开放",
        )
    data = await file.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        fail(413, "FILE_TOO_LARGE", "文件不能超过 5MB")
    try:
        data.decode("utf-8-sig")
    except UnicodeDecodeError:
        fail(422, "ENCODING_UNSUPPORTED", "请使用 UTF-8 文本")
    record = save_file(
        db,
        org_id=identity.member.org_id,
        owner_id=identity.user.id,
        name=Path(file.filename).name,
        mime="text/plain",
        data=data,
        data_mode="imported",
    )
    audit(db, identity, "file.upload", record.id, uuid4().hex)
    return record


@app.get("/api/v1/files/{file_id}/download")
def download(file_id: UUID, identity=Depends(current_identity), db=Depends(db_session)):
    record = db.get(FileRecord, file_id)
    if not record or record.org_id != identity.member.org_id:
        fail(404, "NOT_FOUND", "文件不存在或无权访问")
    if record.task_id:
        get_task(db, identity, record.task_id)
    elif record.owner_id != identity.user.id and identity.member.role != "owner":
        fail(404, "NOT_FOUND", "文件不存在或无权访问")
    path = file_path(record)
    if not path:
        fail(404, "FILE_MISSING", "原文件已丢失，请联系管理员检查存储卷")
    return FileResponse(
        path,
        filename=record.original_name,
        media_type="application/octet-stream",
        content_disposition_type="attachment",
    )


@app.get("/api/v1/events/poll")
def poll(
    after: int = Query(default=0, ge=0),
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    return events_after(db, identity, after)


@app.get("/api/v1/events")
async def stream(
    request: Request,
    after: int = Query(default=0, ge=0),
    identity=Depends(current_identity),
):
    try:
        cursor = max(after, int(request.headers.get("Last-Event-ID", "0")))
    except ValueError:
        fail(422, "CURSOR_INVALID", "事件游标无效")
    token = request.cookies.get("linkstar_session")

    async def generate():
        nonlocal cursor
        heartbeat_at = 0
        while not await request.is_disconnected():
            try:
                with SessionLocal() as db:
                    current = identify(db, token)
                    page = events_after(db, current, cursor)
                if page["cursor"] != cursor:
                    cursor = page["cursor"]
                    yield f"id: {cursor}\ndata: {json.dumps(page, ensure_ascii=False)}\n\n"
                if asyncio.get_running_loop().time() - heartbeat_at > 15:
                    heartbeat_at = asyncio.get_running_loop().time()
                    yield ": heartbeat\n\n"
            except AppError:
                yield "event: session.expired\ndata: {}\n\n"
                return
            await asyncio.sleep(0.7)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"},
    )


@app.get("/api/v1/demo/{kind}")
def demo_records(kind: str, identity=Depends(current_identity), db=Depends(db_session)):
    department = {
        "product": "content",
        "creator": "bd",
        "cost": "selection",
        "ad": "ads",
        "shop": "content",
    }.get(kind)
    if not department or not identity.can_read(department):
        fail(403, "FORBIDDEN", "没有这类演示资料的读取权限")
    rows = db.scalars(
        select(DemoRecord)
        .where(DemoRecord.org_id == identity.member.org_id, DemoRecord.kind == kind)
        .order_by(DemoRecord.key)
        .limit(100)
    )
    return {
        "items": [
            {"id": str(r.id), "key": r.key, **r.content, "data_mode": "demo"}
            for r in rows
        ],
        "next_cursor": None,
    }


@app.get("/api/v1/settings/diagnostics")
def diagnostics(identity=Depends(current_identity), db=Depends(db_session)):
    if identity.member.role not in {"owner", "admin"}:
        fail(403, "FORBIDDEN", "需要管理员权限")
    return {
        "worker_online": worker_online(db),
        "model": {"provider": "demo", "external_allowed": False, "cost": None},
        "database": "PostgreSQL",
        "stage": "M0 / M1",
        "external_actions": "not_available",
        "model_configuration": "M2 尚未开放",
    }


@app.get("/api/v1/audit-events")
def audits(identity=Depends(current_identity), db=Depends(db_session)):
    if identity.member.role not in {"owner", "admin"}:
        fail(403, "FORBIDDEN", "需要管理员权限")
    rows = db.scalars(
        select(AuditEvent)
        .where(AuditEvent.org_id == identity.member.org_id)
        .order_by(AuditEvent.created_at.desc())
        .limit(50)
    )
    return {
        "items": [
            {
                "id": str(r.id),
                "action": r.action,
                "target_ref": r.target_ref,
                "request_id": r.request_id,
                "created_at": r.created_at,
            }
            for r in rows
        ],
        "next_cursor": None,
    }
