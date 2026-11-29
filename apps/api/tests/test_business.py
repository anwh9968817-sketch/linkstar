import csv
from decimal import Decimal
from io import StringIO

from sqlalchemy import select

from app.db import DemoRecord, Membership, transaction


def test_overview_reconciles_filters_and_orthogonal_attribution(client):
    result = client.get("/api/v1/business/overview?days=30")
    assert result.status_code == 200, result.text
    value = result.json()
    assert value["start_date"] == "2026-10-01" and value["end_date"] == "2026-10-30"
    assert value["coverage_complete"] and value["comparison_complete"]
    totals = value["totals"]
    assert Decimal(totals["ad_spend"]) == Decimal("735")
    assert Decimal(totals["ad_attributed_revenue"]) == Decimal("3675")
    for dimension in ["content_mix", "traffic_mix"]:
        assert sum(Decimal(r["amount"]) for r in value[dimension]) == Decimal(
            totals["gmv"]
        )
        assert sum(Decimal(r["share"]) for r in value[dimension]) == Decimal(1)
    assert sum(Decimal(r["gmv"]) for r in value["shop_results"]) == Decimal(
        totals["gmv"]
    )
    assert sum(Decimal(r["gmv"]) for r in value["trend"]) == Decimal(totals["gmv"])
    assert totals["operating_profit"] == str(
        (
            Decimal(totals["gmv"])
            - sum(
                Decimal(totals[k])
                for k in [
                    "refunds",
                    "cogs",
                    "fulfillment",
                    "platform_fees",
                    "affiliate_commission",
                    "ad_spend",
                ]
            )
        ).quantize(Decimal(".01"))
    )
    shops = [
        client.get(f"/api/v1/business/overview?days=30&shop={s['key']}").json()
        for s in value["shops"]
    ]
    assert sum(Decimal(s["totals"]["gmv"]) for s in shops) == Decimal(totals["gmv"])
    assert totals["unique_buyers"] < sum(s["totals"]["unique_buyers"] for s in shops)
    assert (
        client.get("/api/v1/business/overview?shop=other-enterprise").status_code == 404
    )
    assert len(value["recent_orders"]) == 6


def test_dates_targets_exports_and_missing_sources(client):
    value = client.get("/api/v1/business/overview?days=7").json()
    full_month = client.get("/api/v1/business/overview?days=30").json()
    assert value["monthly_gmv"] == full_month["totals"]["gmv"]
    assert Decimal(value["monthly_target"]) == 42000
    assert Decimal(value["totals"]["gmv"]) < Decimal(value["monthly_gmv"])
    query = "start_date=2026-10-28&end_date=2026-10-30&shop=demo-shop-1"
    filtered = client.get("/api/v1/business/overview?" + query).json()
    exported = client.get("/api/v1/business/overview/export?" + query)
    assert (
        exported.status_code == 200
        and "attachment" in exported.headers["content-disposition"]
    )
    rows = list(csv.DictReader(StringIO(exported.content.decode("utf-8-sig"))))
    assert len(rows) == 3 and {r["shop"] for r in rows} == {"demo-shop-1"}
    assert sum(Decimal(r["gmv"]) for r in rows) == Decimal(filtered["totals"]["gmv"])
    for mode in ["imported", "live"]:
        empty = client.get(f"/api/v1/business/overview?data_mode={mode}").json()
        assert (
            not empty["has_data"]
            and empty["totals"]["gmv"] is None
            and empty["recent_orders"] == []
        )
    assert (
        client.get(
            "/api/v1/business/overview?start_date=2026-10-30&end_date=2026-10-01"
        ).status_code
        == 422
    )
    gap = client.get(
        "/api/v1/business/overview?start_date=2026-10-29&end_date=2026-11-02"
    ).json()
    assert not gap["coverage_complete"] and gap["gmv_change"] is None
    assert gap["trend"][-1]["gmv"] is None and not gap["trend"][-1]["observed"]


def test_missing_cost_zero_denominators_and_currency_isolation(client):
    original = client.get("/api/v1/business/overview?days=1").json()
    with transaction() as db:
        order = db.scalar(
            select(DemoRecord)
            .where(
                DemoRecord.kind == "business_order",
                DemoRecord.content["date"].astext == "2026-10-30",
            )
            .limit(1)
        )
        order.content = {**order.content, "cogs": None}
        for day in db.scalars(
            select(DemoRecord).where(
                DemoRecord.kind == "business_day",
                DemoRecord.content["date"].astext == "2026-10-30",
            )
        ):
            day.content = {
                **day.content,
                "impressions": 0,
                "clicks": 0,
                "ad_spend": "0",
            }
        db.add(
            DemoRecord(
                org_id=order.org_id,
                kind="business_order",
                key="other-currency",
                content={**order.content, "currency": "EUR", "paid_amount": "999999"},
            )
        )
    value = client.get("/api/v1/business/overview?days=1").json()
    assert value["totals"]["gmv"] == original["totals"]["gmv"]
    assert value["totals"]["operating_profit"] is None
    assert (
        value["totals"]["conversion_rate"] is None
        and value["totals"]["gpm"] is None
        and value["totals"]["roas"] is None
    )
    assert value["currencies"] == ["EUR", "USD"]


def test_financial_access_is_owner_only(client, owner):
    with transaction() as db:
        member = db.scalar(
            select(Membership).where(Membership.user_id == owner["user_id"])
        )
        member.role = "admin"
    assert client.get("/api/v1/business/overview").status_code == 403
    assert client.get("/api/v1/business/overview/export").status_code == 403
