# 插件式架构 v1

## 用户目标与边界

用户要求选品、内容、达人 BD、广告等板块都能组合不同方法和数据平台。采用模块化单体与统一 worker，保留现有 React/FastAPI/PostgreSQL；不重写办公室、权限、审批或经营总览。

核心分离是“如何处理”和“从哪里取得数据”。选品的贡献利润、目标利润、趋势发现、评价痛点等是策略；FastMoss、Kalodata、文件或自有店铺等是数据连接。多个方法可以复用一个连接，满足同一数据能力的连接也能服务同一方法。

当前实现的是可信内置插件基础，只有演示数据和演示模型。外部平台名不是已安装插件；没有下载第三方仓库、安装市场、上传任意代码或沙箱执行能力。

## 运行关系

```mermaid
flowchart LR
  A[业务任务：选择方法和资料] --> B[冻结执行计划]
  B --> C[统一 worker]
  C --> D[策略插件]
  D --> E[声明所需数据能力]
  E --> F[数据连接插件]
  F --> G[带来源的统一数据]
  G --> D
  D --> H[结构化成果与校验]
  H --> I[文件、审计与真人验收]
```

注册与版本校验、企业/部门授权、启停、队列、检查点、限额、工具许可和审批由宿主负责。策略负责业务分析及专属验收；连接器负责授权范围内的数据取得与字段归一。模型负责已有工具/最终输出协议，不负责选择企业、任意文件路径或外部 URL。

本轮没有实现多策略 DAG、跨部门独立 run 或主管派工。一个任务的 v1 计划选择一个策略、一个连接及一个能力版本；组合工作流、多个连接联合证据是后续扩展。

## 已注册的插件

| ID | 类型 | 范围 |
| --- | --- | --- |
| content.script-package | 策略 | 六镜头脚本资料包与时间码校验 |
| bd.creator-match | 策略 | 条件筛选、去重与邀约草稿 |
| selection.unit-contribution | 策略 | 原单件贡献利润测算 |
| selection.ad-cost-ceiling | 策略 | 新增目标利润与单单广告成本上限 |
| ads.metric-review | 策略 | 币种/时区/归因窗口分组复盘 |
| source.synthetic | 连接 | 企业内四类合成资料，未连接真实平台 |

新增选品方法有参数 `target_contribution`，为非负十进制字符串，单位 USD。上限为 `max(0, 广告前单件贡献利润 − 目标利润)`；目标不可达明确返回 false，缺少成本或币种不兼容时返回 incomplete/null。它不是广告日预算或投放指令。

## SDK 和数据能力

代码入口是 `apps/api/app/plugins/`：

- `contracts.py`：Manifest、Strategy、Connector、ExecutionPlan、DataEnvelope。
- `registry.py`：显式注册、重复/类型/兼容性校验及加载版本指纹。
- `builtin.py`：内置插件声明、参数与执行入口。
- `demo_logic.py` / `demo_data.py`：原业务函数和企业作用域数据读取。
- `runtime.py`：任务计划、部署策略、启停检查与受控数据调用。
- `api.py`：授权目录、启停 API 与 OpenAPI schema。

Manifest 声明稳定 ID、语义版本、SDK 主版本、类型、适用部门、数据能力、支持的数据模式及外部访问需求。策略另外声明任务流程、执行岗位、参数模型、执行和可选校验函数；连接器声明数据读取入口和工具名。参数 schema 来自 Pydantic，禁止未知键；当前表单支持内置策略所需的字符串参数，复杂参数表单尚未实现。

| 能力版本 | 统一数据字段约定 |
| --- | --- |
| product.facts.v1 | 产品 key、title、明确标记的事实状态；内容方法使用现有合成事实 |
| creator.candidates.v1 | platform_creator_id、handle、market、language、categories；缺失字段不补造 |
| product.unit-costs.v1 | currency、net_revenue、货品/头程/履约/平台/佣金/退货/其他可变成本；广告分摊可空 |
| ads.metrics.v1 | 日期、currency、source_timezone、attribution_window、曝光/点击/消耗/归因订单和收入 |

每条记录带 `source_ref`；DataEnvelope 带能力版本、连接器 ID/版本、数据模式和 records。当前 Python 字段名沿用 `data`。真实平台适配器需要明确时间、币种、站点、缺失字段和估算/自有实绩，再映射到对应能力；不能直接把供应商原始返回塞给所有策略。v1 包络是通用校验，完整的各能力行级 schema 与数据质量报告仍需在真实导入阶段补齐。

