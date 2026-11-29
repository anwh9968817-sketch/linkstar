# 启动、备份与恢复

## Windows 本地开发（已实测）

在项目根目录执行 README 的安装与初始化命令。`scripts/dev.py setup` 使用开发依赖附带的 PostgreSQL 18.6 二进制，在 `127.0.0.1:55432` 运行，启用 SCRAM，生成随机开发数据库密码并写入忽略目录与本地 `.env`。不安装 Windows 系统服务，不默认暴露局域网端口。

`init-admin` 交互式设置首位负责人的账号和至少 12 位密码；没有内置账号密码。`reset-password --login 账号` 可交互式重置，同时撤销该账号已有会话。自动化可用 `--password-stdin`，禁止将密码放在命令参数中。

`seed-demo` 幂等创建四部门十二岗位、初始配置和合成资料，提交四类演示任务。任务由独立 worker 正常执行后产生审批和真实文件，seed 不伪造已完成状态。

```powershell
.\.venv\Scripts\python.exe scripts\dev.py up
```

该命令先执行 Alembic 迁移，再同时运行 API、worker 和 Vite，访问 `http://127.0.0.1:5173`。Ctrl+C 停止这三个服务，PostgreSQL 保持运行。升级前按下文停写备份；API 与 worker 必须共同重启，避免插件版本不一致。单独停止数据库：

```powershell
.\.venv\Scripts\python.exe scripts\dev.py db-stop
```

`scripts/dev.py` 是便携开发库专用辅助程序；已有其他数据库时，手动配置 `.env`，执行迁移并分别启动 API、worker、web，不运行该辅助程序。

## Compose 部署（已提供，当前机器无 Docker，未实测）

当前 Dockerfile 使用固定版本 tag；它们的拉取、镜像构建和 Linux 运行结果尚未验证。请勿将此路径标为生产部署验收通过。

```powershell
Copy-Item .env.compose.example .env.compose
docker compose --env-file .env.compose build
docker compose --env-file .env.compose run --rm --no-deps api python -m app.cli init-secrets
docker compose --env-file .env.compose up -d db
docker compose --env-file .env.compose run --rm --no-deps migration
docker compose --env-file .env.compose run --rm --no-deps api python -m app.cli init-admin
docker compose --env-file .env.compose run --rm --no-deps api python -m app.cli seed-demo
docker compose --env-file .env.compose up -d
```

生产 `.env.compose` 的 APP_BASE_URL 应为实际 HTTPS 地址。Compose 的 web 仅在宿主机回环端口 8080 暴露 HTTP，需在前方配置 HTTPS 终止代理，保持 Host/Origin 与 APP_BASE_URL 一致。API、数据库和 worker 无宿主机发布端口。PostgreSQL、文件、secrets 使用三个独立命名卷。

仅用于同机 HTTP 验证时，可在该配置里设置 APP_ENV=development、APP_BASE_URL=http://127.0.0.1:8080；不能将该 profile 暴露到局域网。生产 HTTPS 代理和真实企业部署不在本轮验证范围。

## 备份

先停止写入 API/worker。数据库、文件必须作为同一检查点备份；secret 文件另行安全备份。备份目录不能已存在，避免覆盖旧快照。

```powershell
.\.venv\Scripts\python.exe scripts\backup.py backup .local\backups\manual-001
```

生成 PostgreSQL custom dump、files.tar.gz 和不含凭据的 manifest。文件中可能包含企业资料，应保存在受控位置；实际目录默认不进 Git。`SESSION_SECRET_FILE`、`CONNECTOR_KEY_FILE` 及数据库密码需要独立保存，脚本不会将它们塞进归档或输出。

Compose 备份需使用匹配数据库版本的 pg_dump 客户端或在 db 容器执行 pg_dump，并对文件卷和 secret 卷分别按上述范围备份；当前脚本的便携路径仅在 Windows 开发环境实测。

## 恢复

先建立一个单独的空数据库，名字必须以 `_restore` 结尾，另选空文件目录。目标 URL 禁止带密码，脚本使用 PGPASSWORD（若已设置）或当前配置的数据库密码。脚本拒绝覆盖含表的目标数据库和非空文件目录。

```powershell
.\.venv\Scripts\python.exe scripts\backup.py restore .local\backups\manual-001 --target-url postgresql+psycopg://linkstar@127.0.0.1:55432/linkstar_restore --target-files .local\restore-001
```

恢复后实际文件根目录是 `.local/restore-001/files`。独立恢复 secret 后，再将 DATABASE_URL、DATA_ROOT 指向恢复副本，先检查任务、文件哈希、配置版本和授权，然后才决定切换服务。

已对合成 preview 数据库完成备份恢复演练，核对 5 项任务、5 份成果、10 个文件、12 个配置版本和 78 条事件；10 个文件 SHA-256 全部一致。该演练不包含真实企业密钥的人工安全备份或生产环境恢复。

## 诊断与接力

- `/api/v1/health/live` 检查 API 存活；`health/ready` 检查数据库、secret 与 worker 心跳。
- 设置页面显示执行服务和审计记录；当前仅 owner/admin 可查看。
- worker 崩溃后未完成作业租约到期可重领，已提交检查点和成果保留。
- 切换模型前更新 HANDOFF.md。当前所有源文件尚未提交；迁移设备时也要传递未提交文件和必要本地资料。
