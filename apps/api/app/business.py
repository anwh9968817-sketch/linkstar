"""Owner-scoped business measurements over explicit synthetic records."""

import csv
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_FLOOR
from io import StringIO
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select

from .auth import current_identity, db_session, fail
from .business_schemas import BusinessOverview
from .db import DemoRecord, now

router = APIRouter(prefix="/api/v1/business", tags=["business"])
CONTENT = {"video": "短视频", "live": "直播", "product_card": "商品卡"}
TRAFFIC = {"organic": "自然流量", "ads": "付费广告", "affiliate": "达人联盟"}
DEFINITIONS = {
    "gmv": "已支付订单实付金额之和，已扣折扣，不含运费与税；退款单列，不代表结算收入。",
    "profit": "经营贡献利润 = GMV − 退款 − 货品成本 − 履约费用 − 平台费用 − 达人佣金 − 广告花费。未含固定费用与税费；缺任一成本时不计算。贡献利润率分母为 GMV − 退款。",
    "roas": "广告归因收入 / 广告花费；归因窗口 7 天点击 + 1 天浏览。广告归因收入不是全店 GMV，也不等于利润。",
    "conversion": "点击转化率 = 已支付订单数 / 商品点击次数；曝光、点击、加购均为次数口径，非用户级严格漏斗。GPM = GMV / 曝光次数 × 1000。分母为零显示 —。",
    "buyers": "在所选店铺、币种与日期内对合成 buyer_key 去重；跨天和跨店不累加每日去重人数。",
    "attribution": "内容载体与流量来源是两套独立维度，各自按订单互斥分类并与 GMV 对账；两套金额不能相加。未分类保留为其他。百分比以最大余数法显示到 0.1%，保证合计 100%；精确金额不受影响。",
    "comparison": "环比使用前一个等长自然日区间；前期覆盖不完整或前期为零时不展示变化率。",
    "target": "目标卡为结束日期所在月份，从月初截至所选结束日的累计 GMV / 该月合成目标，不以 7/14 天金额直接除月目标。",
    "inventory": "库存为 2026-10-31 的合成快照，随店铺筛选，不随经营日期变化；不是实时平台库存。",
    "source": "全部演示订单、费用、流量、库存和目标来自本地 synthetic business fixture v1，不读取原型内的账号、订单、凭据或脚本。",
}


def money(value):
    return str(value.quantize(Decimal(".01"))) if value is not None else None


def ratio(numerator, denominator):
    if numerator is None or denominator is None or not denominator:
        return None
    return str((Decimal(numerator) / Decimal(denominator)).quantize(Decimal(".000001")))


def sum_amount(rows, field, *, source_required=False):
    if source_required and not rows:
        return None
    if any(row.get(field) is None for row in rows):
        return None
    return sum((Decimal(str(row[field])) for row in rows), Decimal(0))


def summarize(orders, days):
    observed = bool(orders or days)
    amounts = {
        key: sum_amount(orders, key) if observed else None
        for key in [
            "paid_amount",
            "refund_amount",
            "cogs",
            "fulfillment",
            "platform_fees",
            "affiliate_commission",
        ]
    }
    spend = sum_amount(days, "ad_spend", source_required=True)
    ad_revenue = sum_amount(days, "ad_attributed_revenue", source_required=True)
    if {(r["shop_key"], r["date"]) for r in orders} - {
        (r["shop_key"], r["date"]) for r in days
    }:
        spend, ad_revenue = None, None
    gmv = amounts.pop("paid_amount")
    refunds = amounts.pop("refund_amount")
    net = gmv - refunds if gmv is not None and refunds is not None else None
    gross = (
        net - amounts["cogs"]
        if net is not None and amounts["cogs"] is not None
        else None
    )
    costs = [*amounts.values(), spend]
    profit = (
        net - sum(costs, Decimal(0))
        if net is not None and all(v is not None for v in costs)
        else None
    )
    traffic = {
        key: sum(int(d[key]) for d in days)
        if days and all(d.get(key) is not None for d in days)
        else None
        for key in ["impressions", "clicks", "add_to_cart"]
    }
    return {
        "gmv": money(gmv),
        "orders": len(orders),
        "unique_buyers": len({r["buyer_key"] for r in orders}),
        "units_sold": sum(r["units"] for r in orders),
        "refunds": money(refunds),
        **{k: money(v) for k, v in amounts.items()},
        "ad_spend": money(spend),
        "ad_attributed_revenue": money(ad_revenue),
        "net_revenue": money(net),
        "gross_profit": money(gross),
        "operating_profit": money(profit),
        "operating_margin": ratio(profit, net),
        "roas": ratio(ad_revenue, spend),
        "average_order_value": ratio(gmv, len(orders)),
        "units_per_order": ratio(sum(r["units"] for r in orders), len(orders)),
        **traffic,
        "conversion_rate": ratio(len(orders), traffic["clicks"]),
        "gpm": ratio(gmv * 1000 if gmv is not None else None, traffic["impressions"]),
    }


