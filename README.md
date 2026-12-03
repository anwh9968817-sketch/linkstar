# LinkStar AI Office

## 2026-12-03：LinkStar 产品知识库

当前知识库以独立的 WeKnora v0.9.1 为基础，连接飞书资料与火山模型，提供助手整理、正式知识检索和原生 API。新对话是助手工作台；生成文件、专用助手和高级设置已收敛到对应入口，产品界面统一 LinkStar 品牌。

- [知识库部署与日常操作](docs/weknora-integration.md)
- [品牌定制补丁与恢复步骤](assets/branding/README.md)
- [今日交付说明](docs/delivery-20261203.md)

本仓库保存源码、配置示例、测试、品牌资产和定制补丁。账号密码、API Key、数据库、原始内部资料及运行日志保留在本机忽略目录，迁移服务器时单独安全转移。下方的旧规范草稿能力继续保留兼容。

## 飞书产品知识管理

产品知识库现为独立全屏界面 `/knowledge-center`（旧 `/knowledge` 同样可访问），拥有自己的产品目录、飞书文档管理和 API 接入入口，沿用现有账号与服务。每个产品保存标识、概述、属性表，以及可独立新增/编辑的使用说明、QA 和备注文档。负责人可用火山模型生成 `product.v1` 规范草稿，再按四部门发布固定版本。

本机已配置飞书和火山模型，C316 实际规范草稿现含 20 项属性、4 篇说明/QA/备注文档，保持未发布。原始资料仍待确认。四部门工作台已增加真实产品知识查询，办公室自动执行任务仍使用演示模型，没有自动知识注入或向量问答。

产品页三个视图：「规范知识」维护属性表和文档，切换编辑/预览/正式版本；「原文与来源」预览已同步原文、跳转飞书编辑、登记新来源和重新同步；「发布与权限」检查来源、设置部门、发布/撤回。用户已选择在飞书云文档编辑原文后回系统同步，不通过本系统直接写回。图片、视频和部分组件仅标记未解析，请打开飞书查看。

日常流程：新增产品并填写产品标识 → 原文与来源登记并同步 → 勾选来源「重建草稿」（会替换当前已保存草稿，正式版本保留）→「AI 整理为规范版」→ 核对表格与说明/QA 并保存 → 预览原文并确认可引用 → 选择部门发布。干净编辑器自动载入模型新结果，未保存文字不会被轮询覆盖；有冲突时可复制合并后重新加载。可以从空白产品手动维护规范知识。编辑草稿不会改变正式版本；撤回、来源更新/停用/已知同步失败会使正式内容停止查询，尚未同步的飞书变化不能即时感知。

知识模型配置在服务端 `KNOWLEDGE_MODEL_FILE` 指定的 JSON，默认 `.local/secrets/knowledge-model.json`。新机器在受限目录自行建立以下结构，并将 `org_id` 设为目标数据库企业 ID；不要放进 `VITE_` 配置或提交源码：

```json
{
  "provider": "volcengine",
  "org_id": "目标企业 UUID",
  "base_url": "https://ark.cn-beijing.volces.com/api/v3",
  "model": "doubao-seed-2-1-lite-260915",
  "api_key": "由部署人员安全填入"
}
```

目前仅支持北京区域。整理请求将保存的草稿发送给所配模型，无联网搜索；结果先校验规范结构再保存，失败保留原草稿，独立记录 token 用量。失败后先核对状态再手动重试，避免重复计费。会话查询为 `GET /api/v1/knowledge/collections/search?q=关键词&department=content`，沿用企业/部门授权。

「API 接入」可由负责人创建只读密钥，明确部门和 1–365 天有效期，明文仅创建时返回，数据库仅存哈希；可随时撤销。调用时使用 `Authorization: Bearer YOUR_KNOWLEDGE_API_KEY`：

```text
GET /api/v1/knowledge/external/products/c316
GET /api/v1/knowledge/external/search?q=供电&department=content
```

返回正式版的 `product_key`、属性/文档结构、正文、来源和版本信息。查询范围取密钥部门与发布部门的交集；无 Cookie 或发布权限。过期/撤销、创建者被停用或失去负责人身份即失效。该密钥无法新增或编辑知识；管理接口使用已有登录和 CSRF。

