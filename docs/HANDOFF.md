# 最新交接记录

更新时间：2026-11-30（Asia/Shanghai）。工作目录 E:\linkstar。

## GitHub 上传准备

用户已明确要求将本项目上传至 `https://github.com/anwh9968817-sketch/linkstar.git`，本轮首次提交与推送因此获得授权，覆盖此前默认不自动提交/推送的约定。origin 已指向该地址，分支 main。待上传 95 个文件、约 1.27 MB，包含源码、演示 fixtures、运行配置、锁文件、规格与接力文档。

已扫描待上传文件中的常见密钥格式、私有飞书链接与本机 secret 原值，未发现命中；`.env`、`.local/`（数据库/密钥/备份/内部产品资料）、`.venv/`、node_modules、output、浏览器状态均被 Git 忽略。扫描脚本和报告留在被忽略的 `.local/github-upload-audit.*`。本轮未改业务实现，不重复上一轮 42 项测试；暂存检查只报告原样归档 Markdown 的四处硬换行尾空格及 pyproject.toml 的既有 EOF 空行。

已创建本地首次提交 `e75a37d`（feat: initialize LinkStar AI Office with plugin architecture）与交接提交 `89ecf88`。当前尚未上传成功：GitHub 插件已安装/启用，登录为目标账号，但可访问仓库、安装及已安装账号列表均为空，目标 API 返回 404。用户后来明确希望使用 GitHub 插件；应先让该连接获得目标仓库授权，然后通过插件读取远端并上传，不要盲目尝试写接口。若已有远端 README/提交，应保留其历史及内容，不能强推覆盖。

最新重查（2026-11-30）：目标仓库已是 public（本助手没有修改可见性），插件现在能读取元数据，远端 main 返回 409/Git Repository is empty；元数据 permissions.push=true 是账号权限，不证明当前集成能写。按用户指定插件尝试首次创建 README，返回明确 **403 Resource not accessible by integration**，没有创建文件/提交，远端仍未上传。阻塞已从“读不到私有仓库”收敛到“当前集成缺少有效写入权限”；公开仓库无法解决这一点。需配置支持写入的连接/仓库授权，或完成独立 Git 登录。官方连接说明 https://help.openai.com/en/articles/11145903-connecting-github-to-chatgpt 也区分普通 ChatGPT 只读连接与 Codex 推送能力。原设备授权迟迟不返回，已取消本轮等待进程，不保留失效授权码。

此前 Git HTTPS 后端连接重置，仓库本地改用 schannel、现有回环代理后可连通，但无 Git 凭据。Git Credential Manager 设备授权需要 PTY；用户回复已授权后，本机仍未收到回执/存储凭据，原授权进程可能仍在等待。设备码未写入文件。若后续改回 Git 路径，先核对该进程与 `git credential-manager github list`，必要时重新授权，不能把网页回复视作凭据已保存。成功后先 `git ls-remote origin` 再普通 push。

用户随后发来 127.0.0.1 拒绝连接截图，地址栏端口未提供，已询问是 5173/8000 还是授权回调。当前 2026-11-30 现场检查：55432 数据库和10809现有代理在监听，5173/8000未监听、无 PyCharm/python 进程；本轮没有停止用户应用，说明之前“保持运行”的记录已经过时。待明确页面端口后恢复应用或认证服务，避免把两种问题混为一谈。尚未改业务源码；工作区状态与准确 HEAD 用 git status/log 检查，本段另作交接提交。

## 最新完成：插件式架构 v1

用户要求各业务板块支持多个方法/策略及多个数据平台插件。当前已建立 `apps/api/app/plugins/` 的协议、显式可信注册表、策略/连接器拆分、企业启停状态 API、任务执行计划与版本/源码指纹冻结；四个原演示流程迁入策略，新增目标利润与广告上限选品策略。新增迁移 `0002_plugins.py`（plugin_states、tasks.execution_plan），旧任务通过显式 legacy adoption 接续。模型仍为 demo，无真实平台连接或任意代码热安装。

