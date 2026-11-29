"""Existing deterministic business functions, now owned by strategy plugins."""

from decimal import Decimal


def decimal(value):
    return Decimal(str(value))


def ratio(a, b):
    return str(decimal(a) / decimal(b)) if decimal(b) else None


def generate_content(inputs, rows):
    product = next((r for r in rows if r["key"] == inputs.product_key), None)
    if not product:
        raise ValueError("PRODUCT_NOT_FOUND")
    duration = inputs.duration_seconds
    text = {
        "es-US": [
            "Cada viaje tiene su historia.",
            "Prepara tu próxima aventura.",
            "Mira los detalles del producto.",
            "Encuentra tu propio camino.",
            "Un nuevo día, un nuevo destino.",
            "Conoce más antes de elegir.",
        ],
        "en-US": [
            "Every journey has a story.",
            "Get ready for your next adventure.",
            "Take a closer look at the product.",
            "Find your own way.",
            "A new day, a new destination.",
            "Learn more before you choose.",
        ],
        "zh-CN": [
            "每一次出发，都有新的故事。",
            "准备好下一段旅程。",
            "近距离看看产品细节。",
            "找到适合自己的出行方式。",
            "新的一天，从容出发。",
            "了解清楚，再做选择。",
        ],
    }[inputs.language]
    shots = [
        dict(
            shot_id=f"S{i + 1:02}",
            start_sec=round(i * duration / 6, 3),
            end_sec=round((i + 1) * duration / 6, 3),
            visual=f"原创演示镜头 {i + 1}：{product['title']}，自然光车内场景",
            action="第一人称展示产品外观，不演示未经确认的功能",
            camera="固定近景" if i % 2 else "缓慢推进",
            dialogue=text[i],
            sound="轻节奏器乐（需自行取得授权）",
            product_requirements="演示资料，待企业确认；不添加性能承诺",
            asset_ids=[],
        )
        for i in range(6)
    ]
    return dict(
        title=f"{product['title']} · {duration} 秒制作资料包",
        total_duration_seconds=duration,
        language=inputs.language,
        notice="确定性演示内容，非真实模型输出；这是脚本与制作资料，不是视频成片。",
        shots=shots,
        dialogue=" ".join(text),
        product_facts=[product],
        unresolved_questions=["产品参数、素材授权和正式文案需企业确认"],
        generation_prompt="按上述六镜头与时长准备制作；只展示已确认的产品事实，不添加功能或安全承诺。",
    )


def shortlist(inputs, rows):
    unique = {}
    for row in rows:
        if (
            row.get("market") == inputs.market
            and row.get("language") == inputs.language
            and "auto" in row.get("categories", [])
        ):
            unique.setdefault(row["platform_creator_id"], row)
    selected = list(unique.values())[: inputs.candidate_limit]
    return {
        "title": "演示达人候选名单与邀约草稿",
        "requested": inputs.candidate_limit,
        "actual": len(selected),
        "reason": "只返回符合美国、所选语言、汽车类目条件的实际合成记录；不足时不补造。",
        "candidates": [
            {
                "creator_id": r["platform_creator_id"],
                "handle": r["handle"],
                "matched_filters": [inputs.market, inputs.language, "auto"],
                "evidence_refs": [r["source_ref"]],
                "missing_fields": ["真实合作条件"],
                "recommendation": "按已存在字段匹配，需人工核验",
                "cooperation_status": "not_contacted",
                "draft": f"Hi {r['handle']}, we would like to discuss a potential collaboration. Details require confirmation.",
                "draft_language": "en-US",
                "outreach_status": "draft_only",
            }
            for r in selected
        ],
    }


def selection(rows):
    results = []
    keys = [
        "cogs",
        "inbound_freight",
        "fulfillment",
        "platform_fees",
        "creator_commission",
        "expected_return_cost",
        "other_variable_costs",
    ]
    for row in rows:
        missing = [k for k in ["net_revenue", *keys] if row.get(k) is None]
        before = (
            decimal(row["net_revenue"])
            - sum((decimal(row[k]) for k in keys), Decimal(0))
            if not missing
            else None
        )
        after = (
            before - decimal(row["allocated_ad_cost_per_order"])
            if before is not None and row.get("allocated_ad_cost_per_order") is not None
            else None
        )
        results.append(
            {
                **row,
                "status": "incomplete" if missing else "complete",
                "missing_fields": missing,
                "unit_contribution_before_ads": str(before)
                if before is not None
                else None,
                "unit_contribution_after_ads": str(after)
                if after is not None
                else None,
            }
        )
    return {
        "title": "演示产品贡献利润测算",
        "formula": "net_revenue - cogs - inbound_freight - fulfillment - platform_fees - creator_commission - expected_return_cost - other_variable_costs",
        "assumptions": "net_revenue 已扣折扣、退款与税费，成本均按单件 USD；不与其他币种合并。",
        "results": results,
    }


def ads(rows):
    groups = {}
    for row in rows:
        key = (row["currency"], row["source_timezone"], row["attribution_window"])
        sums = groups.setdefault(
            key,
            {
                k: Decimal(0)
                for k in [
                    "impressions",
                    "clicks",
                    "spend",
                    "attributed_orders",
                    "attributed_revenue",
                ]
            },
        )
        for field in sums:
            sums[field] += decimal(row[field])
    summaries = []
    for (currency, timezone, window), sums in groups.items():
        summaries.append(
            {
                "currency": currency,
                "source_timezone": timezone,
                "attribution_window": window,
                **{k: str(v) for k, v in sums.items()},
                "ctr": ratio(sums["clicks"], sums["impressions"]),
                "cpc": ratio(sums["spend"], sums["clicks"]),
                "cpm": ratio(sums["spend"] * 1000, sums["impressions"]),
                "cpa": ratio(sums["spend"], sums["attributed_orders"]),
                "roas": ratio(sums["attributed_revenue"], sums["spend"]),
            }
        )
    return {
        "title": "演示广告报表复盘",
        "summaries": summaries,
        "row_count": len(rows),
        "trend": rows,
        "notes": [
            "指标采用合计分子 / 合计分母，零分母返回 null。",
            "归因收入不等于企业净收入；素材导致变化仅为待验证假设。",
        ],
        "experiments": ["保持预算不变，测试两种开场；由真人确认样本量与观察窗口。"],
    }