协议已预留 demo/imported/live 模式；当前宿主只允许 demo 且禁止外部访问。注册到目录不自动获得网络、账户、发布、外联或预算权限。真实连接器需要在后续阶段同时实现凭据引用、数据授权、超时/租约续期、费用限制和失败恢复；不能绕过当前部署策略直接启用。

## 新增方法的开发方式

1. 新建策略模块，定义参数模型和 `execute(inputs, rows, parameters)`，返回至少有非空 title 的 JSON 对象；业务专属要求由 validator 检查。
2. 声明 Manifest、适用部门和能力版本，创建 Strategy，加入显式注册列表。保留原默认方法；同一流程只能有一个默认方法。
3. 将实际业务函数和共享依赖加入 `sources`，用于源代码指纹。没有列入的外部依赖不会被这个指纹自动追踪。
4. 增加有意义的业务/边界验收，更新版本并共同重启 API 与 worker。目录和任务方法选择从 API 取得，不需要增加模型 provider 或 worker 的业务分支。

新增连接器的基本形态是 `read(db, org_id, capability)`，其中 org_id 由宿主注入。对同一能力返回统一包络数据，注册 Connector 即可参与兼容检查。当前同步读取接口只用于短时本地合成读取；长时网络 IO 需要先完成宿主执行控制扩展，不能在现有短事务内直接进行外部抓取。

插件 Python 代码运行在受信任的宿主进程内，不能视作被隔离的第三方代码。未知代码包的审核、独立进程隔离、依赖冲突处理和安装/卸载生命周期尚未实现。

## 任务版本与恢复

`tasks.execution_plan` 保存 SDK、策略/连接器 ID、名称、版本、指纹、能力、数据模式与规范化参数。指纹在 Registry 构建时冻结，来自 Manifest 和声明模块源码；不随运行中的磁盘编辑重新计算为“已加载版本”。API 与 worker 必须使用同一部署。

模型/工具工作前及提交检查点/成果前校验计划、部门/类型/能力、启停与版本。原岗位工具白名单仍生效。版本或源码不匹配返回 `PLUGIN_VERSION_UNAVAILABLE`，不自动升级、换供应商或回退演示。任务重试保留原计划，成果 validation 和导出 JSON 附同一计划。

当前每个插件 ID 只注册一个版本。旧任务恢复需要保留匹配部署或显式开发迁移方案，多版本共存与一键回退尚未实现。共享模块变更可能使多个方法指纹一起变化，这是保守策略。

旧任务的空计划在读取时显示 null；待执行/重试时首次采用当前兼容映射并标记 `legacy_adopted`，不冒称知道旧任务最初的插件版本。已完成的旧成果不回写新来源。

## 企业管理和 API

- `GET /api/v1/plugins`：按当前成员授权部门返回注册插件、启停、参数 schema、版本和是否可管理。
- `PATCH /api/v1/plugins/{id}`：仅 owner，提交 enabled 与 expected_revision；企业行锁串行化初次写入，冲突返回 409；记录事件/审计。
- `POST /api/v1/tasks`：兼容原 template_key/input，新增可选 strategy_id、connector_id、strategy_config；省略时使用原默认方法。重复幂等键仍返回原任务，不因后来停用插件重建任务。

企业启停存于 plugin_states；无覆盖记录的内置插件默认启用。停用会阻止新任务及下一执行检查点，已经完成的成果保留。停用不强制杀死当前短函数；提交前会再次检查。v1 不支持配置第三方凭据、店铺范围或用户上传代码。

页面入口 `/plugins`；`/connections` 转到连接器视图；新任务选择方法/数据，参数随方法变化，任务详情显示使用的方法与版本。

## 迁移与验证入口

新增 `0002_plugins.py`，保留冻结的 0001。已有环境执行 `python -m alembic upgrade head`；本地 `scripts/dev.py up` 也会在启动子进程前执行迁移。迁移前按 runbook 停写并备份。

自动验收位于 `apps/api/tests/test_plugins.py`，包括启停、租户/角色边界、参数与能力校验、版本不匹配、旧任务采用、源连接替换、目标不可达和真实 JSON 导出。具体本轮运行结果与备份位置记录在 HANDOFF.md。
