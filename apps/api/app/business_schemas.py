from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


class BusinessShop(BaseModel):
    key: str
    name: str


class BusinessTotals(BaseModel):
    gmv: str | None
    orders: int
    unique_buyers: int
    units_sold: int
    refunds: str | None
    cogs: str | None
    fulfillment: str | None
    platform_fees: str | None
    affiliate_commission: str | None
    ad_spend: str | None
    ad_attributed_revenue: str | None
    net_revenue: str | None
    gross_profit: str | None
    operating_profit: str | None
    operating_margin: str | None
    roas: str | None
    average_order_value: str | None
    units_per_order: str | None
    impressions: int | None
    clicks: int | None
    add_to_cart: int | None
    conversion_rate: str | None
    gpm: str | None


class BusinessTrend(BaseModel):
    date: date
    observed: bool
    gmv: str | None
    orders: int | None
    ad_spend: str | None
    operating_profit: str | None


class BusinessMix(BaseModel):
    key: str
    label: str
    amount: str
    share: str | None


class BusinessShopResult(BaseModel):
    key: str
    name: str
    gmv: str | None
    orders: int
    ad_spend: str | None
    operating_profit: str | None


class BusinessOrderView(BaseModel):
    order_number: str
    shop_name: str
    product_name: str
    ordered_at: datetime
    amount: str
    content_type: str
    traffic_source: str


class BusinessNotice(BaseModel):
    level: Literal["info", "warning"]
    title: str
    detail: str


class BusinessOverview(BaseModel):
    data_mode: Literal["demo", "imported", "live"]
    currency: str
    currencies: list[str]
    source_timezone: str
    attribution_window: str
    generated_at: datetime
    available_start: date | None
    available_end: date | None
    start_date: date
    end_date: date
    previous_start: date
    previous_end: date
    has_data: bool
    coverage_complete: bool
    coverage_days: int
    comparison_complete: bool
    shops: list[BusinessShop]
    selected_shop: str
    totals: BusinessTotals
    previous: BusinessTotals
    gmv_change: str | None
    trend: list[BusinessTrend]
    content_mix: list[BusinessMix]
    traffic_mix: list[BusinessMix]
    shop_results: list[BusinessShopResult]
    recent_orders: list[BusinessOrderView]
    inventory_products: int | None
    inventory_skus: int | None
    inventory_low: int | None
    inventory_out: int | None
    inventory_observed_at: datetime | None
    target_month: str
    target_as_of: date
    monthly_gmv: str | None
    monthly_target: str | None
    monthly_progress: str | None
    notices: list[BusinessNotice]
    source_counts: dict[str, int]
    definitions: dict[str, str]
