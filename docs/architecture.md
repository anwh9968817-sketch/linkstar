# 当前架构与实现边界

## 进程与持久化

React/Vite 通过同源 `/api/v1` 访问 FastAPI。开发代理和生产 Nginx 都将 API 转发到后端；worker 为独立 Python 进程，任务不在浏览器或请求内存中执行。

PostgreSQL 保存用户、会话、企业、部门、岗位、不可变配置版本、任务、run、job、工具调用、事件、成果、审批与文件元数据。本地受控目录保存真实文件；文件 ID 与存储键分离，用户不能指定存储路径。迁移 `0001` 使用冻结 schema，后续变更要新增迁移，不能直接修改该快照。

job 使用短事务与 `FOR UPDATE SKIP LOCKED` 领取，租约过期可重领，提交时核验 owner/token/有效期。演示步骤之间保存 checkpoint；不同 worker 的旧 token 不能覆盖重领后的结果。这个锁机制参考 [PostgreSQL SELECT 官方文档](https://www.postgresql.org/docs/18/sql-select.html)，具体恢复语义仍由项目代码和测试实现。

所有 M1 模型/工具操作都为短时确定性本地操作；真实模型长请求上线前，还需增加活动执行超时、租约续期与取消传播，不得直接复用当前 30 秒租约而不修改运行控制。

## 会话与授权

Argon2 哈希密码，服务端持久化会话，HttpOnly / SameSite cookie，修改请求验证 CSRF 和来源。生产要求 HTTPS、Secure cookie；开发仅允许回环地址。登录失败限速保存在数据库中。每次业务请求和每个 worker 步骤重新检查成员状态与部门范围；技术 admin 不自动拥有业务数据读取权限。

当前 API 只提供按部门授权的演示任务，未开放店铺/项目输入和业务操作，不能视为店铺/项目级授权已经完成。未来引入这些实体时，必须将范围校验贯穿 API、worker、下载和事件。

## 事件与前端

任务状态变化与事件在同一事务内写入。企业游标由企业行锁串行递增；快照用 REPEATABLE READ 对齐状态和游标。SSE 携带 cookie 身份并持续重新验证，支持 after/Last-Event-ID；前端断线后使用轮询并尝试重连。

前端接口类型来自后端 OpenAPI，生成命令见 README。前端轮询只刷新服务端状态，不产生伪造任务或进度。当前无事件清理策略，因此尚无需要 reset_required 的保留窗口；上线保留策略前需补全对应协议和测试。

## 模型与工具

办公室任务当前只有 DeterministicDemoProvider。它返回受约束的工具请求或最终内容，通过冻结计划委托策略/数据插件；现有岗位工具白名单只允许 inspect_demo_data。工具名不能决定企业、路径或外部 URL，数据读取由宿主绑定的连接器接管。运行限额按服务端配置与冻结岗位配置取更严格值。知识合集另有独立火山整理适配器，不改变办公室 provider。插件协议与模型供应商分离，详见 [plugins.md](plugins.md)。

四个流程使用五种业务策略，读取对应企业的合成产品、达人、成本或广告记录，生成真实 JSON/Markdown 文件并提交人工验收。金额计算使用 Decimal；广告按币种、时区、归因窗口分组，零分母返回 null。新增 plugin_states 和 tasks.execution_plan，按企业启停并冻结插件版本、加载源码指纹与参数。

当前模板不包含完整的多岗位独立 run、子任务依赖 DAG、主管 rubric 返工或跨部门交接，不能将十二岗位展示当成这些调度能力的完成证据。

## 扩展方向

先补齐 M1 调度与完整演示验收，再引入 Ollama provider、产品事实版本与受限检索、CSV/XLSX 导入和业务编辑，最后实现配置评测/发布/回退。M3/M4 真实平台动作需逐能力核实授权；没有实现的能力在界面明确显示阶段与限制。

## 飞书只读知识模块

0003 新增 knowledge_documents、knowledge_versions、knowledge_sync_jobs；仅凭据绑定企业的 owner 可登记与管理。飞书网络读取在同步作业中执行，不复用演示任务 Job 或短时 Connector.read。作业在每次请求前续租，提交时检查租约 token、有效期、成员和资料启用状态；崩溃可重领，连续三次中断转失败。API 保留同一企业/文档的一个活动作业，同内容哈希幂等保存快照。文档变更使原批准版本退役，人工确认后才进入关键词检索；API 读取失败暂时排除该资料检索，历史版本仍由 owner 预览。

当前没有定时同步、图片视频解析、真实模型检索增强或任务知识版本绑定。现有 imported/live 插件门控保留；新模块没有把真实资料伪装为 DemoRecord 或演示脚本输入。详情见 feishu-integration.md。

## 知识合集与模型整理

0004 新增 knowledge_collections、knowledge_publications、knowledge_summary_jobs。负责人管理可修改草稿和来源绑定，发布时复制成不可变版本并记录允许部门。成员只能按组织和自身部门读取有效正式版本，私有草稿、未发布标题及模型状态不暴露。待确认来源可进入草稿；发布和查询要求来源已批准、启用、当前且无已知同步错误。源文档权限撤回只有同步发现后才能生效，停用来源可主动即时禁用。没有逐用户继承飞书权限。

独立模型作业持久保存输入修订和所用模型端点，领取后定期续租；网络 IO 在事务外。提交再次检查租约 token、输入修订、owner 身份与来源状态；过期或崩溃不自动再次发起计费请求。模型结果只回填草稿。Responses 请求限定北京 Ark 主机，不启用 web_search，store=false；错误仅保留脱敏码，记录 token 用量，不记录 Key。前端保留未保存文字，轮询不自动覆盖编辑器。

合集查询目前为关键词匹配，可返回有来源的正式片段；没有向量索引或问答生成。管理 API 复用 cookie 会话、CSRF 与审计，不提供外部匿名调用。API/worker 需同时具备同一企业的飞书和模型 secret；专用服务间只读接口见下节，办公室任务固定知识版本仍待扩展。

## 独立产品知识界面与规范 API

0005 为合集/发布新增 product_key、draft_content/content，为整理作业新增 output_format，并创建 knowledge_api_keys。`product_knowledge.py` 验证 `product.v1`（概述、属性表、guide/faq/notes 多篇文档），限制字段与总长度，要求文档 ID 唯一。规范编辑在同一事务保存 JSON 与渲染正文，发布复制两者保证不可变。旧文本编辑会清除已不一致的规范 JSON，但保留未显式修改的产品标识；旧记录可用模型或手工转换。模型规范输出校验失败不更新原稿。

前端 `/knowledge-center` 与 `/knowledge` 使用独立布局，共用现有登录。`KnowledgeCenter.tsx` 管理产品、来源、规范编辑和发布；`ProductContent.tsx` 安全渲染文本/表格，不执行 HTML；`KnowledgeApiPanel.tsx` 管理只读密钥。`PublishedKnowledge.tsx` 在四工作台调用正式查询，并展示规范版。该查询不是自动将知识注入办公室 demo 任务。

`knowledge_api.py` 的 external 接口仅使用 HTTP Bearer 知识密钥，不接受 cookie 替代。每次验证组织、到期/撤销、创建者有效 owner 身份；查询范围取密钥部门与正式版本部门交集，再检查所有来源有效。管理端生成高熵 token，一次性返回明文，仅以现有 session secret 计算 HMAC 存储，列表仅返回前缀/范围/状态；审计不记录密钥或查询正文。恢复或迁移需要保留 session secret，否则既有 API token 无法验证。只读 token 不具备 current_identity 所需的 Cookie/CSRF，因此不能修改资料或权限。