def compose_mix(orders, dimension, labels):
    amounts = {key: Decimal(0) for key in labels}
    for row in orders:
        key = row.get(dimension)
        amounts[key if key in labels else "other"] = amounts.get(
            key if key in labels else "other", Decimal(0)
        ) + Decimal(row["paid_amount"])
    total = sum(amounts.values(), Decimal(0))
    shares = {key: None for key in amounts}
    if total > 0:
        exact = {key: amount / total * 1000 for key, amount in amounts.items()}
        allocated = {
            key: int(value.to_integral_value(rounding=ROUND_FLOOR))
            for key, value in exact.items()
        }
        for key in sorted(
            amounts, key=lambda key: exact[key] - allocated[key], reverse=True
        )[: 1000 - sum(allocated.values())]:
            allocated[key] += 1
        shares = {key: str(Decimal(value) / 1000) for key, value in allocated.items()}
    return [
        {
            "key": key,
            "label": labels.get(key, "其他 / 未分类"),
            "amount": money(amount),
            "share": shares[key],
        }
        for key, amount in amounts.items()
    ]


def overview(
    db,
    identity,
    *,
    data_mode="demo",
    shop="all",
    days=7,
    start_date=None,
    end_date=None,
    currency="USD",
):
    if identity.member.role != "owner":
        fail(403, "BUSINESS_FORBIDDEN", "经营总览包含财务数据，仅企业负责人可以访问")
    records = (
        list(
            db.scalars(
                select(DemoRecord).where(
                    DemoRecord.org_id == identity.member.org_id,
                    DemoRecord.kind.in_(
                        [
                            "shop",
                            "product",
                            "business_order",
                            "business_day",
                            "business_inventory",
                            "business_target",
                        ]
                    ),
                )
            )
        )
        if data_mode == "demo"
        else []
    )
    shop_names = {r.key: r.content["name"] for r in records if r.kind == "shop"}
    if shop != "all" and shop not in shop_names:
        fail(404, "SHOP_NOT_FOUND", "店铺不存在或不属于当前数据范围")
    all_orders = [
        r.content
        for r in records
        if r.kind == "business_order" and r.content.get("status") == "paid"
    ]
    all_days = [r.content for r in records if r.kind == "business_day"]
    currencies = sorted(
        {r.get("currency") for r in [*all_orders, *all_days] if r.get("currency")}
    )
    all_orders = [
        r
        for r in all_orders
        if r.get("currency") == currency and r.get("shop_key") in shop_names
    ]
    all_days = [
        r
        for r in all_days
        if r.get("currency") == currency
        and r.get("source_timezone") == "America/Los_Angeles"
        and r.get("shop_key") in shop_names
    ]
    in_shop = lambda row: shop == "all" or row["shop_key"] == shop
    orders = [r for r in all_orders if in_shop(r)]
    day_rows = [r for r in all_days if in_shop(r)]
    observed_dates = sorted(
        {date.fromisoformat(r["date"]) for r in [*orders, *day_rows]}
    )
    available_start = observed_dates[0] if observed_dates else None
    available_end = observed_dates[-1] if observed_dates else None
    end = end_date or available_end or datetime.now(ZoneInfo("Asia/Shanghai")).date()
    start = start_date or end - timedelta(days=days - 1)
    span = (end - start).days + 1
    if span < 1 or span > 366:
        fail(422, "DATE_RANGE_INVALID", "日期开始必须不晚于结束，且范围不能超过 366 天")
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=span - 1)
    within = lambda row, left, right: (
        left.isoformat() <= row["date"] <= right.isoformat()
    )
    selected_orders = [r for r in orders if within(r, start, end)]
    selected_days = [r for r in day_rows if within(r, start, end)]
    previous_orders = [r for r in orders if within(r, previous_start, previous_end)]
    previous_days = [r for r in day_rows if within(r, previous_start, previous_end)]
    totals = summarize(selected_orders, selected_days)
    previous = summarize(previous_orders, previous_days)
    # A period is comparable only when every required shop-day has a coverage record.
    expected_shops = {shop} if shop != "all" else set(shop_names)
    current_pairs = {(r["shop_key"], r["date"]) for r in selected_days}
    coverage_complete = bool(expected_shops) and len(current_pairs) == span * len(
        expected_shops
    )
    coverage_days = (
        sum(
            all(
                (key, (start + timedelta(days=i)).isoformat()) in current_pairs
                for key in expected_shops
            )
            for i in range(span)
        )
        if expected_shops
        else 0
    )
    previous_pairs = {(r["shop_key"], r["date"]) for r in previous_days}
    complete = coverage_complete and len(previous_pairs) == span * len(expected_shops)
    gmv_change = (
        ratio(
            Decimal(totals["gmv"]) - Decimal(previous["gmv"]), Decimal(previous["gmv"])
        )
        if complete and totals["gmv"] is not None and previous["gmv"] is not None
        else None
    )
    trend = []
    for index in range(span):
        day = start + timedelta(days=index)
        daily_orders = [r for r in selected_orders if r["date"] == day.isoformat()]
        daily_rows = [r for r in selected_days if r["date"] == day.isoformat()]
        value = summarize(daily_orders, daily_rows)
        observed = bool(daily_orders or daily_rows)
        trend.append(
            {
                "date": day,
                "observed": observed,
                "gmv": value["gmv"],
                "orders": value["orders"] if observed else None,
                "ad_spend": value["ad_spend"],
                "operating_profit": value["operating_profit"],
            }
        )
    month = f"{end:%Y-%m}"
    month_start = end.replace(day=1)
    month_orders = [r for r in orders if within(r, month_start, end)]
    month_days = [r for r in day_rows if within(r, month_start, end)]
    monthly_gmv = summarize(month_orders, month_days)["gmv"]
    targets = [
        r.content
        for r in records
        if r.kind == "business_target"
        and r.content["month"] == month
        and r.content["currency"] == currency
        and in_shop(r.content)
    ]
    target = (
        sum_amount(targets, "gmv_target", source_required=True)
        if len({r["shop_key"] for r in targets}) == len(expected_shops)
        else None
    )
    inventory = [
        r.content
        for r in records
        if r.kind == "business_inventory"
        and in_shop(r.content)
        and r.content.get("active")
    ]
    low = sum(0 < r["stock"] < r["warning_threshold"] for r in inventory)
    out = sum(r["stock"] == 0 for r in inventory)
    products = {r.key: r.content["title"] for r in records if r.kind == "product"}
    shops = []
    for key, name in shop_names.items():
        value = summarize(
            [r for r in all_orders if r["shop_key"] == key and within(r, start, end)],
            [r for r in all_days if r["shop_key"] == key and within(r, start, end)],
        )
        shops.append(
            {
                "key": key,
                "name": name,
                "gmv": value["gmv"],
                "orders": value["orders"],
                "ad_spend": value["ad_spend"],
                "operating_profit": value["operating_profit"],
            }
        )
    notices = [
        {
            "level": "info",
            "title": "合成数据演示",
            "detail": "所有经营记录来自本地合成样例；平台同步、真实财务核算与 AI 诊断尚未接入。",
        }
    ]
    if not selected_orders and not selected_days:
        notices.append(
            {
                "level": "warning",
                "title": "当前范围没有数据",
                "detail": "导入 / 实时来源尚未接入；演示来源可选择 2026-09-01 至 2026-10-30。",
            }
        )
    if totals["operating_profit"] is None and selected_orders:
        notices.append(
            {
                "level": "warning",
                "title": "利润资料不完整",
                "detail": "部分订单成本或广告费用缺失，未将缺失值按零计入利润。",
            }
        )
    if low + out:
        notices.append(
            {
                "level": "warning",
                "title": f"{low + out} 个 SKU 需关注",
                "detail": f"合成库存快照：偏低 {low} 个、缺货 {out} 个；该快照不随经营日期变化。",
            }
        )
    if not complete:
        notices.append(
            {
                "level": "info",
                "title": "环比覆盖不足",
                "detail": "前一等长区间的数据覆盖不足，不展示变化率。",
            }
        )
    if not coverage_complete and (selected_orders or selected_days):
        notices.append(
            {
                "level": "warning",
                "title": "所选区间覆盖不完整",
                "detail": f"{span} 天中仅 {coverage_days} 天具备全部所选店铺的日记录；汇总仅含已知记录，缺失日期不补零，环比不展示。",
            }
        )
    if len(currencies) > 1:
        notices.append(
            {
                "level": "info",
                "title": "币种分别核算",
                "detail": f"当前仅汇总 {currency}；其他币种未进行换算或合并。",
            }
        )
    return BusinessOverview.model_validate(
        {
            "data_mode": data_mode,
            "currency": currency,
            "currencies": currencies,
            "source_timezone": "America/Los_Angeles",
            "attribution_window": "7d_click_1d_view",
            "generated_at": now(),
            "available_start": available_start,
            "available_end": available_end,
            "start_date": start,
            "end_date": end,
            "previous_start": previous_start,
            "previous_end": previous_end,
            "has_data": bool(selected_orders or selected_days),
            "coverage_complete": coverage_complete,
            "coverage_days": coverage_days,
            "comparison_complete": complete,
            "shops": [{"key": key, "name": name} for key, name in shop_names.items()],
            "selected_shop": shop,
            "totals": totals,
            "previous": previous,
            "gmv_change": gmv_change,
            "trend": trend,
            "content_mix": compose_mix(selected_orders, "content_type", CONTENT),
            "traffic_mix": compose_mix(selected_orders, "traffic_source", TRAFFIC),
            "shop_results": sorted(
                shops,
                key=lambda r: (
                    Decimal(r["gmv"]) if r["gmv"] is not None else Decimal("-Infinity")
                ),
                reverse=True,
            ),
            "recent_orders": [
                {
                    "order_number": r["order_number"],
                    "shop_name": shop_names[r["shop_key"]],
                    "product_name": products.get(r["product_key"], "演示商品"),
                    "ordered_at": r["ordered_at"],
                    "amount": r["paid_amount"],
                    "content_type": CONTENT.get(r["content_type"], "其他"),
                    "traffic_source": TRAFFIC.get(r["traffic_source"], "其他"),
                }
                for r in sorted(
                    selected_orders, key=lambda r: r["ordered_at"], reverse=True
                )[:6]
            ],
            "inventory_products": len({r["product_key"] for r in inventory})
            if inventory
            else None,
            "inventory_skus": len(inventory) if inventory else None,
            "inventory_low": low if inventory else None,
            "inventory_out": out if inventory else None,
            "inventory_observed_at": max(
                (r["observed_at"] for r in inventory), default=None
            ),
            "target_month": month,
            "target_as_of": end,
            "monthly_gmv": monthly_gmv,
            "monthly_target": money(target),
            "monthly_progress": ratio(
                Decimal(monthly_gmv) if monthly_gmv is not None else None, target
            ),
            "notices": notices,
            "source_counts": {
                "paid_orders": len(selected_orders),
                "shop_days": len(selected_days),
                "inventory_skus": len(inventory),
            },
            "definitions": DEFINITIONS,
        }
    )


