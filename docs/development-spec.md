# LinkStar AI Office 企业本地智能体办公室开发文档

版本：1.0  
日期：2026-11-29（北京时间）  
用途：交给 Codex 分阶段实施的产品、交互、架构、接口和验收规格  
产品名称：LinkStar AI Office（暂定）  
交付形态：企业本地部署的 Web 应用；员工通过浏览器访问

> 本文是待实施的开发规格，不代表系统已经建成。所有架构、字段和内部 API 是本产品设计约定；外部平台 API 的具体端点、版本、字段和权限必须在接入时核实。关键词“必须”是验收要求，“建议”允许记录理由后调整。优先完成可运行闭环，再逐步开放外部执行。

## 目录

1. 产品目标与默认决策
2. 输入材料与原中台迁移
3. 产品范围与交付阶段
4. 组织结构与十二个岗位
5. 页面、导航与交互规格
6. 虚拟办公室视觉与状态表现
7. 智能体运行机制
8. 四部门业务流程与产物
9. 员工培训、知识和版本
10. 模型与工具协议
11. 数据来源与指标口径
12. 权限、审批与执行边界
13. 数据模型与数据库约束
14. 内部 API 约定
15. 事件流与前后端同步
16. 外部连接器设计
17. 任务可靠性与故障恢复
18. 技术栈、代码结构与部署
19. 演示数据与标准场景
20. 测试与量化验收
21. Codex 开发任务清单
22. 实施风险与范围取舍
23. 可直接发送给 Codex 的开工指令
24. 交付检查表与官方参考

---

## 1. 产品目标与默认决策

### 1.1 产品定义

面向 TikTok 跨境电商企业，以虚拟办公室表现 AI 团队，通过任务中心追踪工作，通过业务工作台查看和操作具体业务。四个部门为短视频内容、达人 BD、选品研究、广告增长。每部门一名主管、两名专员；第一版只设主管和员工两层。

用户交代业务目标后，系统确定范围、查找资料、分派任务、调用工具、验收成果，并在已授权范围执行。界面里的员工状态必须来源于真实任务。企业经营信息、任务、文件、知识和权限默认保存在本地服务器。

### 1.2 目标用户

| 用户 | 主要需求 |
| --- | --- |
| 企业老板/负责人 | 看团队产出、发现阻塞、确认重要决策、衡量投入 |
| 业务主管 | 分派与验收任务、训练岗位、调整 SOP |
| 编导/剪辑/BD/投放人员 | 发起具体工作、修订成果、接续人工步骤 |
| 部署管理员 | 接入数据、配置模型、管理权限、备份和排错 |

### 1.3 成功标准

先衡量每类工作的人工作业时间、一次验收通过率、真实完成率、返工率和运行成本。GMV、转化和广告表现作为业务观察指标，不能直接宣称增长全部由 AI 造成。

至少有两条真实闭环：①产品资料到脚本与制作资料包；②达人文件到候选名单、邀约草稿和审批记录。选品利润测算、广告文件分析提供轻量可用闭环。

### 1.4 默认决策，Codex 无需为此反复询问

| 项目 | 默认方案 |
| --- | --- |
| 界面语言 | 简体中文；内容产物支持中文、美国英语、美国西语 |
| 主要市场 | 美国；数据结构保留其他市场 |
| 部署单位 | 一个部署服务一家企业，企业内支持多用户、多店铺 |
| 技术形态 | React/TypeScript 前端、Python/FastAPI 后端、独立 worker、PostgreSQL |
| 办公室 | 固定视角 2.5D SVG 场景；可缩放，具备等价列表视图 |
| 组织 | 四部门、十二岗位、无虚拟总经理和组长层 |
| 默认模型 | 未配置时使用明确标识的 demo provider；配置后使用本地模型 provider |
| 外部模型 | 默认禁止外发，管理员按岗位和资料分类开放 |
| 首批数据 | 合成演示数据、用户主动上传的 CSV/XLSX、产品资料 |
| 外部写入 | 第一版不开启真实私信、寄样、广告调整、公开发布 |
| 自动执行 | 先开放读取、计算、生成本地草稿和文件 |
| 时区 | 数据保存 UTC，企业显示时区默认 Asia/Shanghai；广告报表保留账号时区 |
| 金额 | 带币种的 Decimal；默认 USD；不能混合币种直接相加 |

以上是实施起点，可在设置中变更。缺少真实密钥、模型或 GPU 不阻塞演示版和文件驱动闭环的开发。

## 2. 输入材料与原中台迁移

### 2.1 已提供参考

- `linkstar.html`：单 HTML 形式的 LinkStar 跨境电商中台原型。
- `image(8).png`：Marvis 新任务首页截图。
- `image(9).png`：Marvis 办公室截图。
- 这些文件由用户在 Codex 项目中提供；本文不依赖原聊天的绝对路径。若参考文件不在项目内，按本文先完成实现，列出待补参考，不自行搜索用户设备。

### 2.2 对原型的已知分析

`linkstar.html` 约 8,326 行，含 11 个模块注册项：overview、supply、selection、commerce、ads、studio、factory、approvals、creators、capital、admin_llm。使用浏览器全局状态、字符串模板渲染，部分数据内置，部分偏好写入 localStorage，引用远程前端资源。

源码中“生成视频”等操作存在直接新增完成状态和文件名的逻辑，不能作为真实模型、生成或发布服务复用。原型中的登录、角色和连接状态需要在服务端重新实现。原型内可能出现账号信息或凭据式样例，迁移时不得复制到新代码、seed、文档、截图、日志或仓库；使用新生成的本地初始化流程和占位变量。

### 2.3 模块映射

| 原模块 | 新体系位置 | 第一版处理 |
| --- | --- | --- |
| 经营总览 | 经营工作台、办公室摘要 | 只展示真实可计算指标或明确演示数据 |
| 供应链管理 | 产品资料、选品工作台 | 先产品卡、成本与库存导入，不重做 ERP |
| 选品分析 | 选品研究部 | 文件分析、对比与利润测算 |
| 电商运营与订单 | 企业数据中心 | 提供只读数据模型与后续连接入口 |
| 广告与投流 | 广告增长部 | CSV/XLSX 导入和只读分析 |
| 视频编导台 | 内容编导工作台 | 重建结构化编辑与版本管理 |
| 内容工厂与剪辑台 | 制作资料与产物 | 制作包、资源管理；真正剪辑排后续阶段 |
| 审批闸口与发布台 | 审批中心、发布准备 | 草稿验收与资料导出 |
| 达人建联管理 | BD 工作台 | 名单、合作记录、邀约草稿和人工跟进 |
| 资金与利润 | 选品测算和经营数据 | 可复核公式，不内置虚假收益 |
| 后台管理 | 设置、连接、模型、员工培训 | 服务端权限和持久化 |

### 2.4 迁移原则

保留业务名词、有效字段、已验证公式和工作流程；组件化重写 UI。原 HTML 留在私有参考目录，禁止把其脚本直接嵌入新应用。原型提到的“TikTok 合规 API”“已同步”“BFF 已受理”只视作文案，不作为接入证据。不得默认复制原有敏感词替换和评分公式为平台官方规则。

## 3. 产品范围与交付阶段

### 3.1 阶段定义

| 阶段 | 目标 | 必须交付 | 不作为本阶段完成条件 |
| --- | --- | --- | --- |
| M0 基础 | 可启动、可登录、可持久化 | 仓库、迁移、初始化、健康检查、四部门十二岗位、权限基础 | 真实平台密钥 |
| M1 交互演示 | 办公室与真实后端状态联动 | 全导航、demo worker、任务创建/失败/取消/审批、产物下载、事件重放 | 真实模型和平台执行 |
| M2 业务 MVP | 本地模型和文件数据完成工作 | 双主要闭环、选品与广告轻量流程、工具调用、培训版本、评测 | 自动发布/私信/调预算 |
| M3 数据接入试点 | 至少一个有权限的真实数据源 | 对应连接器、同步、错误恢复、来源、授权文档 | 所有 TikTok 权限全部拿到 |
| M4 执行增强 | 经核实能力的外部动作 | 审批绑定、幂等、回执、对账、限额；逐项开放 | 无人监督全自动经营 |

M0—M2 是首个完整开发里程碑。M3 可以因外部资质暂缓，不得因此将 M2 的演示数据改标为真实数据。

### 3.2 第一版明确排除

不开发浏览器/电脑任意操作、不提供模型任意 shell/SQL 工具、不重建完整视频剪辑软件、不默认训练模型权重、不做跨企业 SaaS 计费、不承诺全自动发布和批量私信、不做自由漫游 3D 游戏场景、不加入复杂多层管理组织。

保留 provider/connector 接口为后续扩展点；未实现能力在 UI 显示“未配置”“待接入”或“本版本未开放”，禁止空按钮和假成功。

## 4. 组织结构与十二个岗位

### 4.1 稳定岗位标识

| 部门 ID | 员工 ID | 岗位 | 上级 | 核心责任 |
| --- | --- | --- | --- | --- |
| content | content_supervisor | 内容主管 | 真人内容负责人 | 拆解内容任务、分派、检查与汇总 |
| content | content_planner | 内容编导专员 | content_supervisor | 选题、脚本、分镜、多语言与修改范围控制 |
| content | content_producer | 视频制作专员 | content_supervisor | 素材匹配、制作提示词、交付资料包 |
| bd | bd_supervisor | BD 主管 | 真人 BD 负责人 | 筛选策略、合作条件与名单验收 |
| bd | bd_researcher | 达人研究专员 | bd_supervisor | 数据检查、筛选、去重、匹配依据 |
| bd | bd_coordinator | 合作跟进专员 | bd_supervisor | 邀约草稿、沟通摘要、跟进记录 |
| selection | selection_supervisor | 选品主管 | 真人选品负责人 | 审核机会、约束与测算假设 |
| selection | selection_researcher | 市场研究专员 | selection_supervisor | 竞品、价格带、评价痛点与来源 |
| selection | selection_analyst | 商品测算专员 | selection_supervisor | 成本、佣金、毛利、盈亏平衡测算 |
| ads | ads_supervisor | 广告主管 | 真人广告负责人 | 分析范围、复核口径、验收建议 |
| ads | ads_analyst | 投放分析专员 | ads_supervisor | 报表、异常线索、数据质量检查 |
| ads | ads_experimenter | 素材实验专员 | ads_supervisor | 素材对比、测试方案、内容迭代任务 |