本轮基础架构与界面已完成并在用户 PyCharm 的 LinkStar 配置中重启生效，应用保持运行：前端 http://127.0.0.1:5173，API 8000，PostgreSQL 55432；最终 readiness 返回 ready/database ok/worker online。插件中心 `/plugins` 按业务策略/数据连接及部门筛选，owner 可启停；`/connections` 转到连接器视图。新任务选择方法、兼容连接与参数，详情显示所用版本；成果和下载 JSON 保留完整执行计划。注册共五策略、一合成连接，选品有贡献利润和目标利润两种方法。

主要文件：`apps/api/app/plugins/`（contracts/registry/builtin/runtime/api/demo_logic/demo_data），`model_contracts.py`、`providers.py`、`services.py`、`worker.py`、`schemas.py`、`db.py`、`main.py`，迁移 `apps/api/migrations/versions/0002_plugins.py`，`apps/api/tests/test_plugins.py`；前端 `App.tsx`、`features/plugins/PluginCenter.tsx`/`plugins.css` 与生成的 `lib/schema.d.ts`。`scripts/dev.py up` 启动时先升级迁移。协议与扩展入口见 [plugins.md](plugins.md)，需求/架构/运行说明及 D008 已同步。没有新增应用依赖。

已停写备份并升级正式本地库至 0002：备份在 `.local/backups/plugins-v1-20261129-65a6d3a8`，记录在 `.local/plugin-refactor/migration-record.json`。迁移前后原有 tasks=5、artifacts=5、files=10、agent_config_versions=12 一致，0001 未改。本轮没有执行新备份的恢复演练。

实际验证：`.venv/Scripts/python.exe -m pytest -q` 最终 **42 passed**，1 条原有 Starlette/httpx 弃用警告；新插件用例覆盖企业/部门/角色边界、启停/重试/修订冲突、参数及能力、旧计划采用、版本不匹配、加载指纹冻结、相同策略切换连接器、外部模式拒绝、成本缺失和导出。`ruff check apps/api scripts --select F`、`ruff format --check apps/api scripts`（37 文件）、`python -m app.cli export-openapi`、`npm run api:types` 均通过。最后仅调整前端结果卡片，之后再次 `npm run build` 与根目录 `npm run format:check` 通过；未重复无关后端测试。曾在 apps/web 内误跑根脚本 format:check，提示脚本不存在；已改在仓库根运行通过。

Playwright CLI 实际检查五策略、选品筛选两项、目标利润策略停用/恢复、单连接、参数预填与切换、任务创建至等待验收、实际 JSON 下载、任务中心及经营总览；390×844 插件页和任务表单无页面横向溢出，桌面/手机截图已查看，位于被忽略的 `output/playwright/plugin*.png`。本轮保留演示任务 `21688720-a7d9-40d1-b697-b8bcfb01f26e`（目标明确标记插件架构验收演示），状态 in_review；新增一成果、两文件，未代替用户验收。目标贡献 2.50 USD，对完整合成成本测算上限 20.19 USD，缺成本记录保持 null；界面已展示上限/目标/不可达提示。JSON 核对通过。启停已恢复为全部启用（目标利润策略留下合法修订/审计记录）；本轮 QA 登录会话已单独注销、临时 cookie 状态文件已删除、QA 浏览器已关闭。登录前两条预期 401 后无新控制台错误，用户应用保持运行。

当前限制：只支持可信内置注册，任务 v1 为一策略/一连接/一数据能力；真实 FastMoss/Kalodata/TikTok 接入、凭据管理、导入/真实数据、复杂参数组件、DAG、多连接、多版本共存/回退、第三方安装及进程隔离尚未实现。协议预留 imported/live，但宿主明确拒绝；没有把此前调研项目自动装入。真实 Ollama、完整 M1 主管派工/租约续期等原缺口仍未完成。

下一步按优先级：1）继续现有 M1 执行控制缺口，接真实外部 IO 前补续租/超时/限额；2）先为真实导入实现版本化行级 schema、来源/币种/时间与数据质量校验，再做本地文件连接器；3）按明确平台和授权实现凭据引用、只读适配器与有证据的选品策略；4）需要多方法编排时另做 DAG、结果映射与多源协议。无本轮阻塞；真实平台选择/授权/数据格式需后续具体接入时确定。更换模型直接从 AGENTS.md、本段和 plugins.md 接续。