class OverviewQuery:
    def __init__(
        self,
        data_mode: Literal["demo", "imported", "live"] = "demo",
        shop: str = Query(default="all", max_length=100),
        days: int = Query(default=7, ge=1, le=366),
        start_date: date | None = None,
        end_date: date | None = None,
        currency: str = Query(default="USD", pattern="^[A-Z]{3}$"),
    ):
        self.values = dict(
            data_mode=data_mode,
            shop=shop,
            days=days,
            start_date=start_date,
            end_date=end_date,
            currency=currency,
        )


@router.get("/overview", response_model=BusinessOverview)
def get_overview(
    query: OverviewQuery = Depends(),
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    return overview(db, identity, **query.values)


@router.get("/overview/export")
def export_overview(
    query: OverviewQuery = Depends(),
    identity=Depends(current_identity),
    db=Depends(db_session),
):
    result = overview(db, identity, **query.values)
    buffer = StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "date",
            "data_mode",
            "shop",
            "currency",
            "source_timezone",
            "observed",
            "gmv",
            "orders",
            "ad_spend",
            "operating_profit",
        ]
    )
    # Export only the current view's daily measurements. No identity-bearing source rows.
    for row in result.trend:
        writer.writerow(
            [
                row.date,
                result.data_mode,
                result.selected_shop,
                result.currency,
                result.source_timezone,
                row.observed,
                row.gmv,
                row.orders,
                row.ad_spend,
                row.operating_profit,
            ]
        )
    return Response(
        buffer.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="linkstar-overview-{result.start_date}-{result.end_date}.csv"'
        },
    )