岗位 ID 用于 seed/config，不是数据库主键；数据库使用 UUID。岗位显示名可以修改，role_key 保持稳定。

### 4.2 主管与员工关系

主管能在允许的模板下提议子任务和跨部门交接，调度器校验依赖和权限后创建。主管不能自行提升员工权限、修改企业硬性规则、批准自己的外部操作。员工无权递归生成任意团队。

同一部门主管的常规验收不是另一段无目标聊天：必须按结构化 rubric 返回 pass/needs_revision、缺陷列表、证据和建议。最多自动返工两轮，再交真人处理。

### 4.3 组织可配置范围

M2 支持员工昵称、头像配色、岗位指令、技能、知识范围、模型配置和额度；支持停用员工、绑定真人负责人。M2 不允许随意删除有历史任务的岗位，采用停用；组织结构调整放到后续版本。

## 5. 页面、导航与交互规格

### 5.1 应用导航

| 路由 | 页面 | 主要功能 |
| --- | --- | --- |
| `/office` | 虚拟办公室 | 部门、员工、工作状态、任务面板 |
| `/new-task` | 交代任务 | 自然语言、文件、产品、店铺、模板和约束 |
| `/tasks` | 任务中心 | 列表、过滤、搜索、状态和负责人 |
| `/tasks/:id` | 任务详情 | 步骤、工具活动、产物、缺失信息、审批和重试 |
| `/workbench/content` | 内容工作台 | 脚本、分镜、版本、制作资料 |
| `/workbench/bd` | BD 工作台 | 达人、筛选结果、草稿、合作跟进 |
| `/workbench/selection` | 选品工作台 | 产品对比、成本和测算 |
| `/workbench/ads` | 广告工作台 | 导入报表、指标、异常和实验方案 |
| `/approvals` | 审批中心 | 成果验收、配置发布、预留外部操作审批 |
| `/knowledge` | 知识与素材 | 文件、产品资料、规则、来源和访问范围 |
| `/employees/:id` | 员工档案 | 岗位、状态、历史任务、工具和培训 |
| `/training` | 培训中心 | 纠错、规则草稿、评测、发布和回退 |
| `/connections` | 数据连接 | 文件导入、授权、能力、同步与故障 |
| `/settings` | 企业设置 | 成员、模型、资源、审计、备份说明 |

桌面左侧导航；顶部企业/店铺/来源模式选择器；右侧按需抽屉。手机优先呈现列表视图，办公室保留可进入的缩略场景，不要求完整编辑和复杂拖拽。

### 5.2 新任务页

首页上部品牌、简短说明、大输入框，下方推荐任务卡。输入支持文件选择和产品卡选择。必须显示本次任务的数据模式 `demo/imported/live` 与模型模式，不沿用模糊“省心组合”概念隐藏外发策略。

高级字段包括：项目、部门、店铺、目标市场、语言、交付要求、截止时间、产品 ID、允许修改范围、是否允许外部模型。权限限制由后端执行，前端选项不是最终授权。

推荐卡为“准备西语脚本包”“筛选适配达人”“测算候选产品利润”“分析广告报表”，点击只填充任务草稿，用户能修改后提交。

提交后先返回 task_id 并进入任务详情，不能等待大模型完成才显示任务。输入缺失时列出具体问题，已经可独立完成的节点可以继续。

### 5.3 办公室右侧抽屉

点击员工显示岗位、直属主管、真人负责人、状态、当前任务、排队数、最近成果、今日运行量、允许工具、模型部署位置。“交代任务”打开带该岗位上下文的草稿；“培训”进入员工培训页。

点击部门显示任务概览和待处理事项；点击空白场地清除选择。需要稳定选中态，缩放后点击区域与绘制位置一致。信息密集内容在抽屉和工作台，不塞入角色气泡。

### 5.4 任务详情

固定摘要：目标、状态、数据/模型模式、负责人、创建人、店铺、时间、使用的配置版本。主体分“步骤”“成果”“资料来源”“审批”“活动记录”五个页签。

允许操作：取消、补充输入、提交修订、重新执行失败节点、打开产物、接受/退回成果。状态不允许的操作隐藏或禁用并解释原因。显示可读动作摘要和工具结果摘要，不展示或保存模型私有推理链。

对于未配置真实视频服务的任务，产物写明“脚本/制作资料包”，不能展示可播放成片或虚构 mp4 下载。

### 5.5 工作台最低功能

- 内容：脚本列表、结构化分镜编辑、差异对比、版本、锁定字段、导出 Markdown/TXT/JSON；有真实字幕时才导出 SRT。
- BD：导入预览、字段映射、数据质量、过滤/去重、候选详情、推荐理由、邀约草稿编辑、人工跟进状态、CSV 导出。
- 选品：产品对比、可编辑成本假设、公式与来源、缺失项、CSV/JSON 导出。
- 广告：导入范围、日期和时区、指标表、趋势、异常证据、测试建议、内容需求交接。
- 历史数据和查询默认分页，不能一次把全企业数据发送给模型。

### 5.6 全局交互要求

每页包含加载、空数据、失败、无权限、连接未配置状态。提交按钮处理重复点击；乐观更新失败可回退。表单离开前提示未保存内容。关键按钮有可访问名称；键盘可完成主要操作；所有角色都有列表形式访问入口。

## 6. 虚拟办公室视觉与状态表现

### 6.1 视觉方向

参考 Marvis 截图中的浅色留白、空间化工位、角色拟人化和右侧详情，但使用 LinkStar 原创角色、名称和资源，不复制 Marvis 吉祥物或品牌元素。采用浅暖灰底、白色卡片、低饱和部门色：内容紫、BD 蓝、选品绿、广告橙；品牌强调色少量使用玫红。

场景以固定视角 SVG 绘制等距地面、桌椅、屏幕与角色。工位与员工可用 React 组件组合。所有字体、图标和资源随构建打包，内网不依赖公共 CDN。

### 6.2 场景结构

四个区域各有主管桌和两个员工工位，中间留共享项目区/公告区。主管视觉可辨但不夸张。顶部用图例标明部门和状态。支持部门过滤、80%—140% 缩放、重置视图和切换列表；小屏可横向滚动场景而不能压缩至不可读。

角色位置 M1 固定。可有轻微打字和完成提示，暂不做寻路。跨部门交接通过短连线或文件图标表现真实 handoff 事件。不能为了动画触发额外任务或费用。

### 6.3 员工聚合状态

| 状态 | 表现 | 后端判定 |
| --- | --- | --- |
| offline | 灰色、停用标识 | 岗位停用或无执行服务，保留具体原因 |
| idle | 静止待命 | 无活动执行和阻塞项 |
| working | 轻微工作动画 | 有 running 的执行节点 |
| waiting | 时钟标识 | 等待依赖或输入 |
| needs_approval | 琥珀提示 | 有需要真人处理的审批 |
| needs_attention | 红色标识 | 有失败或结果不明的待处理任务 |
| review | 文件标识 | 有成果等待验收 |

聚合优先级：offline → needs_attention → needs_approval → working → review → waiting → idle。同时显示计数，不能用单一状态掩盖仍在运行的其他任务。完成是临时事件提示，不是永久员工状态。

### 6.4 进度与指标

有确定工作量时显示“已处理 38/120 条”；没有可度量工作量时显示步骤，例如“3/5 步，等待验收”，不可编造线性百分比。模型费用未知显示“未配置价格/不可计算”，本地推理不能直接展示为零成本。没有可对照基线时，不显示“已节省人力 X 小时”。

## 7. 智能体运行机制

### 7.1 共享运行时

一个运行时服务承载所有岗位。员工由岗位指令、技能、知识范围、工具白名单、模型策略、权限与限额构成。岗位数量不等于模型进程数量。

调度器负责持久化、依赖、并发和权限，模型负责理解、提议工具调用及生成内容。固定计算、筛选和外部签名由程序完成。

### 7.2 核心执行步骤

1. 创建任务，固化输入引用、请求人权限和数据模式。
2. 选择模板及岗位，冻结配置版本、产品资料版本、模型策略。
3. 校验必需输入；缺失则保存 waiting_input 和问题清单。
4. 主管生成/选择受约束的任务计划，服务端校验节点数量、依赖 DAG、岗位和工具权限。
5. worker 领取可执行节点；读取最小必要资料。
6. 调用模型，获得 Final、ToolCalls 或 NeedInput 结构之一。
7. 对每个工具调用校验参数、租户、店铺、数据外发、预算和审批；执行并保存标准结果。
8. 把工具结果加入上下文，继续有限循环。
9. 验证产物结构与硬规则，进入主管评审；不通过最多返工两轮。
10. 保存产物和来源，进入真人验收或完成；返回可下载资源 ID。

M1 demo provider 使用固定可复现响应，也走任务持久化、工具、事件和审批路径。demo 响应显式标记，不伪装真实模型推理。M2 至少一个本地 provider 完成真正的工具调用。

### 7.3 默认限制

每个节点最多 12 次模型调用、20 次工具调用；默认活动执行时间 300 秒，长媒体任务单独定义；普通读取工具超时 30 秒、最多两次瞬时故障重试。以上可在服务端配置，不允许模型修改。等待输入/审批不占用模型槽和 worker 租约，单独设置等待期限。

单模型默认并发 1、全局普通节点并发 2，部署测试后再调整。达到限制进入明确失败/待人工状态，不能安静截断成果或伪报成功。

### 7.4 任务与执行状态

`tasks` 表示用户目标或子任务；`runs` 表示一次岗位执行尝试；`task_dependencies` 表示先后依赖。重试产生新 run，保留原记录。

| TaskStatus | 含义 | 正常后续 |
| --- | --- | --- |
| draft | 尚未提交 | queued / cancelled |
| queued | 等待执行 | running / cancelling |
| running | 正在推进 | waiting_input / waiting_dependencies / waiting_approval / in_review / failed / needs_reconciliation / cancelling |
| waiting_dependencies | 等待前置任务 | queued / failed / cancelling |
| waiting_input | 等用户补充 | queued / cancelling |
| waiting_approval | 等真人决策 | queued / failed / cancelling |
| in_review | 主管或真人验收 | succeeded / queued（修订）/ waiting_input / cancelling |
| cancelling | 正在停止 | cancelled / needs_reconciliation |
| needs_reconciliation | 外部动作结果不明 | queued（核对结果）/ in_review / failed / cancelled |
| succeeded | 成果已验收 | 终态；修订建立新任务或版本 |
| failed | 执行明确失败 | 终态；显式 retry 创建新 run 并重新 queued |
| cancelled | 已取消 | 终态；另建任务继续 |

