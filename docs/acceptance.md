# 当前验收记录

日期：2026-11-29（Asia/Shanghai）。源码版本 0.1.0，Git main，尚无提交。

## 当前结论

M0 的 Windows 本地开发路径已跑通；M1 的核心演示闭环已跑通。完整 v1.0、完整 M1 调度及生产部署尚未验收，不宣称已部署真实智能体或已接入 TikTok。

## 实际环境

- Windows、PowerShell、Python 3.14.6、Node 24.16.0、uv 0.13.10。
- PostgreSQL 18.6（便携开发二进制）；数据库为真实 PostgreSQL。
- Python 精确依赖见 uv.lock，前端精确依赖见 package-lock.json。
- 数据模式 demo，模型模式 demo；无 Ollama 模型和平台密钥。
- 浏览器 Chrome for Testing 159 / Playwright Chromium 1255。

## 已执行验证

- `scripts/dev.py setup`：数据库初始化、SCRAM、secret、Alembic 迁移、OpenAPI 导出通过，重复执行成功。
- `python -m pytest -q`：22 项通过，1 条 Starlette/httpx 弃用警告，不影响本轮验证。
- `npm run build`：TypeScript 检查和生产构建通过。
- `npm run format:check`：前端格式通过；Python 使用 ruff 格式与 F 类检查。
- Playwright CLI：桌面 1440×1000 与手机 390×844，办公室/列表与员工抽屉检查；浏览器提交 30 秒西语内容任务、查看六镜头、下载 JSON、通过验收、刷新保留 succeeded。
- 登录后办公室浏览器控制台最后一次检查为 0 errors / 0 warnings。首次未登录的 auth/me 401 为预期；已修复首次检查出现的 favicon 404。
- API/worker 停止、PostgreSQL 停止/重启后，同一浏览器任务仍为 succeeded。
- `scripts/verify_recovery.py`：独立库恢复通过，5 tasks / 5 artifacts / 10 files / 12 configs / 78 events 一致，10 文件哈希匹配。

## 用例覆盖与限制

已覆盖 AUTH-01、成员停用与部门范围检查、TASK-01/02/03、普通步骤租约重领与旧 token 拒写、取消、事件游标并发重放、工具白名单/参数边界、调用限额、制作包无假 mp4、演示筛选不补造、草稿未发送、零分母/混币种/缺成本、重复审批/哈希变化拒绝、受控文件和恢复。

这些只证明当前演示和部门级实现。完整店铺/项目权限、真实模型注入防护、锁定字段编辑、用户文件业务导入、培训版本发布、外部平台能力与动作测试尚未实现，不应把上述近似覆盖当成对应规格全部通过。

## 剩余范围

- M1：主管与多岗位独立执行、子任务/依赖与跨部门 handoff、完整运行超时/租约续期、更多标准场景和故障恢复验收。
- M2：Ollama 真实工具循环、产品事实/知识检索、CSV/XLSX 映射及错误行处理、业务编辑/版本和培训全流程。
- 性能：未执行 50 会话、5000 任务、10000 达人的 P95 压测。
- 部署：Docker/Compose、HTTPS 生产入口、Linux 和干净机器从零安装未实测。
- 视觉：缺少原型 HTML 和两张截图，目前仅按文字规格实现。

## 测试工件

本地截图在 `output/playwright/office-desktop.png`、`office-mobile.png`、`content-artifact.png`；浏览器快照在忽略目录 `.playwright-cli/`，恢复报告在 `.local/recovery-result.json`。这些都是本机验证工件，不作为模型接力的唯一依据。

恢复脚本首次演练曾错误保留目标 URL 密码，异常输出包含本地开发凭据；已改为显式构造无密码 URL，并轮换开发数据库密码，随后重新演练成功。脚本后续不得在命令参数传递密码。
