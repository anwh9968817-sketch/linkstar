from datetime import date, timedelta

from sqlalchemy import select

from .db import Agent, AgentConfig, DemoRecord, Department, Membership

DEPARTMENTS = [
    (
        "content",
        "短视频内容部",
        "#9476d2",
        [
            ("supervisor", "内容主管"),
            ("planner", "内容编导专员"),
            ("producer", "视频制作专员"),
        ],
    ),
    (
        "bd",
        "达人 BD 部",
        "#638fc8",
        [
            ("supervisor", "BD 主管"),
            ("researcher", "达人研究专员"),
            ("coordinator", "合作跟进专员"),
        ],
    ),
    (
        "selection",
        "选品研究部",
        "#5a9e85",
        [
            ("supervisor", "选品主管"),
            ("researcher", "市场研究专员"),
            ("analyst", "商品测算专员"),
        ],
    ),
    (
        "ads",
        "广告增长部",
        "#cf985c",
        [
            ("supervisor", "广告主管"),
            ("analyst", "投放分析专员"),
            ("experimenter", "素材实验专员"),
        ],
    ),
]


def seed_organization(db, org):
    for key, name, color, roles in DEPARTMENTS:
        if not db.scalar(
            select(Department).where(
                Department.org_id == org.id, Department.department_key == key
            )
        ):
            db.add(
                Department(org_id=org.id, department_key=key, name=name, color=color)
            )
        supervisor_id = None
        for suffix, title in roles:
            role_key = f"{key}_{suffix}"
            agent = db.scalar(
                select(Agent).where(Agent.org_id == org.id, Agent.role_key == role_key)
            )
            if not agent:
                agent = Agent(
                    org_id=org.id,
                    role_key=role_key,
                    name=title,
                    department_key=key,
                    supervisor_id=supervisor_id,
                )
                db.add(agent)
                db.flush()
                config = AgentConfig(
                    org_id=org.id,
                    agent_id=agent.id,
                    config={
                        "role_key": role_key,
                        "instructions": "仅在已授权资料内完成岗位任务；演示结果明确标识。",
                        "tools": ["inspect_demo_data"],
                        "model_policy": "demo",
                        "max_model_calls": 12,
                        "max_tool_calls": 20,
                        "allow_external": False,
                    },
                )
                db.add(config)
                db.flush()
                agent.active_config_id = config.id
            if suffix == "supervisor":
                supervisor_id = agent.id


def demo_fixture():
    records = []
    for key, title in [
        ("dashcam", "四摄行车记录仪"),
        ("organizer", "车载收纳盒"),
        ("mount", "车载手机支架"),
    ]:
        records.append(
            (
                "product",
                key,
                {
                    "title": title,
                    "currency": "USD",
                    "notice": "完全合成的演示产品资料，参数待企业确认",
                    "facts_confirmed": False,
                },
            )
        )
    for i in range(2):
        records.append(
            (
                "shop",
                f"demo-shop-{i + 1}",
                {"name": f"演示店铺 {i + 1}", "market": "US", "connected": False},
            )
        )
    for i in range(50):
        records.append(
            (
                "creator",
                f"creator-{i:03}",
                {
                    "platform_creator_id": f"synthetic-{i:03}",
                    "handle": f"demo_auto_{i:03}",
                    "market": "US",
                    "language": "es-US" if i % 3 == 0 else "en-US",
                    "categories": ["auto"] if i % 4 != 0 else ["home"],
                    "followers": 1000 + i * 1234,
                    "recent_views": 500 + i * 411,
                    "observed_at": "2026-11-01T00:00:00Z",
                    "profile_url": f"https://example.invalid/creator/{i}",
                },
            )
        )
    for i in range(30):
        records.append(
            (
                "ad",
                f"day-{i:02}",
                {
                    "date": (date(2026, 10, 1) + timedelta(days=i)).isoformat(),
                    "impressions": 1000 + i * 70,
                    "clicks": 20 + i,
                    "spend": str(10 + i),
                    "attributed_orders": 2 + i % 5,
                    "attributed_revenue": str(50 + i * 5),
                    "currency": "USD",
                    "source_timezone": "America/Los_Angeles",
                    "attribution_window": "7d_click_1d_view",
                    "grain": "account_day",
                },
            )
        )
    for key, cogs in [("complete", "18.50"), ("missing-cost", None)]:
        records.append(
            (
                "cost",
                key,
                {
                    "title": f"演示成本表 · {key}",
                    "currency": "USD",
                    "net_revenue": "59.99",
                    "cogs": cogs,
                    "inbound_freight": "2.50",
                    "fulfillment": "5",
                    "platform_fees": "3.60",
                    "creator_commission": "6",
                    "expected_return_cost": "1.20",
                    "other_variable_costs": "0.50",
                    "allocated_ad_cost_per_order": "8",
                },
            )
        )
    from .business_fixture import business_fixture

    return records + business_fixture()


def seed_demo(db, org, user):
    existing = set(
        db.execute(
            select(DemoRecord.kind, DemoRecord.key).where(DemoRecord.org_id == org.id)
        ).all()
    )
    for kind, key, content in demo_fixture():
        if (kind, key) not in existing:
            db.add(DemoRecord(org_id=org.id, kind=kind, key=key, content=content))
    db.flush()
    from types import SimpleNamespace
    from .schemas import TaskCreate
    from .services import create_task

    member = db.scalar(select(Membership).where(Membership.user_id == user.id))
    from .auth import Identity

    identity = Identity(user, member, SimpleNamespace())
    for key, goal, inputs in [
        (
            "content_package",
            "为演示行车记录仪准备 30 秒西语脚本与制作资料包",
            {"duration_seconds": 30, "language": "es-US"},
        ),
        (
            "bd_shortlist",
            "筛选美国西语汽车类达人，准备待人工确认的邀约草稿",
            {"candidate_limit": 20},
        ),
        ("selection_analysis", "对比两套演示成本，核对缺失项与贡献利润", {}),
        ("ads_analysis", "复盘 30 天合成广告记录，输出可复核的聚合指标", {}),
    ]:
        create_task(
            db,
            identity,
            TaskCreate(template_key=key, goal=goal, input=inputs),
            f"seed-v1-{key}",
            "seed-demo",
        )
