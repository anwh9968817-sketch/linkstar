"""Plugin API v1: capabilities separate business methods from data providers."""

import hashlib
import inspect
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal

from pydantic import BaseModel, ConfigDict, Field

SDK_VERSION = "1"
Department = Literal["content", "bd", "selection", "ads"]
Template = Literal[
    "content_package", "bd_shortlist", "selection_analysis", "ads_analysis"
]
DataMode = Literal["demo", "imported", "live"]


def content_hash(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


class PluginError(ValueError):
    """Persist only a host-defined error code, never a provider exception payload."""


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str = Field(pattern=r"^[a-z][a-z0-9.-]{2,79}$")
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    sdk_version: Literal["1"] = "1"
    kind: Literal["strategy", "connector"]
    name: str
    description: str
    departments: tuple[Department, ...]
    capabilities: tuple[str, ...]
    data_modes: tuple[DataMode, ...] = ("demo",)
    external_access: bool = False


class NoParameters(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Binding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: str
    name: str
    version: str
    fingerprint: str


class ExecutionPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    sdk_version: Literal["1"] = "1"
    strategy: Binding
    connector: Binding
    capability: str
    data_mode: DataMode = "demo"
    parameters: dict = Field(default_factory=dict)
    legacy_adopted: bool = False


class DataEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ok: Literal[True] = True
    data: list[dict]
    data_mode: DataMode = "demo"
    capability: str
    connector_id: str
    connector_version: str


@dataclass(frozen=True)
class Strategy:
    manifest: Manifest
    template: Template
    role: str
    execute: Callable
    parameters: type[BaseModel] = NoParameters
    default: bool = False
    validate: Callable | None = None
    # Include dependent business helpers, not just the thin execute wrapper.
    sources: tuple[Callable, ...] = ()


@dataclass(frozen=True)
class Connector:
    manifest: Manifest
    read: Callable
    tool_name: str = "inspect_demo_data"
    sources: tuple[Callable, ...] = ()


def fingerprint(plugin: Strategy | Connector):
    functions = (
        (plugin.execute, plugin.parameters, *plugin.sources)
        if isinstance(plugin, Strategy)
        else (plugin.read, *plugin.sources)
    )
    if isinstance(plugin, Strategy) and plugin.validate:
        functions += (plugin.validate,)
    paths = {Path(inspect.getfile(fn)).resolve() for fn in functions}
    # Hash module contents, including shared functions, and the public contract.
    paths.add(Path(__file__).resolve())
    sources = sorted(hashlib.sha256(p.read_bytes()).hexdigest() for p in paths)
    return content_hash({"manifest": plugin.manifest.model_dump(), "sources": sources})


def binding(plugin):
    m = plugin.manifest
    return Binding(
        id=m.id, name=m.name, version=m.version, fingerprint=fingerprint(plugin)
    )
