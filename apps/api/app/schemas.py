from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator
from .plugins.contracts import ExecutionPlan


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginRequest(StrictModel):
    login: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=256)


class TaskCreate(StrictModel):
    template_key: Literal[
        "content_package", "bd_shortlist", "selection_analysis", "ads_analysis"
    ]
    goal: str = Field(min_length=3, max_length=4000)
    input: dict[str, Any] = Field(default_factory=dict)
    strategy_id: str | None = Field(default=None, min_length=3, max_length=80)
    connector_id: str | None = Field(default=None, min_length=3, max_length=80)
    strategy_config: dict[str, Any] = Field(default_factory=dict)


class TaskView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    goal: str
    template_key: str
    department_key: str
    assigned_agent_id: UUID
    created_by: UUID
    status: str
    revision: int
    input: dict[str, Any]
    data_mode: str
    model_mode: str
    blocked_reason: str | None
    config_snapshot_refs: dict[str, str]
    execution_plan: ExecutionPlan | None = None
    created_at: datetime
    updated_at: datetime

    @field_validator("execution_plan", mode="before")
    @classmethod
    def legacy_plan(cls, value):
        return value or None


class TaskPage(BaseModel):
    items: list[TaskView]
    next_cursor: str | None


class RevisionRequest(StrictModel):
    expected_revision: int = Field(ge=1)


class InputRequest(RevisionRequest):
    input: dict[str, Any]


class DecisionRequest(RevisionRequest):
    decision: Literal["approve", "reject"]
    payload_hash: str
    comment: str = Field(default="", max_length=2000)


class AgentView(BaseModel):
    id: UUID
    role_key: str
    name: str
    department_key: str
    supervisor_id: UUID | None
    enabled: bool
    active_config_id: UUID | None
    status: str
    counters: dict[str, int]
    current_task: TaskView | None
    tools: list[str]


class DepartmentView(BaseModel):
    id: UUID
    department_key: str
    name: str
    color: str


class OfficeSnapshot(BaseModel):
    departments: list[DepartmentView]
    agents: list[AgentView]
    counters: dict[str, int]
    cursor: int
    worker_online: bool
    data_mode: Literal["demo"] = "demo"
    model_mode: Literal["demo"] = "demo"


class FileView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    original_name: str
    mime: str
    size_bytes: int
    sha256: str
    artifact_id: UUID | None
    data_mode: str


class AuthView(BaseModel):
    user: dict[str, str]
    membership: dict[str, Any]
    csrf_token: str
    permissions: dict[str, bool]


class ArtifactView(BaseModel):
    id: UUID
    task_id: UUID
    kind: str
    title: str
    version: int
    status: str
    content: dict[str, Any]
    source_refs: list[str]
    validation: dict[str, Any]
    data_mode: str
    model_mode: str
    files: list[FileView]


class ApprovalView(BaseModel):
    id: UUID
    task_id: UUID
    artifact_id: UUID
    title: str
    goal: str
    department_key: str
    purpose: str
    payload_hash: str
    state: str
    revision: int
    expires_at: datetime
    comment: str | None
    can_decide: bool


class ApprovalPage(BaseModel):
    items: list[ApprovalView]
    next_cursor: str | None


class RunView(BaseModel):
    id: UUID
    attempt: int
    status: str
    step: int
    error: dict[str, Any] | None


class TaskDetail(BaseModel):
    task: TaskView
    runs: list[RunView]
    artifacts: list[ArtifactView]
    approvals: list[ApprovalView]
    allowed_actions: dict[str, bool]