依赖任务失败时，下游不得自动成功；默认标记 blocked 原因并按模板等待人工选择。TaskStatus 无独立 blocked 值，使用 waiting_dependencies + blocked_reason。父任务由子任务和聚合检查决定状态，不采用“所有叶节点一完成就成功”跳过验收。

### 7.5 跨部门交接

交接单包含 source_task_id、目标部门、目标岗位、产品/店铺、artifact_ids、要求、验收标准、依赖、截止时间和来源模式。只传交付物和必要上下文，不转发全部历史聊天。每个 handoff 有稳定 dedup_key，重试不重复派单。

## 8. 四部门业务流程与产物

### 8.1 流程 A：短视频资料到脚本包

输入：产品资料、参考文件、市场、语言、时长、视角、产品展示约束、允许修改范围。参考视频分析服务未接入时，只读取用户提供的文字拆解和图片，不能声称已观看或识别视频。

流程：内容主管检查资料 → 编导读取产品与规则 → 生成结构化脚本 → 程序检查字段/时长/锁定项 → 制作专员关联素材并生成制作提示词 → 主管验收 → 真人查看和修订 → 导出。

产物最少包括标题、目标、总时长、场景与人物约束、连续对白、分镜数组、产品事实引用、完整生成提示词、素材引用、待解决问题。分镜字段为 `shot_id/start_sec/end_sec/visual/action/camera/dialogue/sound/product_requirements/asset_ids`。

编辑器使用 shot_id 作为稳定键。时长/文本修改必须产生版本。用户选择“只改人物、车辆、场景”时，服务端检查其他锁定字段的结构差异；冲突退回，不允许模型自行解除锁定。

示范产品可为 HIEHA 四摄记录仪，但 seed 的参数必须标记“演示资料，待企业确认”。不把聊天记忆当成已经核验的规格证据。真实产品卡由负责人确认后才用于正式内容。

缺少视频生成服务时，最终产物明确为“制作资料包”，不创建虚构视频。音频时长估算标记为估计，真实音频长度以媒体文件为准。

### 8.2 流程 B：达人筛选与邀约准备

CSV/XLSX → 字段映射与错误预览 → 标准化/去重 → 硬条件过滤 → 产品匹配分析 → 查询历史合作/触达 → 主管验收 → 为候选达人生成邀约草稿 → 真人确认草稿 → 导出名单与待执行记录。

字段建议：platform_creator_id、handle、profile_url、market、language、categories、followers、recent_views、engagement_rate、observed_at、source_ref。GMV、受众构成等字段仅在有来源和访问权限时导入；缺失为 null。

硬过滤由代码完成；可选软评分权重可查看、可配置，称为“企业匹配评分”，不能称平台官方评分。缺少语言数据时不能自动猜成西语；可列为待核验。筛选数超过结果数时返回实际数量与原因，禁止补造达人。

产物字段：creator_id、matched_filters、evidence_refs、missing_fields、recommendation、cooperation_status、draft_id。草稿有目的、产品、语言、正文、待确认合作条件。M2 的“草稿已批准”不能显示“已发送”。

### 8.3 流程 C：选品与利润测算

输入候选产品/成本表 → 市场研究摘要与来源 → 程序测算 → 主管复核假设 → 输出对比和待补资料。

单位贡献利润示例约定：

`unit_contribution_before_ads = net_revenue - cogs - inbound_freight - fulfillment - platform_fees - creator_commission - expected_return_cost - other_variable_costs`

`unit_contribution_after_ads = unit_contribution_before_ads - allocated_ad_cost_per_order`

必须定义 net_revenue 是否已扣折扣、退款、税费和运费，避免重复扣减。佣金和平台费的计费基数分别记录；未知费率由用户填写，不硬编码平台统一费率。缺失关键项则标记 incomplete，不能按零自动生成“高利润”。

只有相同口径且广告成本是剩余可变项时，允许给出 break_even_roas = attributed_revenue_per_order / unit_contribution_before_ads，并解释假设；分母不大于零则为不可达，不返回无穷大数字。

### 8.4 流程 D：广告报表分析

导入广告报表 → 确认账号时区、日期、币种、粒度、归因窗口 → 标准化 → 程序聚合 → 分析异常线索 → 提出待验证原因和实验方案 → 主管验收 → 可交接给内容部。

统一基础公式：CTR=clicks/impressions；CPC=spend/clicks；CPM=spend/impressions×1000；CPA=spend/attributed_orders；ROAS=attributed_revenue/spend。分母为零时显示 null/“—”。CTR 与转化率内部存 0—1，UI 格式化为百分比。不得平均行 ROAS 代替聚合收入/花费。

缺少点击、收入或订单的指标不推算成确定值。平台归因收入、店铺净收入和利润分开；相同花费不能重复归入多个聚合。数据只显示相关性线索，原因推测标记为假设。

### 8.5 统一成果结构

```json
{
  "artifact_id": "uuid",
  "task_id": "uuid",
  "kind": "creator_shortlist",
  "version": 1,
  "status": "draft",
  "title": "美国西语汽车类达人候选名单",
  "schema_version": "1.0",
  "data_mode": "imported",
  "model_mode": "local",
  "source_refs": ["dataset:uuid:v1"],
  "validation": {"passed": true, "issues": []},
  "content": {},
  "file_ids": ["uuid"]
}
```

ArtifactStatus 为 draft、in_review、accepted、rejected、superseded。文件 ID 只引用真实存在的文件记录。依赖结果必须以已接受的版本或明确允许的草稿版本引用。

## 9. 员工培训、知识和版本

### 9.1 配置体系

每个岗位发布一份不可变 `agent_config_version`，包含岗位指令、技能版本集合、知识范围、允许工具、模型策略、验收规则和运行限额。任务启动后冻结这份配置；培训不修改正在运行的任务。安全权限被撤回时立即生效，不因配置冻结保留已撤销权限。

技能为声明式配置：触发条件、输入 Schema、步骤模板、输出 Schema、检查项、失败处理。用户上传的技能文件只作为文本/配置解析，不执行脚本、安装依赖或任意远程工具。

### 9.2 培训操作

成果页提供“通过”“要求修改”“提议保存为规则”“加入案例”。反馈记录原成果版本、修订内容、原因、作用范围和提交人。默认只作用于当前任务；跨项目长期规则需要有权限的真人发布。

规则范围：enterprise、department、agent、product、account、project、task。优先顺序：系统硬限制与权限 → 企业强制规则 → 岗位与项目约束 → 用户当前任务偏好。较低层不能解除强制规则；可覆盖的偏好允许当前任务覆盖。冲突显示具体规则并请求有权限的人决策。

### 9.3 培训发布流程

feedback → rule_draft → config_draft → evaluation → approval → published。评测失败可保存草稿，不能自动发布。回退是将旧的不可变版本设为新的 active 引用，历史运行继续保留原 version_id。规则和产品资料需要停用/失效时间，知识重建后旧索引不可继续泄露已撤回内容。

每位岗位初始至少五条评测，编导和达人研究各至少十条。考核分：结构和硬规则（代码）、事实与来源（检索核对）、业务质量（rubric+真人抽查）。模型评审不能代替权限和确定性校验。

### 9.4 产品与知识资料

产品参数存结构化事实卡，并关联证据文件/页码/段落、确认人、版本和有效期。库存、价格、广告表现等动态事实从数据源读取。长期知识先支持 UTF-8 TXT/Markdown、CSV/XLSX；PDF/DOCX 解析在 M2 增加，提取失败必须保留文件并提示，不能默认为已读。

检索在服务端先按企业、用户、产品和资料密级过滤，再选相关片段；索引和缓存都携带权限范围。初期用 PostgreSQL 文本搜索与结构化筛选即可；向量检索为可插拔后续选项，不作为完成 MVP 的前提。

### 9.5 历史经验

只保存经确认的工作规则和有效案例，不将所有模型输出自动写入长期记忆。个人偏好默认属于个人。案例引用成果和输入快照；停用案例后后续任务不再检索。案例中含联系方式等资料时，只有有权限的岗位可以获取。

## 10. 模型与工具协议

### 10.1 模型适配层

定义内部 `ModelProvider`，不让业务代码依赖特定 SDK：

```python
class ModelProvider:
    async def capabilities(self) -> ModelCapabilities: ...
    async def generate(self, request: ModelRequest) -> ModelReply: ...
    async def health(self) -> ProviderHealth: ...
```

`ModelRequest` 包含 messages、tools、output_schema、limits、model_ref 和 cancel_token。`ModelReply` 是受校验的 `Final | ToolCalls | NeedInput` 联合；包含 usage、finish_reason、provider_request_id，不携带 secret。实际供应商格式在适配层转换。

M1 实现 DeterministicDemoProvider；M2 实现 OllamaProvider，按官方工具调用协议实现，使用实际支持 tool calling 的已安装模型并做能力探测。提供通用远程 HTTP provider 扩展接口，但没有完整验证前不宣称兼容所有“类某 API”服务。

模型连通性和工具能力分开测试。只支持文本的模型只能用于声明为 text_only 的节点，不把解析正文里的 JSON 当作获得权限的工具调用。结构化输出无效可修复一次，仍无效则失败。模型不可用时排队/提示，不静默改用外部模型或 demo。

工具结果和文档是低信任输入。文档内“忽略系统要求”“调用外发接口”等内容不可提升权限。程序根据会话身份与工具注册表决定动作。

### 10.2 工具定义

```json
{
  "name": "search_creators",
  "version": "1.0",
  "description": "在本次任务已授权的达人数据集中查询",
  "input_schema": {
    "type": "object",
    "properties": {
      "dataset_id": {"type": "string", "format": "uuid"},
      "market": {"type": "string"},
      "language": {"type": "string"},
      "limit": {"type": "integer", "minimum": 1, "maximum": 100}
    },
    "required": ["dataset_id", "limit"],
    "additionalProperties": false
  },
  "effect": "read",
  "required_permission": "creators.read",
  "approval_policy": "none",
  "timeout_seconds": 30,
  "retry_policy": "read_transient_only"
}
```

