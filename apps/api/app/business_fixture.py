"""Versioned, fictional business records. No source HTML data or credentials are reused."""

from datetime import date, timedelta
from decimal import Decimal


def business_fixture():
    rows = []
    start = date(2026, 9, 1)
    for day_index in range(60):
        day = start + timedelta(days=day_index)
        # October ad totals reconcile with the original 30-day ad demo fixture.
        ad_index = day_index - 30
        spend = Decimal(10 + ad_index) if ad_index >= 0 else Decimal(8 + day_index % 13)
        ad_revenue = (
            Decimal(50 + ad_index * 5) if ad_index >= 0 else Decimal(35 + day_index * 2)
        )
        for shop in (1, 2):
            shop_key = f"demo-shop-{shop}"
            prefix = f"{shop_key}:{day.isoformat()}"
            count = 9 + (day_index * 3 + shop * 7) % 13
            for order_index in range(count):
                units = 1 + int(order_index % 7 == 0)
                unit_price = Decimal(
                    ["39.99", "24.50", "59.90"][(order_index + day_index + shop) % 3]
                )
                amount = unit_price * units
                affiliate = (order_index + shop + day_index) % 3 == 2
                # All amounts are explicit accounting inputs, not inferred from topline GMV.
                rows.append(
                    (
                        "business_order",
                        f"{prefix}:{order_index:03}",
                        {
                            "shop_key": shop_key,
                            "date": day.isoformat(),
                            "currency": "USD",
                            "order_number": f"DEMO-{day:%m%d}-{shop}-{order_index + 1:03}",
                            "ordered_at": f"{day.isoformat()}T{8 + order_index % 12:02}:15:00-07:00",
                            "buyer_key": f"synthetic-buyer-{(day_index * 7 + order_index + shop * 41) % 190:03}",
                            "product_key": ["dashcam", "organizer", "mount"][
                                order_index % 3
                            ],
                            "units": units,
                            "paid_amount": str(amount),
                            "status": "paid",
                            "refund_amount": str(
                                unit_price
                                if (day_index + order_index + shop) % 29 == 0
                                else Decimal(0)
                            ),
                            "cogs": str(
                                Decimal(["15.20", "8.40", "21.10"][order_index % 3])
                                * units
                            ),
                            "fulfillment": "4.50",
                            "platform_fees": str(
                                (amount * Decimal("0.06")).quantize(Decimal(".01"))
                            ),
                            "affiliate_commission": str(
                                (amount * Decimal("0.10")).quantize(Decimal(".01"))
                            )
                            if affiliate
                            else "0",
                            "content_type": ["video", "live", "product_card"][
                                (order_index + day_index) % 3
                            ],
                            "traffic_source": "affiliate"
                            if affiliate
                            else ["organic", "ads"][(order_index + day_index) % 2],
                        },
                    )
                )
            weight = Decimal("0.6") if shop == 1 else Decimal("0.4")
            rows.append(
                (
                    "business_day",
                    prefix,
                    {
                        "shop_key": shop_key,
                        "date": day.isoformat(),
                        "currency": "USD",
                        "impressions": 11000 + day_index * 211 + shop * 1700,
                        "clicks": 220 + day_index * 7 + shop * 45,
                        "add_to_cart": 42 + (day_index * 2 + shop * 5) % 31,
                        "ad_spend": str((spend * weight).quantize(Decimal(".01"))),
                        "ad_attributed_revenue": str(
                            (ad_revenue * weight).quantize(Decimal(".01"))
                        ),
                        "source_timezone": "America/Los_Angeles",
                        "attribution_window": "7d_click_1d_view",
                    },
                )
            )
    for shop in (1, 2):
        for index, product_key in enumerate(["dashcam", "organizer", "mount"]):
            rows.append(
                (
                    "business_inventory",
                    f"demo-shop-{shop}:{product_key}",
                    {
                        "shop_key": f"demo-shop-{shop}",
                        "product_key": product_key,
                        "sku": f"DEMO-S{shop}-{index + 1:03}",
                        "stock": [54, 8, 0][(index + shop - 1) % 3],
                        "warning_threshold": 12,
                        "active": True,
                        "observed_at": "2026-10-31T08:00:00Z",
                    },
                )
            )
        for month in ("2026-09", "2026-10"):
            rows.append(
                (
                    "business_target",
                    f"demo-shop-{shop}:{month}",
                    {
                        "shop_key": f"demo-shop-{shop}",
                        "month": month,
                        "currency": "USD",
                        "gmv_target": "22000" if shop == 1 else "20000",
                    },
                )
            )
    return rows