Git：main，仍无提交，源码整体为未跟踪/未提交状态；`git diff --check` 无输出（不覆盖未跟踪文件，格式检查另行通过）。未自动提交或推送。以下为此前任务记录，测试数量与能力以本段最新结果为准。

## 最新补充：扩大 GitHub 选品项目检索

用户认为上轮选择太少，要求大规模搜索。本轮执行 28 组 GitHub 关键词检索（每组最多 50 条），得到 1241 条命中、1110 个去重仓库名；另执行 10 组按 Star 排序的 REST 搜索，覆盖选品、商品/达人采集、FastMoss/Kalodata/EchoTik/TikHub、广告趋势、店铺 SDK、利润与 1688 货源。命中数量不代表全部阅读或相关性通过，不把分叉、宣传页和误匹配包装为可用选品系统。

已逐一核对 44 个重点候选的 GitHub 元数据并读取 44 份 README；另静态抽查 15 份实现/许可文件。29 个识别到标准许可、14 个待核实、1 个为 PolyForm Noncommercial。公开网页/SDK/服务示例与完整开源系统分开描述。没有安装或运行外部项目，没有付费数据调用或账号连接，没有证明采集成功率或商业效果。

交付文件：`docs/research/tiktok-projects-20261129.json` 与同名 `.html`。HTML 默认 44 个重点，另可展开 569 个有元数据的候选；支持关键词、六类业务/未评估分类、许可筛选和 Star/推送排序。JSON 保存用途、限制、依赖、README SHA 和代码抽查来源。原始响应、完整静态证据、生成与一次性 QA 脚本在被忽略的 `.local/research/tiktok-wide-20261129/`。

本轮验证：JSON 44 条且唯一、许可计数、阅读/未实跑标记与 HTML 内 569 条数据一致；`node --check` 通过。使用 Playwright CLI 实际验证默认44、标准许可29、Kalodata搜索1、选品类别12、拓展569、Star降序和390px页面无横向溢出（宽表自身滚动）。直接 file:// 的 QA 尝试被工具阻止，改用回环8769临时静态服务完成检查；首次 favicon 404已通过内联空图标修复。已关闭本轮 QA 浏览器和8769服务，没有操作用户 PyCharm 应用。未重跑应用测试，因为应用代码没有改动。

下一步若用户决定接入：优先审查 SeaLeap 离线成本、Sorftime/KSS/FastMoss商品工具、Omkar US商品采集和1688货源；低星的 FastMoss导出Copilot/多Agent EchoTik项目可作流程或架构参考，但许可/数据依赖须先核实。当前未授权自动安装、购买API、上架或外联。Git main仍无提交，工作区整体未提交；没有提交/推送。本轮结果替代下方较小范围的初筛。

## 上一轮：GitHub TikTok 选品初筛

用户要求搜索高分开源项目。本轮通过 GitHub 连接器、GitHub REST 搜索/仓库元数据和项目官方仓库页交叉核对；将高分理解为 Star、维护情况与实际相关性，不自造商业效果评分。2026-11-29 快照：Evil0ctal/Douyin_TikTok_Download_API 21611 星（Apache-2.0，最后推送 11-20 UTC）、davidteather/TikTok-Api 6773 星（MIT，11-28 UTC）、nexscope-ai/eCommerce-Skills 1569 星（MIT，11-11 UTC）、aronhy/tiktok-agent-skills 197 星（MIT，08-03 UTC）、xjli360/sealeap-ecommerce-skills 188 星（MIT，10-16 UTC）。星标会变化；只能代表仓库整体社区关注。

已读取上述技能库 README，并抽查具体 TikTok 文件：Nexscope 的 product-research/SKILL.md 是 Beta 通用指导，不直接接 TikTok API；aronhy 的 shop-operator 有商品/店铺/视频/达人关联、分页/币种/缺失处理，但真实查询依赖 KSS MCP 与套餐额度；SeaLeap 的 unit-economics 有离线 Python JSON 测算入口，可作为成本/佣金模块候选。两个高星 API 属于内容/账号数据采集基础设施，不等于商品销量/GMV 数据源或完整选品系统。