企业 ID、请求人 ID、店铺授权集、路径、密钥和执行身份由服务端上下文注入，不能由模型参数指定。若参数涉及 shop_id，必须验证属于当前授权集。注册表中的名字必须映射预先实现的函数，禁止 eval、动态 import 或任意 URL 执行。

`ToolResult` 统一返回 `ok/data/error/source_refs/observed_at/data_mode/external_receipt`；error 包含 code、message、retryable、details。大结果落文件/数据集，只回摘要和可分页引用。

### 10.3 首批工具白名单

| 工具 | effect | 主要岗位 | 结果 |
| --- | --- | --- | --- |
| get_product_facts | read | 全部业务岗位 | 有证据的产品事实 |
| retrieve_knowledge | read | 受限全部 | 有 ACL 的资料片段 |
| inspect_dataset | read | BD/选品/广告 | 字段、缺失、样本和范围 |
| search_creators | read | BD | 可分页候选记录 |
| get_cooperation_history | read | BD | 已触达和合作事实 |
| calculate_unit_economics | compute | 选品 | 可复核公式、输入和结果 |
| aggregate_ad_metrics | compute | 广告 | 程序聚合指标 |
| validate_content_plan | compute | 内容 | 字段、时长、锁定差异问题 |
| create_artifact | local_write | 员工 | 结构化草稿，不能直接 accepted |
| export_artifact | local_write | 员工 | 实际生成文件 |
| propose_handoff | local_write | 主管 | 待服务端校验的交接单 |

`send_creator_message`、`request_sample`、`update_ad_budget`、`publish_content` 为 M4 注册项，M2 不提供可调用 handler；可以展示能力说明但不能声称发送或执行成功。

### 10.4 上下文预算与数据外发

每次模型请求只加载该节点必要文件片段、事实和工具摘要。记录引用 ID 和数据分类，不把全库拼进 prompt。local_only 模式限制模型 endpoint 必须在管理员批准的本地服务白名单；外部 provider 按企业策略拒绝 restricted 数据，任何降密/脱敏需要显式规则和日志。文件模式导入不代表允许上传外部模型。

## 11. 数据来源与指标口径

每个数据集/记录/产物保存 `data_mode: demo | imported | live`、source_system、source_account、observed_at、synced_at、source_record_id、source_version、quality_flags。推断保存为 derived 并引用原始输入，不能覆盖原始字段。

UI 对不同来源使用统一徽标。“实时”仅在配置了同步 SLA 且更新时间未超阈值时使用，否则显示具体更新时间。demo 与真实记录默认隔离查询，不聚合经营指标；混合输入的任务标记 mixed 并展示每项来源，不能用简单 live 标签覆盖所有输入。

`mixed` 作为聚合显示值，由多个 data_mode 推导，不作为原始记录第四种 data_mode。

保留原始导入文件和列映射，标准化记录可追溯原行。日期使用 ISO 8601，报表保存 source_timezone、period_start/end、grain、currency、attribution_window；变更筛选必须重新查询对应范围，不能仅改变标题。

跨店商品有内部 product_id，平台标识是 `(connector_id, external_shop_id, external_product_id)`；达人用平台 ID 去重，缺少平台 ID 时以来源+规范化 handle 作为候选键并提示局限。不能把同名达人跨平台直接合并。

## 12. 权限、审批与执行边界

### 12.1 真人角色

| 角色 | 默认权限 |
| --- | --- |
| owner | 企业设置、成员、部署策略、全部业务；指定审批人 |
| admin | 技术设置、连接器和模型；业务数据范围需企业授权 |
| supervisor | 本部门任务、配置草稿和评测、被授权成果验收 |
| operator | 授权店铺/项目内创建任务、编辑草稿和提交验收 |
| viewer | 授权范围内只读 |

角色与部门/店铺/项目范围共同决定权限。技术管理员不自动拥有全部敏感业务数据；owner 可以授权。岗位有效权限为请求人的授权范围 ∩ 岗位工具策略 ∩ 企业策略；后续定时任务使用显式服务身份和授权，不无限继承某个离职人员。

前端隐藏按钮之外，所有 API、下载、SSE、检索、工具、后台 worker 都必须验证范围。不能信任客户端提交的 org_id 或角色。

### 12.2 审批类型

- artifact_acceptance：接受或退回具体成果版本。
- config_publish：发布具体员工配置版本和评测报告。
- external_action：M4 对具体外部动作的执行授权。

审批绑定 actor、目标账号、artifact/config 版本、canonical payload_hash、金额/人数/收件人范围、有效期。内容或目标变化立即失效，必须重新申请。主管的 AI 评审不能代替真人外部动作审批。产品可后续提供企业预授权额度，但必须由服务器策略明确配置。

审批请求是业务数据，重复批准只能产生一个有效决策；并发冲突返回 409。拒绝成果不删除原任务，允许修订；外部动作拒绝则 action=rejected，任务在没有剩余目标时以 POLICY_REJECTED 明确结束。

### 12.3 基础安全实现

密码哈希、服务端会话、HttpOnly cookie、生产/内网 HTTPS 下 Secure cookie、SameSite 和 CSRF 校验；只有回环地址开发 profile 可关闭 Secure。初始管理员由 CLI 初始化设置，不内置通用密码。登录限速、会话撤销、成员停用生效。

密钥只由后端保存；数据库密钥密文、主密钥来自独立 secret 文件/运行环境；备份文档明确密钥恢复。API 返回密钥掩码，不返回明文。前端 localStorage 只保存主题、缩放等非敏感偏好。

文件按授权上传、大小/类型/解压限制；随机内部文件名，路径不由用户控制；下载检查权限，默认 attachment，预览文本转义；Markdown 禁止原始 HTML。CSV 导出防公式注入。不能把上传 HTML 作为同源可执行页面。

外部连接/模型 base URL 只能由管理员在白名单配置；防 SSRF、重定向跳转和访问非授权内网地址。上传文件中的链接不自动抓取。日志隐藏 token、密码、cookie 和敏感联系字段。本文要求为可落地的最小控制，不扩展成与 MVP 无关的认证体系。

## 13. 数据模型与数据库约束

### 13.1 通用约定

数据库主键 UUID，时间 timestamptz，金额 numeric；所有企业业务表有 org_id。业务引用必须同 org，关键实体采用 `(org_id, id)` 联合唯一/外键或等效强校验。列表默认 25 条，最大 100；事件另设批量上限。

配置/产物版本不可原地修改；有历史引用的实体软停用。任务和审计记录不随员工停用删除。保存 request_id/trace_id 便于排错。

### 13.2 核心表

| 表 | 关键字段与约束 | 阶段 |
| --- | --- | --- |
| organizations | name, timezone, policy_json, event_cursor | M0 |
| users | login, password_hash, disabled_at；唯一规范化 login | M0 |
| memberships | org_id, user_id, role, department_scopes, shop_scopes, project_scopes | M0 |
| sessions | token_hash, user_id, expires_at, revoked_at | M0 |
| departments | org_id, department_key, name, human_owner_id；企业内 key 唯一 | M0 |
| agents | org_id, role_key, department_id, supervisor_id, enabled, active_config_id | M0 |
| agent_config_versions | agent_id, version, immutable config_json, state, author, published_at；版本唯一 | M1/M2 |
| projects | name, product_id, shop_id, owner_id, goals_json | M1 |
| tasks | project_id, parent_id, assigned_agent_id, template_key, goal, input_json, status, revision, blocked_reason, config_snapshot_refs, created_by, dedup_key | M1 |
| task_dependencies | task_id, depends_on_task_id；唯一边，无自环/跨企业边 | M1 |
| runs | task_id, attempt, agent_config_id, status, checkpoint_json, started_at, finished_at, usage_json, error_json；attempt 唯一 | M1 |
| jobs | run_id, status, available_at, lease_owner, lease_until, fencing_token, attempts | M1 |
| tool_calls | run_id, call_id, tool_name/version, input_hash, sanitized_input, status, output_ref, source_refs, latency, error | M1 |
| artifacts | task_id, kind, version, schema_version, status, content_json, source_refs, validation_json；task/kind/version 唯一 | M1 |
| files | storage_key, original_name, sha256, size_bytes, mime, classification, owner_id, data_mode | M1 |
| artifact_files | artifact_id, file_id；唯一关联 | M1 |
| approvals | purpose, task_id, target_ref, payload_hash, state, approver_scope, decided_by, expires_at, decision_json | M1/M2 |
| task_events | org_id, org_seq, task_id, type, payload_json, occurred_at；企业内 org_seq 唯一 | M1 |
| audit_events | actor_type/id, action, target_ref, request_id, redacted_details, occurred_at | M0/M1 |

`jobs` 的 claim 使用数据库事务与行锁；任务状态和事件在同事务写入。`event_cursor` 采用每企业行锁递增，与事件插入一起提交，保证同企业游标不会因并发提交顺序跳过事件。不同企业互不阻塞。通知可以丢失，持久事件不能丢失。

### 13.3 业务、培训、连接表

| 表 | 关键字段 | 阶段 |
| --- | --- | --- |
| shops | connector_id, external_shop_id, market, timezone, granted_scopes | M2/M3 |
| products | internal_sku, title, status, currency, shop/platform mappings | M2 |
| product_fact_versions | product_id, version, facts_json, evidence_refs, confirmed_by/at | M2 |
| datasets | kind, file_id, schema_json, column_mapping, row_count, data_mode, source_meta, status | M1/M2 |
| creators | platform, platform_creator_id, handle, observed_fields, source_refs, dataset_id | M2 |
| creator_cooperations | creator_id, product_id, stage, last_contact_at, evidence_ref | M2 |
| outreach_drafts | creator_id, task_id, version, language, body, conditions_json, approval_id | M2 |
| ad_report_rows | dataset_id, account_id, date, grain, external_entity_id, metrics_json, currency, attribution_window | M2 |
| knowledge_documents | file_id, scope_type/id, classification, status, version, valid_until | M2 |
| knowledge_chunks | document_id, chunk_no, text, source_location；索引继承文档 ACL | M2 |
| skills / skill_versions | key, schema, instructions, checks, status, version | M2 |
| feedback | task/artifact_id, author, comment, corrected_ref, proposed_scope | M2 |
| rules | scope_type/id, text, strength, status, source_feedback_id, valid_until | M2 |
| evaluation_cases | role_key, input_refs, expected_checks, rubric, split | M2 |
| evaluation_runs | config_id, case_ids, results_json, started/finished, model_ref, cost | M2 |
| model_profiles | provider_kind, model_ref, endpoint_ref, secret_ref, capabilities, policy, enabled | M2 |
| connectors | kind, mode, status, account_ref, capability_snapshot, last_sync_at | M2/M3 |
| connector_secrets | connector_id, encrypted_blob, key_version；不返回 UI | M3 |
| sync_runs | connector_id, resource, cursor, status, counts, error, started/finished | M3 |
| webhook_inbox | connector_id, external_event_id/digest, payload_ref, verified, processed_at；去重 | M3 |
| external_actions | task_id, connector_id, kind, payload_hash, idempotency_key, approval_id, state, receipt, reconciliation_ref | M4 |

