"""Host policy, tenant state and frozen execution plans, independent of model choice."""

from pydantic import ValidationError
from sqlalchemy import select

from ..db import PluginState
from .contracts import (
    Connector,
    DataEnvelope,
    ExecutionPlan,
    PluginError,
    Strategy,
)
from .registry import REGISTRY


def state_for(db, org_id, plugin_id):
    return db.scalar(
        select(PluginState).where(
            PluginState.org_id == org_id, PluginState.plugin_id == plugin_id
        )
    )


def require_enabled(db, org_id, ids):
    states = db.scalars(
        select(PluginState).where(
            PluginState.org_id == org_id, PluginState.plugin_id.in_(ids)
        )
    )
    if any(not state.enabled for state in states):
        raise PluginError("PLUGIN_DISABLED")


def enforce_host_policy(plan, strategy, connector):
    # The protocol can describe future imported/live adapters; this deployment cannot execute them yet.
    if (
        plan.data_mode != "demo"
        or strategy.manifest.external_access
        or connector.manifest.external_access
    ):
        raise PluginError("PLUGIN_MODE_UNAVAILABLE")


def build_plan(
    db,
    org_id,
    template,
    strategy_id=None,
    connector_id=None,
    parameters=None,
    *,
    legacy=False,
):
    strategy = REGISTRY.get(strategy_id) if strategy_id else REGISTRY.default(template)
    if not isinstance(strategy, Strategy):
        raise PluginError("PLUGIN_KIND_MISMATCH")
    connector = REGISTRY.get(connector_id or "source.synthetic")
    if not isinstance(connector, Connector):
        raise PluginError("PLUGIN_KIND_MISMATCH")
    try:
        normalized = strategy.parameters.model_validate(parameters or {}).model_dump(
            mode="json"
        )
    except ValidationError:
        raise PluginError("PLUGIN_PARAMETERS_INVALID") from None
    plan = ExecutionPlan(
        strategy=REGISTRY.binding(strategy.manifest.id),
        connector=REGISTRY.binding(connector.manifest.id),
        capability=strategy.manifest.capabilities[0],
        data_mode=connector.manifest.data_modes[0],
        parameters=normalized,
        legacy_adopted=legacy,
    )
    REGISTRY.resolve(plan, template)
    enforce_host_policy(plan, strategy, connector)
    require_enabled(db, org_id, [plan.strategy.id, plan.connector.id])
    return plan


def check_plan(db, org_id, template, raw):
    try:
        plan = ExecutionPlan.model_validate(raw)
    except ValidationError:
        raise PluginError("PLUGIN_PLAN_INVALID") from None
    strategy, connector = REGISTRY.resolve(plan, template)
    enforce_host_policy(plan, strategy, connector)
    require_enabled(db, org_id, [plan.strategy.id, plan.connector.id])
    try:
        strategy.parameters.model_validate(plan.parameters)
    except ValidationError:
        raise PluginError("PLUGIN_PARAMETERS_INVALID") from None
    return plan, strategy, connector


def read_data(db, org_id, template, raw_plan, tool_name, arguments):
    plan, strategy, connector = check_plan(db, org_id, template, raw_plan)
    # Tool names/arguments never choose a source, organization, URL or filesystem path.
    if tool_name != connector.tool_name or arguments != {"capability": plan.capability}:
        raise PluginError("PLUGIN_TOOL_MISMATCH")
    raw = connector.read(db, org_id, plan.capability)
    envelope = DataEnvelope(
        **raw,
        capability=plan.capability,
        connector_id=connector.manifest.id,
        connector_version=connector.manifest.version,
    )
    if any(not isinstance(row.get("source_ref"), str) for row in envelope.data):
        raise PluginError("PLUGIN_SOURCE_REF_MISSING")
    if envelope.data_mode != plan.data_mode:
        raise PluginError("PLUGIN_DATA_MODE_MISMATCH")
    return envelope.model_dump()