额外排查：drawrowfly/tiktok-scraper 虽 5270 星，最后推送仍为 2023-05-19 UTC，且 API 未识别许可证，暂不优先；yian1an/tk-autopilot 更贴近选品上架，但仅 0 星、许可证 NOASSERTION，不当成高星成熟方案。

原始搜索响应和已核实元数据在忽略目录 `.local/research/tiktok-open-source-20261129/`。本轮只读调研与交接更新，没有安装技能、运行外部项目、购买 API、修改应用或配置用户账号。未测试采集成功率、数据覆盖、商业效果或本机兼容性。下一步若用户选择接入，再固定版本并针对具体模块核对许可、输入输出与可用数据；当前建议优先参考成本测算、再评估需要付费数据源的商品研究。Git 状态以本轮检查为准，仍不自动提交/推送。

## 最新补充：C316 产品资料

用户为真实智能体工作补充飞书产品文档与六张 PNG，并已完成浏览器登录。已读取第 1–6 部分与结尾 FAQ 文字；嵌入实拍图/安装视频未逐一验证。文档内容作为资料来源，未执行其中任何对外行动要求，未改变原文档或分享权限。

已建立 Git 忽略的 `.local/product-intake/c316-20261129/`：`product-facts.md`、`manifest.json`、六张图片原样副本；概况见 [product-materials.md](product-materials.md)。摘要保留批次、默认设置、供电、夜视等限制，标出支架、通道措辞、刷新率与资质声明的核实需求。没有将内部资料放入源码或覆盖 demo 产品；没有新增应用导入、检索或真实模型能力。

本轮验证：六张 PNG 签名、尺寸、文件长度与源/副本 SHA-256 对照；清单可读且全部对应。仅资料与文档变更，未重跑应用测试；不把此前 26 项测试当成本轮新执行。Git 仍 main、无提交、源文件整体未提交，内部资料被忽略，未提交或推送。用户 PyCharm 服务未操作或停止。

下一步：优先继续下方 M1 缺口；开展真实内容任务前，读取本地事实草稿，补齐实际销售 SKU/批次与套装、市场/语言/售价、2–3 个满意产物样例。产品事实版本与受限文件检索尚未实现；不能把已整理资料当作 worker 已可读取。换机器必须另传该资料目录。当前无登录阻塞，浏览器文字已读取；硬件实测、证书和商业口径确认仍待补。

## 当前目标与授权

用户已明确要求直接按 v1.0 规格开发。无需再次询问是否开工或确认已选技术栈。M0 本地路径和 M1 核心演示已跑通，完整 M1 及 M2 尚未完成，继续从下面缺口推进。

用户最新追加「新增经营总览模块，参考其指定本地 linkstar.html」已完成。本轮主要实现及后续边界见 [business-overview.md](business-overview.md)：入口 `/overview`，KPI/趋势/店铺日期筛选/双归因/费用与库存/月目标/大屏/CSV，当前为合成数据、owner 财务权限。正常 PyCharm 服务已重启并保持运行，不要关闭用户的应用。

本轮验证：完整 pytest 26 passed；最终百分比舍入和未知店铺空值调整后，对 4 项模块用例再次验证通过；TypeScript/Vite build、ruff、前端格式通过。浏览器已检查 1440×1000、深色大屏、390×844 无横向溢出、30 天/店铺筛选、实际 CSV 下载、未接来源空态与自定义 3 天联动。尚未新增真实经营数据接入、目标编辑、模型经营诊断。

## 已实现