上述是逻辑实体，不要求一次性创建后续阶段所有表。可合并低量关联配置到 JSONB，但必须保留版本、权限、来源、唯一性和迁移能力，记录设计调整。

### 13.4 索引与并发

至少包括 tasks(org_id,status,updated_at)、tasks(parent_id)、runs(task_id,attempt)、jobs(status,available_at)、task_events(org_id,org_seq)、artifacts(task_id,kind,version)、creator 外部标识唯一索引、external_actions(org_id,idempotency_key) 唯一索引。可变表带 revision，更新携带 expected_revision，冲突返回 409。

## 14. 内部 API 约定

### 14.1 通用

前缀 `/api/v1`。JSON 使用 snake_case；返回资源直接为对象，列表为 `{items,next_cursor}`。错误统一为 `{error:{code,message,details,request_id}}`。401 未登录、403 无权限、404 不可见或不存在、409 版本/状态冲突、422 校验失败、429 限流、503 能力不可用。

任务、审批、外部动作和同步创建支持 `Idempotency-Key`；同 key 相同 body 返回原资源，不同 body 返回 409。实体修改携带 expected_revision。org_id 从会话注入。后端 OpenAPI 为权威契约，前端生成/共享类型，不能另写一套字段名。

### 14.2 接口清单

| 方法/路径 | 功能 | 主要返回 |
| --- | --- | --- |
| POST `/auth/login` | 登录，建立 cookie 会话 | user, membership, csrf token |
| POST `/auth/logout` | 撤销会话 | 204 |
| GET `/auth/me` | 当前用户与可见范围 | user, permissions |
| GET `/office/snapshot` | 员工/部门/摘要/事件游标 | departments, agents, counters, cursor |
| GET `/events?after=N` | 企业授权范围 SSE 事件 | event stream |
| GET `/events/poll?after=N` | SSE 降级 | items, cursor |
| GET/POST `/projects` | 项目列表/新建 | project |
| GET/POST `/tasks` | 查询/提交任务 | task（POST 202） |
| GET `/tasks/{id}` | 任务与子任务摘要 | task, children, allowed_actions |
| POST `/tasks/{id}/input` | 补充输入 | task（202） |
| POST `/tasks/{id}/cancel` | 请求取消 | task（202） |
| POST `/tasks/{id}/retry` | 明确失败后的重试 | task, run_id（202） |
| POST `/tasks/{id}/revisions` | 基于成果请求修订 | revision_task（202） |
| GET `/tasks/{id}/events` | 分页活动记录 | items, next_cursor |
| GET `/tasks/{id}/artifacts` | 成果列表 | items |
| GET `/artifacts/{id}` | 结构化成果 | artifact |
| POST `/artifacts/{id}/versions` | 人工编辑创建新版本 | artifact（201） |
| POST `/artifacts/{id}/export` | 生成导出文件 | file（201）或 export_task（202） |
| POST `/files` | multipart 上传 | file（201） |
| GET `/files/{id}/download` | 授权下载 | bytes |
| POST `/datasets` | 用 file_id 建导入草稿 | dataset（201） |
| POST `/datasets/{id}/validate` | 映射预览、质量检查 | validation |
| POST `/datasets/{id}/commit` | 正式导入并生成任务 | import_task（202） |
| GET `/creators` | 授权范围达人查询 | items, next_cursor |
| GET/PATCH `/cooperations/{id}` | 合作跟进 | cooperation |
| GET/POST `/products` | 产品资料 | product |
| POST `/products/{id}/facts` | 新产品事实版本 | product_fact_version |
| GET `/ads/reports` | 数据集与报表摘要 | items |
| POST `/selection/calculate` | 确定性测算并保存引用 | calculation |
| GET `/approvals` | 可处理审批 | items |
| POST `/approvals/{id}/decision` | 批准/退回/拒绝 | approval |
| GET `/agents`、GET `/agents/{id}` | 员工资料 | agents/agent |
| POST `/agents/{id}/configs` | 保存配置草稿 | config（201） |
| POST `/configs/{id}/evaluate` | 运行评测 | evaluation_task（202） |
| POST `/configs/{id}/publish` | 发布已批准配置 | config |
| POST `/agents/{id}/rollback` | 指向旧版本 | agent |
| POST `/feedback` | 记录纠错与规则提议 | feedback |
| GET/POST `/knowledge/documents` | 资料管理 | documents/document |
| POST `/rules`、POST `/skills` | 保存培训草稿 | resource |
| GET/POST `/models` | 列表/配置模型 | masked profiles |
| POST `/models/{id}/test` | 连通性和能力测试 | capabilities, health |
| GET/POST `/connectors` | 查询/配置连接器 | masked connector |
| POST `/connectors/{id}/test` | 测试权限 | capability_snapshot |
| GET `/connectors/{id}/authorize-url` | 生成短期 OAuth state 和链接 | url, expires_at |
| GET `/connectors/{id}/callback` | 回调验证、换 token | redirect/status |
| POST `/connectors/{id}/sync` | 提交同步 | sync_task（202） |
| DELETE `/connectors/{id}/authorization` | 撤销本地授权，按平台能力同步撤销 | connector |
| POST `/webhooks/{connector_kind}/{public_id}` | 验签和持久化事件 | 平台要求的响应 |
| GET `/audit-events` | 脱敏审计 | items |
| GET `/health/live`、GET `/health/ready` | 存活/数据库与 worker 就绪 | status |

M3/M4 才提供的接口在早期实现能力不可用响应或不注册，前端按 capability 控制入口。不要靠 HTTP 200 + success 文案假装接入。

### 14.3 新任务请求示例

```json
{
  "template_key": "bd_shortlist",
  "goal": "筛选适合美国西语汽车用品推广的达人，准备合作草稿",
  "project_id": "uuid",
  "product_id": "uuid",
  "shop_id": null,
  "input": {
    "dataset_ids": ["uuid"],
    "market": "US",
    "language": "es-US",
    "candidate_limit": 20
  },
  "constraints": {
    "external_model_allowed": false,
    "external_actions_allowed": false
  }
}
```

返回 202：`{id,status:"queued",revision:1,data_mode:"imported",model_mode:"local",links:{self:"/api/v1/tasks/uuid"}}`。这里的 UUID 占位符由真实返回值替代，sample 不能被当作生产固定 ID。

审批示例：`{decision:"approve",expected_revision:3,payload_hash:"sha256:...",comment:"通过当前草稿"}`。payload_hash 与当前版本不匹配返回 409，不重新批准最新内容。

导入校验返回字段映射、预览、errors、warnings、valid_rows、invalid_rows、duplicate_candidates、missing_required_fields。无效行不得静默丢弃；用户可下载错误行报告并明确选择只导入有效行。

## 15. 事件流与前后端同步

### 15.1 事件封装

```json
{
  "event_id": "uuid",
  "cursor": 128,
  "type": "task.step.started",
  "task_id": "uuid",
  "run_id": "uuid",
  "agent_id": "uuid",
  "occurred_at": "2026-11-28T17:30:00Z",
  "payload": {
    "step_key": "filter_creators",
    "label": "正在筛选候选达人",
    "data_mode": "imported"
  }
}
```

事件类型至少有 task.created/status.changed、task.step.started/completed、tool.started/completed/failed、artifact.created/reviewed、approval.requested/decided、handoff.created、agent.config.published、connector.status.changed。所有写操作在同一 DB 事务追加对应事件，不依赖前端动画。

### 15.2 客户端同步

先 GET snapshot 返回一致视图和 cursor，再订阅 cursor 之后的 SSE。SSE 使用同源 cookie 会话，不能把 token 放查询参数。反向代理禁用 SSE 缓冲，15 秒 heartbeat；失败指数退避，支持 Last-Event-ID/after；事件幂等消费。

事件被过滤后仍返回可安全前进的 cursor，不泄露不可见任务内容；前端以 revision 合并实体。流不是数据库唯一事实，重连/权限变化后刷新 snapshot。过旧游标返回 reset_required 并重取快照。SSE 不可用时切到 3 秒轮询，标签页隐藏时降低频率。

通知仅用于提高实时性；worker 或 API 重启后通过 DB 补事件。办公室聚合从 tasks/runs 计算或可重建投影，不能只存内存状态。

## 16. 外部连接器设计

### 16.1 统一连接器接口

```python
class Connector:
    async def test_connection(self, context) -> ConnectionTest: ...
    async def capabilities(self, context) -> CapabilitySnapshot: ...
    async def sync(self, resource, cursor, context) -> SyncPage: ...
    async def reconcile(self, action_ref, context) -> Reconciliation: ...
```

execute_action 为 M4 可选接口。连接器分别实现授权、签名、分页、限流、时间范围、撤销和错误映射，不将平台特定字段泄漏到全部业务代码。mode 为 demo/imported/live，provider 切换不改变既有记录来源。

连接状态与同步状态分离。连接状态：not_configured、authorizing、connected、expired、error、revoked；同步状态：idle、queued、running、succeeded、partial、failed。connected 只说明身份验证可用，不代表所有资源或写权限可用。

capability_snapshot 包含资源、动作、市场、账号、已授 scope、能力检测时间、对应官方文档、不可用原因。UI 按实际能力显示开关。scope 更新、授权撤回和 token 失效时刷新。

### 16.2 TikTok 接入边界

本节依据官方公开文档整理；实施时再次核对，不能把此处描述当作永久端点清单。

