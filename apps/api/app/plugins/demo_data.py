"""Local synthetic source. Organization scope is injected by the host."""

from sqlalchemy import select

from ..db import DemoRecord


def inspect_demo_data(db, org_id, arguments):
    """org_id is injected by the worker, never accepted as a model argument."""
    if set(arguments) != {"kind"} or arguments["kind"] not in {
        "product",
        "creator",
        "cost",
        "ad",
    }:
        raise ValueError("TOOL_ARGUMENT_INVALID")
    rows = db.scalars(
        select(DemoRecord)
        .where(DemoRecord.org_id == org_id, DemoRecord.kind == arguments["kind"])
        .order_by(DemoRecord.key)
        .limit(100)
    )
    return {
        "ok": True,
        "data": [
            {"key": r.key, **r.content, "source_ref": f"demo:{r.id}"} for r in rows
        ],
        "data_mode": "demo",
    }
