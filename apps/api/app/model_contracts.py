from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, StrictBool


class DemoInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    product_key: str = "dashcam"
    language: Literal["zh-CN", "en-US", "es-US"] = "es-US"
    market: Literal["US"] = "US"
    duration_seconds: int = Field(default=30, ge=6, le=120)
    candidate_limit: int = Field(default=20, ge=1, le=100)
    simulate_failure: StrictBool = False
    missing_language: StrictBool = False


class ToolCall(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=3, max_length=80, pattern=r"^[a-z][a-z0-9_]+$")
    arguments: dict


class ToolCalls(BaseModel):
    kind: Literal["tool_calls"] = "tool_calls"
    calls: list[ToolCall]


class Final(BaseModel):
    kind: Literal["final"] = "final"
    content: dict
    source_refs: list[str]
    usage: dict = Field(
        default_factory=lambda: {"cost": None, "reason": "演示模型，无实际计价"}
    )


class NeedInput(BaseModel):
    kind: Literal["need_input"] = "need_input"
    questions: list[str]


class ModelProvider(Protocol):
    async def capabilities(self) -> dict: ...
    async def health(self) -> dict: ...
    async def generate(self, request: dict) -> Final | ToolCalls | NeedInput: ...