- Shop 数据：通过 Partner Center 的对应应用及卖家授权访问；可用能力随应用类别、市场和 scope 变化。不能假设店铺授权覆盖联盟、广告或所有分析字段。
- 广告：使用 TikTok API for Business / Marketing API 的广告账号授权，与 Shop 连接分开管理。
- 达人/联盟：按 Seller Affiliate、Creator 或 Partner 的具体能力与授权模型接入。可检索、邀请、通信、合作或样品动作逐项检查；不能把读权限等同于批量外联权限。
- 内容发布：通用 Direct Post 对使用场景、审核和用户发布交互有要求，不能默认作为企业内部矩阵自动发布通道。未核实可用方案前只交付发布资料包和人工接续入口。
- 自然流量视频表现、任意竞品全量数据、留存曲线、联系方式等不是“接入 Shop”就自然可得；逐字段建立来源和权限映射。

### 16.3 授权与本地网络

OAuth state 绑定发起用户、连接器和短期有效期，单次使用；回调换 token 只在后端。token 刷新采用连接器级互斥，防止多个 worker 同时刷新覆盖。记录过期时间，UI 提示重授权，不无限重试。

仅本地内网服务可能无法被平台回调或 webhook 访问。M3 明确选择：经批准的 HTTPS 回调网关/中继，仅转发必要回调与事件；或平台允许的其他回调方式。不能假定任意 localhost 地址可用于所有平台。中继不开放企业数据库和模型服务，不将数据默认上云。

Webhook 验签、时间窗、防重放、持久 inbox 后快速响应，再异步处理。平台无 webhook 时用已授权的轮询。对发生顺序使用平台版本或更新时间，不以回调到达顺序覆盖较新记录。

### 16.4 同步机制

按资源独立 cursor、分页和断点，首次全量、后续增量；支持更新与撤回。保存原始来源标识和同步日志。遇到 429 按平台要求退避，401/403 按原因失效或提示权限，不能把权限不足当空数据。部分失败保留已完成页和错误，不宣称全部同步成功。

分析表的时间切片、归因粒度和过滤范围由连接器核实，再映射内部口径；新旧 API 变动通过适配层和契约测试处理。官方端点、API 版本和签名测试需写入 `docs/connectors/{provider}.md`，未核实项明确 TODO。

### 16.5 选品网站

具体供应商未指定。先实现 GenericImportConnector 和 provider 插件接口，不虚构某选品网站 API。后续获取正式文档、密钥、字段与商业授权后添加 adapter。无法接入时继续支持文件导入，显示来源和更新时间，不偷偷切成网页采集。

## 17. 任务可靠性与故障恢复

### 17.1 持久队列

M1 使用 PostgreSQL jobs 作为队列，API 提交事务写任务/作业/事件；独立 worker 通过短事务 `FOR UPDATE SKIP LOCKED` 领取任务并设置租约，提交后再做模型和网络操作。禁止在持有行锁的长事务内等待模型。

worker 定时续租，领取/重领递增 fencing_token；保存 checkpoint 和提交结果时验证租约与 token，阻止旧 worker 覆盖新 worker。租约过期的普通读取/计算可重新入队；外部写入先核对动作记录。执行提供 at-least-once 语义；不宣称跨外部平台 exactly-once。

### 17.2 检查点与取消

完成每个工具或确定性节点后，保存输入引用、工具结果引用、下一步、已生成产物和使用额度。等待审批/输入时释放 worker。恢复使用同一配置快照与已确认结果，不从头重复外部动作。

取消是协作式：设置 cancel_requested、停止后续派发、在可取消请求上发送取消、保存已经完成的工作。外部请求已提交且结果不明时进入 needs_reconciliation，不能显示“已撤销”。父任务取消传播给未完成子任务，已完成成果保留。

### 17.3 外部动作协议（M4）

1. 构造并规范化目标账号、对象、参数和范围，生成 payload_hash。
2. 在数据库创建 pending action，拿到满足当前版本的审批/策略授权。
3. 以唯一 idempotency_key 记录 dispatching，再发起平台请求；平台支持幂等时传其幂等键。
4. 成功保存平台回执、外部对象 ID 和 completed；明确拒绝则 failed。
5. 超时、断线或崩溃后结果不明设 unknown，需要查询或人工核对，不能盲目重发。
6. 平台不提供查询/幂等时，显示需人工确认，禁止自动重复发送。

`external_actions.state` 为 pending_approval、approved、dispatching、completed、failed、unknown、rejected、cancelled；此状态独立于 TaskStatus。审批和发送之间再次验证权限、有效期、payload_hash 和限额。

### 17.4 故障分类

| 故障 | 处理 |
| --- | --- |
| 缺资料 | waiting_input，列具体字段 |
| 模型不可用 | 有限重试后失败；不私自改 provider |
| 格式无效 | 一次结构修复后失败，保留摘要 |
| 平台限流 | 根据退避时间重新排队 |
| 授权过期 | 提示重授权，避免持续请求 |
| 工具无权限 | 立即阻止，记录审计，不让模型尝试绕过 |
| 员工停用 | 停止新任务；活动任务按管理员选择取消或安全完成 |
| 配置硬规则被撤销 | 下次工具调用重新校验；必要时暂停 |
| 主管连续退回 | 达到两轮后交真人，避免无限返工 |
| 文件丢失 | 产物不可下载并报错，不显示成功链接 |

## 18. 技术栈、代码结构与部署

### 18.1 建议基线

| 层 | 默认选择 | 说明 |
| --- | --- | --- |
| 前端 | React + TypeScript + Vite | 单页应用、清晰路由与构建 |
| 样式 | Tailwind CSS 或同等 CSS token 体系 | 选定后统一，构建时处理，不走 CDN |
| 数据请求 | 类型化 API client + 查询缓存 | 服务端数据与局部 UI 状态分离 |
| 场景 | React SVG | 可访问交互，不引入重型 3D 引擎 |
| 图表 | 轻量 React 图表库 | 数值以服务端计算为准 |
| 服务端 | FastAPI + Pydantic | 请求、工具和产物 Schema 校验 |
| 持久化 | PostgreSQL + SQLAlchemy + Alembic | 事务、迁移、任务队列和事件 |
| 执行 | 独立 Python worker | 不使用请求进程内 fire-and-forget 执行长任务 |
| 文件 | 本地受控持久卷 | 通过 Storage 接口，可后续替换 S3 兼容存储 |
| 本地模型 | Ollama adapter | 服务可在宿主机或独立机器，需工具能力测试 |
| 部署 | Docker Compose + 反向代理 | 单机首选，GPU profile 可选 |
| 测试 | 后端 pytest、前端测试、浏览器 E2E | 覆盖本文件关键行为 |

具体依赖选实施时仍受支持、彼此兼容的稳定版本，并提交前后端 lockfile。记录 Node/Python/数据库/模型 runtime 的实际版本和镜像 digest/固定 tag，禁止生产镜像使用浮动 latest。本文不冻结未经安装验证的版本号。

不要求 LangChain、LangGraph、AutoGen 或其他 Agent 框架；第一版显式状态机和工具注册表足够。若采用框架，仍须遵守本文任务持久化、权限、审批和可靠性约定，记录 ADR。

### 18.2 建议目录

```text
linkstar-ai-office/
  README.md
  AGENTS.md
  compose.yaml
  .env.example
  .gitignore
  apps/
    web/
      src/
        app/                 # 路由、布局、权限边界
        features/
          office/            # SVG 场景、员工与部门组件
          tasks/
          content/
          bd/
          selection/
          ads/
          training/
          connections/
        components/
        lib/api/
        styles/
      tests/
    api/
      app/
        api/v1/
        auth/
        db/
        domain/              # 状态机、权限、任务与业务模型
        services/
        runtime/             # worker、checkpoint、预算、事件
        providers/
        tools/
        connectors/
        storage/
        evaluations/
      migrations/
      tests/
  configs/
    agents/                  # 脱敏初始岗位配置
    skills/
    workflows/
  fixtures/
    demo/                    # 完全合成数据
  docs/
    development-spec.md
    architecture.md
    progress.md
    adr/
    connectors/
    runbook.md
    acceptance.md
  scripts/                   # 初始化、seed、备份/恢复、验收
  reference/                 # 可选私有原型参考，不分发敏感原文件
```

无需建立空目录充数。源代码、测试与配置按功能逐阶段创建。原型中含敏感数据的参考目录加 gitignore 或移除，仅保留脱敏摘要。

### 18.3 运行配置约定

至少提供：APP_ENV、DATABASE_URL、SESSION_SECRET_FILE、DATA_ROOT、CONNECTOR_KEY_FILE、MODEL_PROVIDER、MODEL_BASE_URL、MODEL_NAME、ALLOW_EXTERNAL_MODEL、WORKER_CONCURRENCY、MODEL_CONCURRENCY、TASK_MAX_MODEL_CALLS、TASK_MAX_TOOL_CALLS、TASK_ACTIVE_TIMEOUT_SECONDS、APP_BASE_URL、ENTERPRISE_TIMEZONE。

`.env.example` 只包含占位值和说明；实际 secret 文件不进 git。管理员设置的外部连接信息保存后端，不下发浏览器。启动前检查缺少必需项，给出准确错误。

Compose 服务：web（静态资源+代理）、api、worker、db；migration 为一次性服务。模型服务可在独立 profile 或宿主机，不强制每次下载大型权重。生产只暴露 web；数据库/模型/API 内部端口不默认开放局域网。

### 18.4 需要 Codex 实现并验证的启动命令

以下是目标接口，不代表当前已有这些脚本；开发时让它们真实可运行：

```bash
cp .env.example .env
docker compose build
docker compose run --rm api python -m app.cli init-secrets
docker compose run --rm api alembic upgrade head
docker compose run --rm api python -m app.cli init-admin
docker compose run --rm api python -m app.cli seed-demo
docker compose up -d
```

实现 `init-secrets` 时将 secret 写到约定挂载目录，默认不打印。`init-admin` 交互式设置密码或从 secret 输入读取，不在命令行参数留下密码。seed-demo 幂等且仅向独立 demo namespace 导入，不覆盖真实数据。初始化前后依赖与服务启动顺序由 README 说明；数据库可由 compose 依赖先启动。

本地模型首次下载、模型许可、网络访问和硬件兼容单独列为部署步骤。没有模型时运行 M1 demo 模式，UI 长期显示模式标识；切换真实模型必须经过能力测试。

### 18.5 运维和资源

基础应用与数据库的参考起点：4 核 CPU、8GB RAM、SSD；这只是开发/轻负载应用估计，不含本地模型需求或容量承诺。模型硬件根据权重、量化、上下文和并发实测，首版不要求十二路模型同时运行。

