from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from sqlalchemy import select

from ..auth import current_identity, db_session, fail
from ..db import Organization, PluginState, now
from ..services import audit, event
from .contracts import Manifest, Strategy
from .registry import REGISTRY
from .runtime import state_for

router = APIRouter(prefix="/api/v1/plugins", tags=["plugins"])


class PluginView(BaseModel):
    manifest: Manifest
    fingerprint: str
    enabled: bool
    revision: int
    template_key: str | None
    is_default: bool
    parameters_schema: dict
    status: Literal["demo_only"] = "demo_only"


class PluginPage(BaseModel):
    items: list[PluginView]
    can_manage: bool
    installation_policy: Literal["trusted_builtins"] = "trusted_builtins"


class PluginUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: StrictBool
    expected_revision: int = Field(ge=0)


def view(db, org_id, plugin):
    state = state_for(db, org_id, plugin.manifest.id)
    return PluginView(
        manifest=plugin.manifest,
        fingerprint=REGISTRY.binding(plugin.manifest.id).fingerprint,
        enabled=state.enabled if state else True,
        revision=state.revision if state else 0,
        template_key=plugin.template if isinstance(plugin, Strategy) else None,
        is_default=plugin.default if isinstance(plugin, Strategy) else False,
        parameters_schema=plugin.parameters.model_json_schema()
        if isinstance(plugin, Strategy)
        else {},
    )


@router.get("", response_model=PluginPage)
def catalog(identity=Depends(current_identity), db=Depends(db_session)):
    return PluginPage(
        items=[
            view(db, identity.member.org_id, p)
            for p in REGISTRY.all()
            if any(identity.can_read(d) for d in p.manifest.departments)
        ],
        can_manage=identity.member.role == "owner",
    )


@router.patch("/{plugin_id}", response_model=PluginView)
def update(
    plugin_id: str,
    body: PluginUpdate,
    request: Request,
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    if identity.member.role != "owner":
        fail(403, "FORBIDDEN", "只有企业负责人可以启停插件")
    plugins = {p.manifest.id: p for p in REGISTRY.all()}
    if plugin_id not in plugins:
        fail(404, "PLUGIN_NOT_REGISTERED", "插件尚未注册")
    # Serialize initial upsert and revisions within this organization.
    db.scalar(
        select(Organization)
        .where(Organization.id == identity.member.org_id)
        .with_for_update()
    )
    state = state_for(db, identity.member.org_id, plugin_id)
    if (state.revision if state else 0) != body.expected_revision:
        fail(409, "REVISION_CONFLICT", "插件状态已更新，请刷新后重试")
    if state is None:
        state = PluginState(
            org_id=identity.member.org_id,
            plugin_id=plugin_id,
            enabled=body.enabled,
            revision=1,
        )
        db.add(state)
    else:
        state.enabled, state.revision, state.updated_at = (
            body.enabled,
            state.revision + 1,
            now(),
        )
    db.flush()
    event(
        db,
        identity.member.org_id,
        "plugin.state.changed",
        plugin_id=plugin_id,
        enabled=state.enabled,
        revision=state.revision,
    )
    audit(
        db,
        identity,
        "plugin.state.change",
        plugin_id,
        request.state.request_id,
        enabled=state.enabled,
        revision=state.revision,
    )
    return view(db, identity.member.org_id, plugins[plugin_id])