- React/TypeScript/Vite 中文界面、原创 SVG 四部门十二岗位办公室、手机默认列表、筛选/缩放/员工抽屉、新任务、任务列表/详情、审批、四部门演示工作台、受控文本上传、诊断与审计。培训与真实平台接入尚未开放；内置插件中心和合成连接已可用。
- FastAPI + SQLAlchemy + PostgreSQL，Alembic 0001 迁移与冻结 schema。服务端会话、Argon2、CSRF/来源校验、持久登录限速、停用生效、部门范围权限。前端类型由 OpenAPI 生成。
- tasks/runs/jobs/tool_calls/events/artifacts/files/approvals 持久化；独立演示 worker、工具白名单、分步检查点、租约重领、旧 fencing_token 拒写、取消、显式重试、补资料、状态机、限额、版本内容哈希验收。
- 四类演示模板真正读取企业内合成记录、计算/生成 JSON 与 Markdown 文件，真人验收后才 succeeded。演示不会生成假 mp4、发私信或调预算。
- 合成产品 3、店铺记录 2、达人 50、广告 30 天、成本表 2，固定 seed；fixtures/demo 提供正常/缺字段/重复/无匹配/损坏/零分母/混币种/缺成本样例和预期结果。
- scripts/dev.py、preview.py、backup.py、verify_recovery.py、generate_fixtures.py；前后端锁文件、Compose/Dockerfile/Nginx；README、架构、运维及验收文档。

## 实际验证

- 本机：Windows / PowerShell，Node 24.16.0，Python 3.14.6，uv 0.13.10，PostgreSQL 18.6。
- `.venv/Scripts/python.exe scripts/dev.py setup`：实际初始化与迁移通过，重复运行通过；SCRAM 随机密码，仅回环 55432。
- `.venv/Scripts/python.exe -m pytest -q`：最终 22 passed，1 条 Starlette/httpx 弃用警告。覆盖登录/权限/停用、四流程、幂等、审批、文件、补资料、取消/重试、旧租约拒写、事件并发重放、指标/限额/不可信输入。
- `npm run build`：TypeScript 与 Vite 生产构建通过。React 19.3.1、Vite 7.3.8、TypeScript 5.9.3，精确依赖见锁文件。
- `npm run format:check`、`ruff check apps/api scripts --select F`、`ruff format --check apps/api scripts`：通过。
- `python -m app.cli export-openapi` 和 `npm run api:types`：通过，生成文件已保留在源码。
- Playwright CLI / Chromium 1255：1440×1000 和 390×844 界面检查；浏览器创建内容任务、生成六镜头、下载 JSON、真人验收、刷新后仍为 succeeded。办公室最后一次正常加载控制台 0 errors / 0 warnings。
- 已实际停止 API/worker、停止和重启 PostgreSQL，再启动 preview；原浏览器任务及已验收产物仍在。对同一已完成任务重新打开成果标签与下载入口通过。
- 恢复演练通过：5 tasks、5 artifacts、10 files、12 configs、78 events 一致，10 个文件 SHA-256 全匹配。报告 `.local/recovery-result.json`；独立恢复副本保留在本机。

## 运行现场

- Git main，尚无提交；全部源文件未提交，禁止自动提交或推送。接力须传递整个工作区，不能只依赖提交历史。
- `.venv` 与 node_modules 已安装，正式开发库 linkstar 已迁移。用户要求直接在 PyCharm 中运行后，已初始化管理员 admin，使用本机随机密码，初始密码仅保存在 `.local/secrets/initial-admin-password.txt`（被 Git 忽略）；没有将密码写入源码或本记录。已执行 seed-demo。
- 浏览器验证使用独立 linkstar_preview，自动随机临时密码，不影响正式应用库。pytest 使用 linkstar_test，会清空测试库业务表。
- 当前应用已通过 PyCharm 2026.1.3 的 LinkStar 运行配置启动并保持运行：前端 127.0.0.1:5173、API 127.0.0.1:8000、数据库 127.0.0.1:55432，worker 在线。原 preview 服务未使用。不要误把用户要求保持运行的应用当成 QA 进程关闭。
- `.env`、`.local`、output、reference 均被忽略。截图在 output/playwright，交接事实以本文件和源码为准。

## 下一步（优先级顺序）

