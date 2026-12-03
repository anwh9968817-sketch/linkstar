## 产品品牌补充（2026-12-03）

自动化及其他默认产品文案已统一LinkStar，六语言同步；FAQ模板和分块示例也同步。原生审批操作仅显示名称映射为LinkStar，接口和工具ID不变。WeKnora Cloud、WeKnora CLI和WeKnora Skill属于真实外部服务/工具，名称、命令、URL和签名Header继续保留；上游许可证不变。

源码升级时应用累计品牌补丁；新增文件清单在assets/branding/weknora-added-files.json。已打开页面与局域网同事需Ctrl+F5刷新资源。此次没有创建或运行自动化、改动模型或业务数据。

## 当前网页登录方式（2026-12-03）

用户已指定新的共享账号登录方式。登录页账号栏可填写admin，也可填写原邮箱，密码以当前受限.local/secrets/weknora-admin.json为准，不复制到运维文档。admin由定制网页映射到同一原账号，数据库用户ID、邮箱、角色、知识与对话保持不变；不是切换到系统中另一个同名用户。原生API登录仍按email/password协议提交。

密码修改会使原会话失效，刷新后重新登录。短登录映射属于前端定制，升级时须保留utils/loginAccount.ts及api/auth/index.ts、Login.vue相关补丁。

## 局域网共享入口（2026-12-03）

用户明确选择同事共用现有账号。当前可访问 http://192.168.99.166:8080，允许来源192.168.99.0/24，后台同样是已有知识库与认证。原http://127.0.0.1:8080继续可用。客户端需在可达该网段的公司内网；共享账号拥有同样操作权限和会话记录。

系统Private防火墙原本关闭，本轮不修改其全局状态；独立入口scripts/weknora_lan.py绑定指定IPv4并逐连接检查来源，转发至原loopback8080。TCP转发保持请求/响应及SSE原样。LAN地址也可作为中台直连知识库API的base URL，API Key鉴权不变。

主知识库启动后，在项目根目录启动局域网入口：

```powershell
.\.venv\Scripts\python.exe scripts/weknora_lan.py --bind 192.168.99.166 --allow 192.168.99.0/24
```

本次已用无窗口后台方式启动。实际PID及范围见.local/weknora-runtime/lan-access.json，日志lan-access.log；检查8080监听确认进程。未设置开机自启，电脑休眠/关机后不可用；IP变化时需更新绑定地址。停止经核验的LAN监听进程即可撤销同事访问，原本机服务不受影响。

本机经LAN地址登录及授权读取API已通过，其他电脑首次访问仍需实测网络连通性。当前同账号使用不等于分角色多人协作；标准版迁移保持后续计划。

# WeKnora 本地知识库