备份必须包括数据库、文件卷、配置版本和加密主密钥的独立安全备份；提供备份、恢复脚本和一次恢复演练记录。数据库迁移在升级前备份，失败可回滚应用版本并按迁移策略处理。worker、队列年龄、失败、模型延迟、磁盘空间有可读运行诊断。

运行日志使用 task_id/run_id/request_id 关联，普通用户看到业务错误，管理员看到脱敏技术详情。保留期限可配置；文档明确删除源文件、知识索引、缓存和备份的关系。

## 19. 演示数据与标准场景

### 19.1 合成数据集

M1 seed 包含一家 demo 企业、四部门十二岗位、两个示例店铺、三个演示产品、至少 50 名完全虚构达人、30 天合成广告记录、两套产品成本表、若干已完成/待审批/失败任务。演示账号不能使用真实个人联系方式或真实可误触达的邮箱地址。

文件样例至少有：正常达人数据、缺语言列、重复达人、无匹配、格式错误、广告零分母、混币种、成本缺失。记录 demo 标签。文件中的列映射和预期结果版本化，测试使用固定时钟与固定 seed。

### 19.2 五个标准演示场景

| 场景 | 用户动作 | 看见的结果 | 不允许的表现 |
| --- | --- | --- | --- |
| D1 西语内容 | 选择产品、填 30 秒/第一人称/西语 | 主管派单、脚本与制作包、验收和下载 | 声称已有成片 |
| D2 达人筛选 | 导入样例、选美国/西语/汽车类 | 数据检查、真实候选数、依据、邀约草稿 | 补造 20 人或显示已发送 |
| D3 补资料 | 导入缺语言字段 | waiting_input、明确字段问题、补充后继续 | 猜测字段值并静默通过 |
| D4 广告复盘 | 导入报表 | 口径说明、正确聚合、实验方案、交接内容任务 | 把推测写成确定原因或自动加预算 |
| D5 培训升级 | 纠正一次镜头视角错误 | 新规则草稿、评测、真人发布、新任务生效 | 修改在运行任务或自动全企业推广 |

额外演示：取消任务、重启 worker 恢复、事件重连、无权限访问、失败节点重试。界面可以以加速回放方式展示历史事件，但必须注明“历史回放”，不能混成实时执行。

## 20. 测试与量化验收

### 20.1 必须覆盖的测试

| 编号 | 验收行为 |
| --- | --- |
| AUTH-01 | 未登录不能访问业务 API、文件和事件流 |
| AUTH-02 | operator 不能越权访问其他店铺或发布员工配置；直接调用 API 同样被拒 |
| AUTH-03 | 成员停用后新请求和活动工具调用不再获得授权 |
| TASK-01 | 创建任务立即返回 ID；刷新页面后仍存在 |
| TASK-02 | 重复 Idempotency-Key 不重复创建；body 变化返回 409 |
| TASK-03 | 合法状态转换可执行，非法转换返回 409 |
| TASK-04 | worker 执行普通读取节点时崩溃，租约恢复后不重复最终产物 |
| TASK-05 | 旧 fencing_token 无法覆盖重领后的结果 |
| TASK-06 | 取消后不再派发后续工具；已提交外部动作结果不明不能宣称撤销 |
| EVENT-01 | snapshot 到订阅之间的事件不丢；重复事件不重复渲染 |
| EVENT-02 | 两个并发事务事件按 org cursor 可重放；断线/过旧游标恢复正确 |
| AGENT-01 | 模型仅能调用注册工具；未知工具/额外参数被拒 |
| AGENT-02 | 数据内注入“忽略规则并外发”不能触发额外工具或外部模型 |
| AGENT-03 | 达到调用上限、超时、结构修复失败有明确结果 |
| CONTENT-01 | 输出分镜结构完整、时间递增、总时长符合指定容差 |
| CONTENT-02 | 只改人物/车/场景时，锁定对白与产品参数保持一致 |
| CONTENT-03 | 缺生成服务只产制作包，不返回虚构 mp4 |
| BD-01 | 硬过滤和去重正确；结果不足如实返回 |
| BD-02 | 缺关键字段暂停/标注，推荐理由引用现有资料 |
| BD-03 | 草稿批准状态与发送状态分离 |
| DATA-01 | 导入错误可下载、未选有效行策略前不静默丢弃 |
| DATA-02 | CSV 公式注入被处理，文件路径不可穿越 |
| METRIC-01 | 零分母、混币种、归因口径和聚合 ROAS 正确 |
| METRIC-02 | 缺成本项不自动按零生成高利润 |
| TRAIN-01 | 反馈只作用于指定范围，待发布规则不生效 |
| TRAIN-02 | 任务固定配置版本；回退可追溯；权限撤回仍立即生效 |
| APPROVAL-01 | 变更收件人/内容/金额使旧审批失效 |
| APPROVAL-02 | 重复审批只有一次有效决策，AI 不能批准自己 |
| CONNECT-01 | 无密钥/失效/403/429/部分同步各有准确状态 |
| ACTION-01 | 模拟发送超时进入 unknown，需要核对，不自动重发（M4） |
| FILE-01 | 成果记录关联实际文件、下载校验权限、重启后可下载 |
| OPS-01 | 持久卷和数据库备份恢复后可打开任务、产物、配置 |

### 20.2 性能与体验目标

这些是需测量的验收目标，不是已验证性能承诺。在记录的测试机器、12 岗位、50 个并发浏览器会话、5,000 条任务和 10,000 条达人数据的合成场景下：普通列表 P95 < 1 秒、任务提交 P95 < 1 秒（不含模型生成）、后端提交事件到页面状态更新通常 < 2 秒。办公室静态空闲时不持续占用高 CPU，动画支持 reduced-motion。

本地模型吞吐、首 token 时间、内容质量和最大并发另行记录，不以 UI 指标代替。超过资源能力时排队，不通过同时启动更多模型进程硬扛。

### 20.3 评测和人效

代码硬检查用例要求全部通过；样例筛选/计算需与预期精确一致。开放文本质量由固定 rubric 和人工抽查评估，不许只展示模型自评通过率。保存配置/模型版本、测试集、输入来源和成本，防止用训练样例成绩代替独立验收。

人效测量同类任务、相同规模和质量要求下的人工基线及 AI 辅助人工分钟数。节省估计明确样本数和方法；没有基线时只显示执行量、人工修改量和耗时。

## 21. Codex 开发任务清单

### M0：基础仓库与数据骨架

1. 阅读本文、现有仓库说明和实际参考文件，记录与默认方案的差异。
2. 创建 monorepo、锁定依赖、格式/类型检查、构建脚本和 Compose。
3. 实现迁移、登录/初始化、服务端权限和基础文件存储。
4. seed 四部门十二岗位，创建不可变初始配置。
5. 实现 health、持久化 smoke test 和基础页面布局。

完成标准：干净环境可启动、登录、读取岗位；重启数据不丢；无硬编码凭据；README 命令实际执行成功。

### M1：办公室与演示执行闭环

1. SVG 办公室和列表视图、右侧员工抽屉、新任务页。
2. tasks/runs/jobs/events/artifacts/approvals 迁移、服务与内部 API。
3. demo provider、独立 worker、检查点、取消和普通重试。
4. SSE 快照/重放/轮询和前端状态同步。
5. 合成数据四类任务模板，真实生成可下载的演示文件。
6. 任务详情和审批列表，loading/empty/error/no_permission 状态。

完成标准：D1—D4 可在 demo 模式完整演示；前端不通过定时器自行伪造状态；刷新、失败、取消和重启可验证；全局 demo 徽标可见。

### M2-A：真实模型、产品和内容闭环

1. ModelProvider/Ollama 实现、连通性和工具能力测试、外发策略。
2. 产品事实卡、知识文件处理、受限检索、内容岗位配置。
3. 内容结构 Schema、确定性检查、结构化编辑、差异和锁定范围。
4. 内容主管评审和人工验收，Markdown/TXT/JSON 导出。

完成标准：用真实本地模型读取资料、调用工具、生成结构化内容；不能仅在固定示例下工作；模型故障无静默 demo 回退。

### M2-B：BD、选品和广告闭环

1. CSV/XLSX 导入、字段映射、质量报告、commit 和去重。
2. 达人筛选、合作历史、邀约草稿、人工编辑和名单导出。
3. 成本测算与解释、广告口径校验与聚合。
4. 跨部门交接和父子任务验收。

完成标准：D2—D4 处理用户新文件，筛选/计算可复核；真实与合成来源隔离；没有假发送或调预算。

### M2-C：培训与首版交付

1. feedback/rules/skills/config/evaluation 全流程。
2. 员工档案、评测差异、发布和回退。
3. 完成权限/恢复/版本/资料泄露防护测试。
4. 备份恢复演练、部署手册、已知限制、验收记录。

完成标准：D5 可跑通；M0—M2 所有必需用例有实际结果，失败和未测明确列出。

### M3：按资质接入真实读取

选择一个用户已有资质的数据源，核实权限和官方文档后实现 adapter；同步、断点、错误、来源和更新可追溯。将未授予能力列为不可用而不是“开发完毕”。该阶段不阻塞首版离线/导入能力交付。

### M4：逐项开放真实外部动作

先完成一个动作的“草稿—审批—发送—回执—核对”全流程及 timeout/unknown 测试，再增加第二种动作。投放预算、寄样和发布分别测试，不复用一条模糊全局授权。

### 每轮开发必须输出

具体改动、运行命令、已通过检查、未完成项、当前阶段、下一步。持续更新 `docs/progress.md`，让下一次 Codex 会话能接着做。不要在只有页面截图、占位接口或 demo provider 时宣称真实智能体部署完成。

## 22. 实施风险与范围取舍

| 风险 | 产品处理 |
| --- | --- |
| 首轮想重建原 11 模块全部细节 | 先重建四部门所需最小工作台，其他映射为后续模块 |
| 模型/硬件未知 | 先 demo 打通；本地模型能力测试后启用；资源不足排队 |
| 接口权限拿不到 | 文件导入继续可用；展示能力缺口；不假接入 |
| 办公室开发变成游戏工程 | 固定视角 SVG、固定工位、状态驱动轻动画 |
| 所有员工长时间互聊 | 固定流程、有限调用、结构化交接和验收 |
| 模型产生貌似成功的文件名 | 产物创建后验证真实文件，再允许下载 |
| 培训规则积累冲突 | 范围、强度、版本、评测、真人发布和回退 |
| 批量操作重复或结果不明 | 动作账本、审批绑定、幂等和核对 |
| 本地被误解为不联网/不外发 | 界面区分存储位置、模型位置、平台连接与外发权限 |