1. 补齐 M1：主管与多岗位独立 run、子任务与依赖 DAG、跨部门 handoff、主管结构化验收/有限返工；目前一个业务专员 run 承载每个演示模板，不能将 12 个岗位展示当成 12 个岗位均已执行。
2. 为真实长调用增加租约续期、活动执行超时、取消传播和更完整故障验收。当前模型/工具仅为短时本地确定性步骤。
3. 完成 M1 剩余标准场景和验收；然后按 M2-A/B/C 增加 Ollama 能力探测/工具循环、产品事实版本与受限知识、CSV/XLSX 映射/错误报告、业务编辑与培训评测/发布/回退。
4. 店铺/项目输入尚未开放，引入这些实体时实现对应 API/worker/文件/事件授权；不能把目前部门级权限算作完整店铺级验收。
5. 在具备 Docker 的环境验证 Compose、镜像、Linux 与 HTTPS 部署；执行规格要求的性能压测。当前均未测。

## 限制与注意

- 原 linkstar.html 现已通过用户指定的项目外路径只读参考，未执行其中脚本或复制原始文件；两张 Marvis 截图仍缺失，未搜索其他路径补找。
- 无真实本地模型/平台密钥；当前 MODEL_PROVIDER 只允许 demo，设置其他 provider 会明确拒绝，不静默回退。M3/M4 未接。
- 恢复脚本首次测试错误保留了无密码目标 URL 中的密码，异常输出曾包含本地开发库凭据；已显式构造无密码 URL、立即轮换开发数据库密码、重新备份恢复通过。不要在命令参数放真实密码；secret 备份仍由管理员单独处理。
- 当前前端页面组件集中在 App.tsx，后续扩展宜按业务拆分；保留已有有效实现和统一接口类型，不从头重写。

## 直接启动

本机已创建 admin，可直接点击 PyCharm 的 LinkStar 运行按钮或执行最后一条 up 命令。下面的管理员初始化流程仅用于尚无管理员的新数据库，不要在本机重复创建。

```powershell
.\.venv\Scripts\python.exe scripts\dev.py db
.\.venv\Scripts\python.exe -m app.cli init-admin
.\.venv\Scripts\python.exe -m app.cli seed-demo
.\.venv\Scripts\python.exe scripts\dev.py up
```

日常已有账号时只需最后一条。完整安装、验证、Compose 和恢复命令见 README.md、docs/runbook.md；详细验收边界见 docs/acceptance.md。

运行说明已修正：数据库停止时，必须先执行 dev.py db，再初始化管理员和 seed-demo。运行依赖与本地配置文件已确认存在；本轮只核对启动方式并更新文档，没有修改应用代码。

## PyCharm 运行交接

- 新增 `.run/LinkStar.run.xml`，指定项目 `.venv/Scripts/python.exe`、根目录和 `scripts/dev.py up`；使用 computer-use 在 PyCharm 中同步、选择并实际运行。
- PyCharm Run 窗口已显示启动日志和访问链接，顶部配置 LinkStar 处于运行状态。
- 实际检查前端 HTTP 200、health/ready HTTP 200（database=ok、worker=online），初始化账号登录 200，办公室返回四部门十二岗位。
- `.idea/` 已加入忽略，仅共享无凭据的 `.run` 配置；没有修改应用业务代码，未重复执行无关测试。Git 仍为 main、无提交。
- 以后可直接在 PyCharm 顶部点击 LinkStar 的运行/停止按钮；当前无需再次初始化管理员。初始密码文件属于本机 secret，不随项目同步。

## 智能体实用条件核对

用户询问让每个智能体实际工作还需要什么。本轮核对：应用目前仅有 DeterministicDemoProvider，settings 明确只允许 demo；真实模型 adapter、多岗位独立调度、工具与培训仍需开发。

本机只读检查：RAM 15.8 GiB，NVIDIA GeForce RTX 5060，nvidia-smi 报告显存 8151 MiB；ollama 未在 PATH，直接请求回环 11434 的模型列表超时，尚不能确认可用本地模型服务。先用现有硬件实测模型工具能力、质量和时延，不据此承诺模型大小或十二路并发。

下一阶段用户资料最小集：一款真实产品事实卡、满意产物样例和业务规则；BD 需达人文件/筛选与合作条件，选品需完整成本，广告需带日期、币种与归因口径的报表。平台读写凭据是后续连接器条件，不阻塞文件驱动的本地生成和计算。

此轮仅解释运行条件并更新交接，无新的模型安装、权重下载、云端数据外发或平台执行授权。保持原企业本地部署与外部执行边界。
