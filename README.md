# LinkStar AI Office

企业本地部署的 AI 虚拟办公室，面向跨境电商团队，连接内容、达人 BD、选品与广告四部门十二岗位。

当前交付：M0 本地开发基础及 M1 核心演示闭环。可以登录、查看 SVG 办公室/岗位列表、提交持久任务、补充输入、重试/取消、验收成果并下载真实 JSON/Markdown 文件。全部使用明确标识的演示模型和合成数据。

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

已提供 [Compose 配置](compose.yaml)、固定 tag Dockerfile 和 Nginx 代理。当前机器没有 Docker，因此容器构建和生产 HTTPS 尚未实测。[运维手册](docs/runbook.md) 记录初始化、备份、恢复与诊断命令。

## 跨模型接力

统一规则：[AGENTS.md](AGENTS.md)。项目需求：[PROJECT.md](docs/PROJECT.md)。最新现场：[HANDOFF.md](docs/HANDOFF.md)。重要决策：[DECISIONS.md](docs/DECISIONS.md)。完整规格：[development-spec.md](docs/development-spec.md)。架构：[architecture.md](docs/architecture.md)。

切换 Codex、Claude、Gemini 或新对话时，传递同一份项目与必要的未提交改动，然后发送：

```text
请先阅读 AGENTS.md、docs/PROJECT.md、docs/HANDOFF.md 和 docs/DECISIONS.md，核对源码、Git 状态和已有验证结果，继续下一未完成阶段。不要从头重写，不要假设你读过此前聊天。每完成一个有意义的步骤和结束本轮前，更新交接记录。
```

`docs/progress.md` 只链接最新交接记录，避免进度分叉。当前分支 main 尚无提交；迁移设备时不能只复制提交历史。原型 HTML 和两张截图尚未提供在项目内。

用户已补充的真实产品资料入口见 [产品资料准备](docs/product-materials.md)。内部图片与事实草稿在被忽略的本地目录中，尚未接入应用检索；迁移时需单独传递。

## 插件中心

访问 `/plugins` 选择和启停业务策略/数据连接，新任务可选择方法与参数。当前五种策略覆盖四个部门，选品含贡献利润和目标利润/广告成本上限两种方法；数据连接仍只有本地合成资料。任务固定使用的版本和参数。插件接入约定、扩展步骤及未开放能力见 [插件架构](docs/plugins.md)。
