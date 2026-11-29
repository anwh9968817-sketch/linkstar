from decimal import Decimal

from pydantic import ConfigDict, Field
from ..model_contracts import DemoInput

from .contracts import Connector, Manifest, NoParameters, PluginError, Strategy
from .demo_data import inspect_demo_data
from .demo_logic import ads, generate_content, selection, shortlist

CAPABILITIES = {
    "product.facts.v1": "product",
    "creator.candidates.v1": "creator",
    "product.unit-costs.v1": "cost",
    "ads.metrics.v1": "ad",
}


def read_demo(db, org_id, capability):
    if capability not in CAPABILITIES:
        raise PluginError("PLUGIN_CAPABILITY_MISSING")
    return inspect_demo_data(db, org_id, {"kind": CAPABILITIES[capability]})


def content(inputs, data, config):
    return generate_content(inputs, data)


def creators(inputs, data, config):
    return shortlist(inputs, data)


def contribution(inputs, data, config):
    return selection(data)


def advertising(inputs, data, config):
    return ads(data)


def validate_content(content):
    shots = content.get("shots", [])
    if (
        not shots
        or shots[0]["start_sec"] != 0
        or shots[-1]["end_sec"] != content["total_duration_seconds"]
    ):
        raise PluginError("CONTENT_DURATION_INVALID")
    if any(s["end_sec"] <= s["start_sec"] for s in shots):
        raise PluginError("CONTENT_TIMECODE_INVALID")
    if any(a["end_sec"] != b["start_sec"] for a, b in zip(shots, shots[1:])):
        raise PluginError("CONTENT_TIMECODE_INVALID")


class AdvertisingCeilingParameters(NoParameters):
    model_config = ConfigDict(extra="forbid", strict=True)
    target_contribution: str = Field(
        default="3.00",
        title="目标单件贡献利润（USD）",
        pattern=r"^\d{1,6}(\.\d{1,4})?$",
        description="扣除广告后希望保留的单件贡献利润；仅用于 USD 合成成本。",
    )


def advertising_ceiling(inputs, data, config):
    target = Decimal(config.target_contribution)
    results = []
    for row in selection(data)["results"]:
        before = row["unit_contribution_before_ads"]
        missing = list(row["missing_fields"])
        if row.get("currency") != "USD":
            missing.append("USD_currency_required")
        amount = (
            Decimal(before) - target if before is not None and not missing else None
        )
        results.append(
            {
                **row,
                "status": "incomplete" if missing else "complete",
                "missing_fields": missing,
                "target_contribution": str(target),
                "target_feasible_before_ads": amount >= 0
                if amount is not None
                else None,
                "ad_cost_ceiling_per_order": str(max(Decimal(0), amount))
                if amount is not None
                else None,
            }
        )
    return {
        "title": "演示目标利润与单单广告成本上限",
        "formula": "单单广告成本上限 = max(0, 广告前单件贡献利润 - 目标单件贡献利润)",
        "notice": "USD 合成资料测算；不是可直接执行的广告日预算。缺成本不填零，目标不可达时明确标记。",
        "results": results,
    }


def manifest(id, name, description, kind, departments, capabilities):
    return Manifest(
        id=id,
        version="1.0.0",
        name=name,
        description=description,
        kind=kind,
        departments=departments,
        capabilities=capabilities,
    )


def builtins():
    specs = [
        (
            "content.script-package",
            "六镜头脚本资料包",
            "按产品资料编排六镜头，核验时长与连续时间码。",
            "content_package",
            "content",
            "content_planner",
            "product.facts.v1",
            content,
            generate_content,
            validate_content,
        ),
        (
            "bd.creator-match",
            "条件匹配达人",
            "按市场、语言、类目筛选与去重，只生成邀约草稿。",
            "bd_shortlist",
            "bd",
            "bd_researcher",
            "creator.candidates.v1",
            creators,
            shortlist,
            None,
        ),
        (
            "selection.unit-contribution",
            "产品贡献利润",
            "核对单件可变成本与广告后贡献，列出缺失字段。",
            "selection_analysis",
            "selection",
            "selection_analyst",
            "product.unit-costs.v1",
            contribution,
            selection,
            None,
        ),
        (
            "ads.metric-review",
            "广告指标复盘",
            "按币种、时区、归因窗口分组，分母为零时留空。",
            "ads_analysis",
            "ads",
            "ads_analyst",
            "ads.metrics.v1",
            advertising,
            ads,
            None,
        ),
    ]
    strategies = [
        Strategy(
            manifest=manifest(
                id, name, description, "strategy", (department,), (capability,)
            ),
            template=template,
            role=role,
            execute=execute,
            default=True,
            sources=(source, DemoInput),
            validate=validate,
        )
        for id, name, description, template, department, role, capability, execute, source, validate in specs
    ]
    strategies.append(
        Strategy(
            manifest=manifest(
                "selection.ad-cost-ceiling",
                "目标利润与广告上限",
                "按目标利润测算可承受的单单广告成本，识别不可达目标。",
                "strategy",
                ("selection",),
                ("product.unit-costs.v1",),
            ),
            template="selection_analysis",
            role="selection_analyst",
            execute=advertising_ceiling,
            parameters=AdvertisingCeilingParameters,
            sources=(selection, DemoInput),
        )
    )
    connector = Connector(
        manifest=manifest(
            "source.synthetic",
            "本地合成资料",
            "提供四个部门的合成样例；没有连接真实店铺或外部平台。",
            "connector",
            ("content", "bd", "selection", "ads"),
            tuple(CAPABILITIES),
        ),
        read=read_demo,
        sources=(inspect_demo_data,),
    )
    return [connector, *strategies]
