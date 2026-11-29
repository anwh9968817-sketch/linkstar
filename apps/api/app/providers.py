"""Model protocol adapter; business behavior lives in registered strategy plugins."""

from .model_contracts import (
    DemoInput as DemoInput,
    Final as Final,
    NeedInput as NeedInput,
    ToolCalls as ToolCalls,
    ToolCall,
)
from .plugins.contracts import DataEnvelope, ExecutionPlan, PluginError
from .plugins.registry import REGISTRY
from .plugins.demo_data import inspect_demo_data as inspect_demo_data
from .plugins.demo_logic import ads as ads, selection as selection


class DeterministicDemoProvider:
    async def capabilities(self):
        return {"tool_calling": True, "structured_output": True, "mode": "demo"}

    async def health(self):
        return {"status": "available", "mode": "demo"}

    async def generate(self, request):
        inputs = DemoInput.model_validate(request["input"])
        if inputs.missing_language:
            return NeedInput(questions=["请补充并确认目标语言字段 language"])
        plan = ExecutionPlan.model_validate(request["execution_plan"])
        strategy, connector = REGISTRY.resolve(plan, request["template_key"])
        if "tool_result" not in request:
            return ToolCalls(
                calls=[
                    ToolCall(
                        name=connector.tool_name,
                        arguments={"capability": plan.capability},
                    )
                ]
            )
        envelope = DataEnvelope.model_validate(request["tool_result"])
        if (
            envelope.capability != plan.capability
            or envelope.connector_id != plan.connector.id
            or envelope.connector_version != plan.connector.version
            or envelope.data_mode != plan.data_mode
        ):
            raise PluginError("PLUGIN_DATA_MISMATCH")
        params = strategy.parameters.model_validate(plan.parameters)
        content = strategy.execute(inputs, envelope.data, params)
        if (
            not isinstance(content, dict)
            or not isinstance(content.get("title"), str)
            or not content["title"].strip()
        ):
            raise PluginError("PLUGIN_OUTPUT_INVALID")
        if strategy.validate:
            strategy.validate(content)
        return Final(
            content=content, source_refs=[r["source_ref"] for r in envelope.data]
        )