2026-12-02：已完成本机部署和真实模型、飞书、LinkStar 检索联调。选用官方 [Tencent/WeKnora](https://github.com/Tencent/WeKnora) v0.9.1，固定 commit `71c32af9273482e0dad013d0e3bea2f4d719516c`。当前为 Windows 原生 Lite，单空间、本机使用；多人协作与服务器阶段另部署标准版，不能直接把本地监听改成公网。

## 入口与职责

| 入口 | 地址 / 职责 |
|---|---|
| 产品知识入口 | `http://127.0.0.1:5173/knowledge-center`，沿用 LinkStar 登录；管理入口、部门查询、只读 API 密钥 |
| WeKnora 管理 | `http://127.0.0.1:8080`，文档、数据源、手工 Markdown、AI Wiki 管理 |
| 原有规范草稿 | `http://127.0.0.1:5173/knowledge-legacy`，保留已有 `product.v1` 参数表和说明/QA，不自动迁移发布 |
| LinkStar API | `http://127.0.0.1:8000/api/v1` |

WeKnora 本机管理账号邮箱为 `admin@linkstar.local`，当前密码在受限文件 `.local/secrets/weknora-admin.json` 的 `password` 字段。不要把该文件、密码或管理令牌发给工作台调用方。WeKnora 和 LinkStar 是两个登录系统，当前没有单点登录。

飞书继续维护原文。系统只同步选定来源；修改时打开飞书原链接，完成编辑后手动同步。没有扩大飞书写权限，也没有调用 Aily。

## 统一助手入口（2026-12-03）

管理端左侧「新对话」现在直接进入全页助手工作台，可进行知识问答、资料整理，并使用已有管理工具创建、编辑和分类文档。输入框保留模型、引用与权限选择；需要修改时按当前权限请求确认。原快速问答/智能推理选择与重复的侧栏星形、悬浮助手按钮从此入口移除。其他页面的助手操作也进入同一个工作台。

工作台右上角文件夹「生成的文件」汇总各会话生成的文档、表格、图片等文件，以抽屉提供分类、搜索、预览和下载；左侧不再有独立产物菜单。普通文本回复和知识库文档不自动成为文件附件。工作台右上角「历史对话」查看原助手记录；左侧原有普通对话及其阅读路径保留。点击新对话只是开启空白视图，不删除记录，也不会自动继续旧任务。此整合不改变模型额度、工具权限、飞书授权或 LinkStar 查询接口。助手设置中的旧入口位置与悬浮/停靠布局选项已移除，当前统一从新对话进入。左侧智能体模块已收起，专用助手配置在账号→全部设置→助手配置→高级配置→管理专用助手，内置模板默认折叠；原路由和配置继续保留。

## 设置导航（2026-12-03）

全部设置常用区为账号与外观、助手配置、模型服务、系统对接。火山模型和默认模型在模型服务；原生API设置在系统对接。高级设置默认收起，里面按用途保留空间成员、记忆管理、消息管理、凭据与密钥、文档与存储、工具运行、其他模型服务、更多接入方式等原配置。成员看到的页面继续受原角色和部署能力约束。

旧设置section链接仍可用，直接进入高级页面时会自动展开相应分组。没有删除密钥、禁用引擎或改动模型参数。关于在导航最后。飞书同步依然进入知识库的数据源设置；LinkStar只读部门查询密钥仍在LinkStar产品知识入口管理。

## 日常工作流

1. 在 WeKnora 的 `01 飞书原始资料（待整理）` 中查看已同步原文和预览。数据源仅选择了现有 C316 节点，没有抓取整个企业文档。新增来源时明确选择文档，再执行同步并检查结果。
2. 在 `02 产品知识整理（待审核）` 中创建或编辑规范文档。Markdown 表格可承载简单参数，章节承载使用方法、QA、批次限制与依据。原有 C316 规范稿已复制为未索引的手工草稿。
3. 待审核库开启 AI Wiki，配置中文整理规则、引用、未知项和冲突提示。手工文档保存为可索引状态时会触发整理。WeKnora API 的 `status=publish` 只表示该库内建立索引；放在待审核库不表示业务事实获批，也不会进入 LinkStar 查询。
4. 核对原文、参数条件、适用批次和引用后，手工将批准内容创建/复制到相应 `正式知识 · 内容 / 达人BD / 选品 / 广告` 知识库。每部门一个库，允许多个部门使用时维护对应副本。当前没有跨库一键发布、不可变快照或自动来源撤权联动。
5. LinkStar 工作台查询对应正式库。需要撤下时，在 WeKnora 将正式文档停用或移出；后续查询不再读它。飞书修改、停用或失去权限后，需要同步检查并人工撤下/更新正式副本；原文变化不会自动撤回已复制的正式文档。

2026-12-03 用户通过助手自行测试后，四个正式部门库当前各有1篇 C316 文档；是否符合业务事实仍需用户核对。已保留一个“C316 整理验证（待审核，不供业务查询）”索引副本，成功生成 6 个 AI Wiki 页面；原草稿仍保留。AI 页面内容必须人工核对。

## 模型与查询契约

- 聊天/整理：火山北京区域 `doubao-seed-2-1-lite-260915`。
- 向量：用户已提供并验证的 `doubao-embedding-vision-251215`，2048 维；火山多模态 embeddings 接口支持本次文本索引。图片理解、视频及所有附件格式未全面验收。
- 本轮不配置第三个 Rerank 模型，检索显式关闭 rerank。聊天、向量模型均在 WeKnora debug 接口实际验证成功，索引及非空检索也成功。
- LinkStar 返回证据片段，不在该接口里生成自由问答答案。既有 `/external/products/{product_key}` 仍为旧规范版本接口，不会自动返回 WeKnora Wiki 或与新接口合并。

应用内：`POST /api/v1/knowledge/weknora/search`，登录 Cookie + CSRF，按当前账号部门权限校验。

其他系统：在产品知识入口创建 LinkStar 只读 API 密钥，由调用方服务端保存，通过以下接口调用：

```http
POST /api/v1/knowledge/external/weknora/search
Authorization: Bearer YOUR_KNOWLEDGE_API_KEY
Content-Type: application/json

{"query":"C316 的供电方式和限制","department":"content"}
```

响应示意（文档、片段 ID 均为示意）：

```json
{
  "provider": "weknora",
  "department": "content",
  "query": "C316 的供电方式和限制",
  "items": [{
    "knowledge_base_id": "formal-content-kb",
    "knowledge_id": "document-id",
    "chunk_id": "chunk-id",
    "title": "C316 使用说明",
    "text": "经审核的原文片段……",
    "score": 0.8
  }]
}
```

最多返回 5 个片段，每片段最多 10000 字符。分数为检索分，不表示事实置信度。无匹配返回 `items: []`；上游失败返回 503，不伪装为空结果。调用方不能传知识库 ID 来扩大范围。模型 Key、WeKnora 管理 Token 和原生 API Key 均不返回浏览器。

LinkStar 服务端配置 `.local/secrets/weknora.json` 绑定组织、WeKnora 地址、原生只读检索 Key 和四部门正式库白名单。原生 Key 仅有 `retrieve`，只允许四个正式库；实际访问原始/工作库均返回 403。外部 LinkStar Key 继续校验部门、到期、撤销和创建者有效性。API 不赋予 WeKnora 管理权限。

## 启动与数据

在项目根目录开两个 PowerShell 终端：

```powershell
# 终端 1：既有 LinkStar / PostgreSQL / worker
.\.venv\Scripts\python.exe scripts/dev.py up

# 终端 2：已构建的 WeKnora Lite
.\.venv\Scripts\python.exe scripts/weknora.py run
```

`scripts/weknora.py status` 检查健康状态，`prepare` 初始化独立运行目录；已经存在的 AES/JWT Secret 不会重置。需要首次配置时运行 `scripts/configure_weknora.py`，它读取已有服务端凭据、创建知识库与选定飞书数据源，不自动发起全库同步或审核发布。当前已配置，无需反复执行。

| 路径 | 用途 |
|---|---|
| `E:\linkstar\weknora` | 固定官方版本源码、前端 dist；无 Git 元数据 |
| `.local/weknora-runtime/WeKnora-lite.exe` | 原生后端 |
| `.local/weknora-runtime/.env.lite` | 独立 AES/JWT 密钥和仅 loopback 运行配置 |
| `.local/weknora-runtime/data` | SQLite 数据库、上传文件与解析资源 |
| `.local/weknora-runtime/bootstrap-state.json` | 初始化资源 ID，不替代数据库 |
| `.local/secrets/weknora.json` | LinkStar 服务端连接及正式库白名单 |
| `.local/secrets/weknora-admin.json` | 独立管理账号密码 |
| `.local/weknora-runtime/service.log` | 私有日志，诊断时脱敏后读取，不上传完整日志 |

这些目录均被 Git/Docker 忽略，凭据文件和运行目录限制为当前 Windows 用户与 SYSTEM。数据库内的加密凭据依赖 `.env.lite` 中的 AES 密钥；迁移必须同时安全转移数据和该密钥，不能重新生成后覆盖。备份时先停止 WeKnora，确认 8080 不再监听，再复制 data、.env.lite、bootstrap-state 及连接/管理员凭据到受限目录；恢复需在单独端口验证，不能覆盖现有数据。

## 本机编译与限制

本机无 Docker，WSL/VirtualMachinePlatform 未启用。本次没有修改 Windows 功能或要求重启。使用官方源码归档，SHA256 `61dd6f681c914d82315c253d0aa8100a93a3d52d73f880c52e5afdffc3b282ab`；来源记录在 `.local/weknora-tools/source-provenance.json`。

便携工具均在 `.local/weknora-tools`，不修改系统 PATH：Go 1.26.11（官方 go.dev，Windows amd64 ZIP SHA256 `71ae086f0137e665f855a811cc119152b6a783e0bbc1b906e709f46d80141eb0`），Winlibs GCC 16.2.0 / UCRT / MinGW-w64 14 r3（官方 brechtsanders/winlibs_mingw release，ZIP SHA256 `3c69305081e4a647144339a936244fcf7d3d9e558319e1ad7be2cd2886d4b6a1`）。Go mod 使用 goproxy.cn，保留 Go checksum 校验。

重新编译后端使用 `scripts/build-weknora.ps1`；它启用 CGO / sqlite_fts5，将上游锁定的 go-sqlite3 v1.14.24 头文件复制到本地 include，供 sqlite-vec 编译，不修改依赖源码。重新构建前端在 `E:\linkstar\weknora\frontend` 使用本项目 `.local\tools\npm.cmd ci --no-audit --no-fund` 和 `npm.cmd run build`，然后运行启动脚本。编译完成不等同于升级验证，换版本必须重新核对迁移和接口。

设置 `DUCKDB_SKIP_EXTENSION_LOAD=1`，避免启动时下载可选 DuckDB spatial/excel 扩展阻塞。XLS/XLSX 导入未验证，可能需要后续启用对应扩展。当前飞书 Markdown、文本索引、AI Wiki 和 API 检索已验证；无 Docker/服务器部署、多人权限、SSO、办公室自动任务注入或全格式验收。前端存在上游构建 chunk 大小提示；未声称上游全量测试或前端类型检查通过。

第一次 Git clone 网络停滞的残留保留在 `E:\linkstar\weknora-incomplete-clone-20261202` 和 `.local/weknora-tools/failed-clone`，随后改用固定 commit 源码归档，未把残留当作有效版本。

## 2026-12-03 界面与收尾验证

知识入口现采用侧栏五页，总览提供知识阶段导航；资料来源/整理页提供操作说明与独立管理入口，查询页按部门检索，API页单独创建/撤销密钥。切页保留查询输入。原生WeKnora管理端继续独立登录，未做内嵌或单点登录。69项后端测试、前端构建、连续登录后查询及备份SQLite完整性检查通过；正式库仍为空，尚未执行完整备份恢复演练。

浏览器品牌：frontend/index.html与public/linkstar-brand.png已应用用户品牌，当前dist同步更新。标签名称为「LinkStar 联星出海 · 知识库」。品牌原图归档于LinkStar项目assets/branding/linkstar-brand.png，升级替换源码时需重新应用标题与图标，保留上游许可证和版权说明。

完整页面品牌定制：登录页与侧栏使用LinkStarBrand.vue，主题覆盖linkstar-brand.css，欢迎及默认助手文案同步。应用assets/branding/weknora-brand.patch并将原图放入public/linkstar-brand.png，再执行frontend的npm run build。补丁基于当前固定版本，升级前核对冲突；不包含密钥。备份位于.local/backups/weknora-brand-20261203/source。

退出登录：本地定制已解除Lite隐藏退出项的限制。点击左下角头像/账号，在菜单最底部点击「退出」；已实际验证回到登录页。此项包含在品牌补丁内，仍复用原生注销流程。

界面精简已纳入本地补丁：登录页移除官网/GitHub，账号菜单移除帮助文档/GitHub推广入口，保留实际系统操作与语言切换。