新环境先完成原有数据库与管理员初始化，再在项目根执行：

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe scripts\feishu.py configure --credentials-file 本机凭据文本路径
.\.venv\Scripts\python.exe scripts\feishu.py sync --source 本机资料配置JSON路径
```

凭据文本格式为独立行 `App ID`、实际 ID、`App Secret`、实际 secret；资料 JSON 包含 `source_url` 与 `product_key`。两类文件均放在 `.local/` 或其他受限位置。存在多个企业时用 `--org-id` 明确绑定；不得把原始文件上传仓库。日常登录后进入「产品知识库」，API 在 `/api/docs` 的 knowledge 分类。

当前 E 盘解压副本已安装锁定依赖并初始化自己的本地数据库。首次管理员账号为 `admin`，随机密码只保存在本机 `.local/secrets/initial-admin-password.txt`。启动仍使用 `.venv/Scripts/python.exe scripts/dev.py up`；本机没有系统 npm 时，开发脚本可使用忽略目录中的本机 npm 包装器。该本地工具不随源码迁移，新机器按下文安装 Node/npm。

实现与限制见 [飞书接入设计](docs/feishu-integration.md)。

企业本地部署的 AI 虚拟办公室，面向跨境电商团队，连接内容、达人 BD、选品与广告四部门十二岗位。

当前交付：M0 本地开发基础及 M1 核心演示闭环。可以登录、查看 SVG 办公室/岗位列表、提交持久任务、补充输入、重试/取消、验收成果并下载真实 JSON/Markdown 文件。办公室任务仍使用明确标识的演示模型和合成数据；独立飞书知识模块可保存真实导入资料，两者尚未自动衔接。

完整 M1 调度、真实模型、业务文件导入及培训仍在后续范围；真实发送、发布、调预算等外部动作未开放。详细差距见 [验收记录](docs/acceptance.md)。

已新增 [经营总览模块](docs/business-overview.md)：登录后点击左侧「经营总览」或访问 `/overview`，查看经营指标、店铺/日期筛选、趋势与归因、费用和库存、月目标、大屏及每日 CSV。当前为明确标识的合成演示数据，仅企业负责人可访问；本机已补充演示资料并在 PyCharm 重启服务。其他已有数据库执行一次 seed-demo 后即可加载样例。

## 在当前机器启动

已提供 PyCharm 运行配置 `.run/LinkStar.run.xml`：选择顶部 **LinkStar** 并点击运行，即会使用项目虚拟环境启动数据库、API、worker 和前端。点击停止按钮结束应用进程。当前机器已初始化管理员 `admin`，本机随机初始密码保存在忽略目录 `.local/secrets/initial-admin-password.txt`，不记录在源码中；其他检出不会获得此密码。

当前机器已可直接使用上述 PyCharm 配置运行。以下初始化命令仅用于尚未创建管理员的新数据库：

```powershell
.\.venv\Scripts\python.exe scripts\dev.py db
.\.venv\Scripts\python.exe -m app.cli init-admin
.\.venv\Scripts\python.exe -m app.cli seed-demo
.\.venv\Scripts\python.exe scripts\dev.py up
```

访问 http://127.0.0.1:5173。没有预设通用账号密码。API 文档在 `/api/docs`。

账号已初始化后，日常只需最后一条命令。Ctrl+C 停止 API、worker 和前端；数据库与文件保留。修改密码使用 `python -m app.cli reset-password --login 你的账号`，需使用上述虚拟环境的 Python。

## 从新检出安装（Windows）

已在本机 Node 24.16.0、Python 3.14.6 下验证。需 Python 3.12–3.14 和 Node >=22.12，精确依赖由锁文件提供；其他机器和版本尚未完整验证。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install uv==0.13.10
.\.venv\Scripts\uv.exe sync --locked
npm ci
.\.venv\Scripts\python.exe scripts\dev.py setup
```

然后执行上面的管理员初始化、合成资料 seed 和启动命令。便携 PostgreSQL 仅监听回环地址 55432，使用随机 SCRAM 密码；本地 `.env`、数据和 secret 不进 Git。

已有 PostgreSQL 时手动从 `.env.example` 创建 `.env`，设置自己的连接信息，依次执行 `init-secrets`、`alembic upgrade head`、`init-admin`、`seed-demo`，再分别启动 API、worker、前端。不要运行专为便携数据库提供的 dev.py setup。

## 验证命令

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check apps/api scripts --select F
.\.venv\Scripts\ruff.exe format --check apps/api scripts
npm run format:check
npm run build
```

pytest 只使用 `_test` 数据库，会清空该测试库的业务表；本地 setup 自动创建 linkstar_test，不接触应用库。可以通过 TEST_DATABASE_URL 指定独立测试库。

后端契约变更后重新生成前端类型：

```powershell
.\.venv\Scripts\python.exe -m app.cli export-openapi
npm run api:types
```

## 部署与维护

产品知识库已接入独立的 WeKnora Lite，本机管理入口 `http://127.0.0.1:8080`，LinkStar 入口 `http://127.0.0.1:5173/knowledge-center`。飞书原文、待审核整理和四部门正式知识库分开；当前正式库为空，待人工审核后放入内容。模型、登录、启动、API 契约和迁移边界见 [WeKnora 运行说明](docs/weknora-integration.md)。旧规范表格和草稿在 `/knowledge-legacy` 保留。

已提供 [Compose 配置](compose.yaml)、固定 tag Dockerfile 和 Nginx 代理。当前机器没有 Docker，因此容器构建和生产 HTTPS 尚未实测。[运维手册](docs/runbook.md) 记录初始化、备份、恢复与诊断命令。

## 跨模型接力

统一规则：[AGENTS.md](AGENTS.md)。项目需求：[PROJECT.md](docs/PROJECT.md)。最新现场：[HANDOFF.md](docs/HANDOFF.md)。重要决策：[DECISIONS.md](docs/DECISIONS.md)。完整规格：[development-spec.md](docs/development-spec.md)。架构：[architecture.md](docs/architecture.md)。

切换 Codex、Claude、Gemini 或新对话时，传递同一份项目与必要的未提交改动，然后发送：

```text
请先阅读 AGENTS.md、docs/PROJECT.md、docs/HANDOFF.md 和 docs/DECISIONS.md，核对源码、Git 状态和已有验证结果，继续下一未完成阶段。不要从头重写，不要假设你读过此前聊天。每完成一个有意义的步骤和结束本轮前，更新交接记录。
```

`docs/progress.md` 只链接最新交接记录，避免进度分叉。当前 E 盘副本为无 `.git` 的解压目录；迁移设备时须传递实际源码和必要本地数据，不能沿用历史交接中的 Git 状态。

用户已补充的真实产品资料入口见 [产品资料准备](docs/product-materials.md)。内部图片与事实草稿在被忽略的本地目录中，尚未接入应用检索；迁移时需单独传递。

## 插件中心

访问 `/plugins` 选择和启停业务策略/数据连接，新任务可选择方法与参数。当前五种策略覆盖四个部门，选品含贡献利润和目标利润/广告成本上限两种方法；数据连接仍只有本地合成资料。任务固定使用的版本和参数。插件接入约定、扩展步骤及未开放能力见 [插件架构](docs/plugins.md)。