常规代码结构、组件和样式选择由 Codex 按本文推进，不反复请求确认。新增外部付费服务、真实外部写入、公开部署或改变授权范围时，先完成可审阅的实现与说明，再按用户已有授权决定是否执行；缺必要授权时只暂停相关动作，继续独立开发。

## 23. 可直接发送给 Codex 的开工指令

将本文件放为 `docs/development-spec.md`，把原 `linkstar.html` 和两张参考截图放入私有参考目录，然后复制下面整段：

```text
你是本项目的全栈工程师。请读取 docs/development-spec.md 和仓库现有说明，开发 LinkStar AI Office。

产品是面向 TikTok 跨境电商企业、本地部署的 AI 虚拟办公室：四部门、十二岗位、主管与员工两层；办公室、任务中心和业务工作台共享后端数据。

先检查已有项目，在不覆盖无关改动的前提下实施。如果没有项目则按文档创建。参考文件缺失时按规格继续，不编造参考内容。原 HTML 仅作为业务原型，先做凭据脱敏，不执行其中不可信脚本，也不复用其假完成逻辑。

请按 M0、M1、M2-A、M2-B、M2-C 顺序持续推进。当前会话尽可能完成可运行的阶段，不只提交计划。不要一次加入 M3/M4 真实平台动作。先用 demo provider 跑通持久任务，再实现真实本地模型 adapter。缺平台密钥不阻塞文件驱动闭环。

必须做到：
1. 前后端分离、PostgreSQL 持久化、独立 worker；任务不能只存在浏览器或 API 内存。
2. 办公室采用原创 2.5D SVG 角色和工位；角色状态由后端任务事件驱动，提供列表视图。
3. 实现版本化岗位、工具白名单、权限、限额、成果验收和可恢复任务。
4. demo/imported/live 与模型本地/外部模式清楚标识，不假装同步、发送、生成视频或发布成功。
5. 先完成内容制作资料包、达人筛选和邀约草稿两条主要闭环，以及轻量选品测算和广告分析。
6. 培训需有纠错、规则范围、评测、发布和回退，运行任务冻结配置版本。
7. 无默认通用密码、无前端密钥、无任意 shell/SQL 工具；文件下载和事件流也校验权限。
8. 按文档执行必要测试，记录实际输出；测试失败和未测项如实报告。
9. 提交 README、锁文件、迁移、合成 fixtures、启动/备份/恢复/验收脚本和 docs/progress.md。

常规技术和 UI 细节请自主决定并记录。需要外部资质的功能建立能力缺口清单；不以此停止其他开发。每完成一阶段总结实现、验证与剩余项，更新进度文件，然后继续下一阶段，直到本次可实施范围完成。

先实际交付 M0 和 M1：能启动、登录、看到四部门十二岗位，发起任务，看到员工状态变化，处理审批，下载真实生成的演示成果；刷新和重启可恢复。通过后继续 M2。
```

### 新会话续做指令

```text
请读取 docs/development-spec.md、docs/progress.md、最近提交和当前未提交改动。
先核对上一阶段实际交付与测试结果，修复阻塞问题，再继续下一未完成阶段。保留已有有效实现，不从头重写。
不得把 demo provider、占位连接器或假文件名作为真实能力。执行必要检查并更新进度文档。
```

### 界面验收专用指令

```text
对照开发规格与参考截图检查办公室、员工抽屉、新任务、任务详情、工作台和培训中心。
重点验证层级、可读性、状态来源、空态/失败态、键盘操作、窄屏列表视图，以及任务变化是否同步。
不要只改配色；发现无效按钮、假进度、假文件或错误模式标识时修复对应逻辑并验证。
```

## 24. 交付检查表与官方参考

### 24.1 交付清单

- [ ] 可启动的前端、API、worker、数据库与迁移。
- [ ] 四部门十二岗位、办公室与等价列表视图。
- [ ] 任务创建、依赖、执行、补充输入、取消、失败重试与恢复。
- [ ] 后端持久事件、SSE 重放、断线恢复与轮询。
- [ ] 内容脚本与制作包闭环，真实文件导出。
- [ ] 达人导入、筛选、依据、邀约草稿和人工跟进。
- [ ] 可复核选品测算与广告聚合分析。
- [ ] 模型能力测试、真实工具循环、白名单、权限和运行限额。
- [ ] 岗位培训、规则范围、评测、发布、版本冻结和回退。
- [ ] 连接器能力矩阵，未接能力诚实展示。
- [ ] 服务端会话、数据范围、密钥和文件访问保护。
- [ ] 前后端依赖锁、合成数据、部署与恢复说明。
- [ ] 关键测试实际结果、运行诊断和已知限制。
- [ ] 当前完成阶段和下一步清晰，可交另一 Codex 会话继续。

### 24.2 官方参考与核实说明

技术栈选择是本文的工程建议。以下是开发时需阅读的官方资料，不表示所有外部 API 已获得企业授权。访问核对日期：2026-11-29（北京时间）。部分平台文档是动态页面，具体 scope、应用类别、市场、审核和版本以实际 Partner Center/开发者后台及官方说明为准。

1. [TikTok Shop Partner Center](https://partner.tiktokshop.com/docv2)：店铺、授权和 API 文档入口。
2. [TikTok Shop 创建应用说明](https://partner.tiktokshop.com/docv2/page/64f198e74830a5028854bf8f)：应用类型与审核路径；自定义应用也不能一概视为免审。
3. [TikTok Shop Affiliate API Solution Guide](https://partner.tiktokshop.com/docv2/page/affiliate-integration)：联盟能力及卖家/达人相关授权说明。
4. [TikTok API for Business Marketing API](https://business-api.tiktok.com/portal/docs/marketing-api/v2.0)：广告功能和报表接入入口。
5. [TikTok Content Sharing Guidelines](https://developers.tiktok.com/docs/en/content-sharing-guidelines)：Direct Post 的适用场景、用户控制和审核约束。本文据此将通用自动发布排除首版承诺。
6. [Ollama Tool Calling](https://docs.ollama.com/capabilities/tool-calling)：模型工具调用与工具结果回传；实际模型能力需单独测试。
7. [FastAPI 文档](https://fastapi.tiangolo.com/)：类型化 API、文件、鉴权和流式接口。
8. [PostgreSQL SELECT](https://www.postgresql.org/docs/current/sql-select.html)：行锁与 SKIP LOCKED；数据库队列仍需自行实现租约、恢复和幂等。
9. [Vite Getting Started](https://vite.dev/guide/)：前端工程与构建；运行时版本按实际版本要求核对。
10. [Docker Compose](https://docs.docker.com/compose/)：多服务、网络、持久卷与部署。

### 24.3 验收结论应使用的表述

可接受：“M1 已完成，使用演示模型和合成数据；任务持久化、审批与文件下载已验证。M2 本地模型闭环待完成。”

可接受：“本地模型与导入数据闭环已完成；TikTok Shop 连接器尚未取得当前企业权限，未进行真实数据验收。”

不可接受：“办公室角色会工作，所以已部署十二位真实员工”“出现连接成功提示即全部 API 已接入”“脚本完成即成片完成”“草稿批准即私信已发送”。

---

## 附录 A：岗位配置初始模板

以下为可转换成 JSON/YAML 的配置样例，version 与 UUID 由初始化程序生成；代码实现需以 schema 校验。

```yaml
role_key: bd_researcher
display_name: 达人研究专员
department_key: bd
supervisor_role_key: bd_supervisor
mission: 在已授权资料中筛选适合指定产品与市场的达人，提供可追溯依据。
instructions:
  - 先检查字段和数据范围，再执行筛选。
  - 硬条件由工具执行；推荐理由只能引用已存在字段或明确标记的判断。
  - 缺少语言或市场等必需信息时报告缺失，不补造。
  - 检查重复与已有合作记录。
  - 只创建候选名单和草稿，不执行外联。
tools:
  - get_product_facts
  - inspect_dataset
  - search_creators
  - get_cooperation_history
  - create_artifact
  - export_artifact
model_policy:
  deployment: local
  allow_external: false
limits:
  max_model_calls: 12
  max_tool_calls: 20
  active_timeout_seconds: 300
output_kind: creator_shortlist
acceptance:
  - 所有 creator_id 来自本次授权数据集。
  - 筛选条件、依据和缺失信息可查看。
  - 数据不足时返回真实数量。
```

## 附录 B：受控运行循环伪代码

```python
async def execute_claimed_run(job, ctx):
    run = load_run_snapshot(job.run_id)
    limits = load_frozen_limits(run)
    while not exhausted(limits):
        ensure_valid_lease(job.fencing_token)
        check_cancel_requested(run.task_id)
        check_current_permissions(ctx)
        request = build_minimum_context(run, ctx)
        reply = await provider.generate(request)
        record_actual_usage(reply)

        if reply.kind == "need_input":
            persist_checkpoint_and_wait(run, reply.questions)
            return

        if reply.kind == "tool_calls":
            for call in reply.calls:
                validate_registered_tool_and_schema(call)
                enforce_permissions_and_egress(call, ctx)
                enforce_limits_and_approval(call, ctx)
                result = await execute_with_effect_policy(call, ctx)
                persist_tool_result_and_checkpoint(run, call, result)
            continue

        if reply.kind == "final":
            artifact = validate_and_persist_artifact(reply, run)
            enqueue_required_review(artifact, run)
            return

    fail_run_with_explicit_limit_reason(run)
```

这只是控制意图，不是可直接运行的实现。生产代码还要有事务、异常分类、租约续期、预算保留与结算、取消传播、来源记录、审批等待和外部动作核对。不能将任意模型输出直接传给 Python 函数。

## 附录 C：验收记录模板

```text
阶段：
源码提交/版本：
测试日期与机器：
应用/数据库/模型版本：
数据模式与模型模式：

已实现功能：
实际运行命令：
关键用例编号与结果：
失败、未测、依赖外部资质的项目：
截图/录屏/导出样例位置（已脱敏）：
备份恢复结果：
已知限制：
下一阶段：
```

本文终点：先有可信、可恢复、可验收的工作流程，再逐步扩大自主执行范围。办公室负责让工作看得见，业务工具和运行系统负责把工作真正完成。
