## GitHub交付完成：2026-12-03

已按用户要求推送到 https://github.com/anwh9968817-sketch/linkstar 的 main 分支。功能提交 fe563dbab7061a70a00469df57dca0c0b010844d，父提交 bc4c4aee908da70ffd0f4989f9a5474025398e2d，通过已连接GitHub接口上传并以expected_sha校验更新，force=false，保留原有提交历史。上传前校验新树中全部136个文件的Git blob SHA与本地最终快照一致，main回读指向上述功能提交；本次功能交付57个变更文件（41新增、16更新）。随后以独立文档提交保存本回执。

交付包括项目源码、知识库集成、累计WeKnora定制补丁与品牌资源、局域网访问脚本、部署与恢复说明、上游许可证。未上传.local、实际.env、账号密码、API密钥、数据库、日志及依赖；公开仓库内只保留不含凭据的配置示例。源码已交付不代表运行数据已备份，业务知识库数据继续保留本机。

推送方式不依赖本机GitHub Token，E:\\linkstar\\linkstar-main仍是无.git的本地解压副本；不要将其误认作可直接git pull/push的克隆。后续正常Git开发需从该仓库新克隆并配置Git凭据，核对本地差异后迁移；当前运行目录与服务不受本次上传影响。私有快照与回执位于.local/github-publish-20261203。

## GitHub交付准备：2026-12-03

用户明确要求推送今天的项目。已确认目标为已有公开仓库anwh9968817-sketch/linkstar，远端main基线bc4c4aee908da70ffd0f4989f9a5474025398e2d。本地E盘项目仍是无.git解压副本，Codex默认目录的空Git仓库也没有remote，不能虚构已接回本地Git历史。直连Git网络被重置且系统没有GitHub Git凭据，采用已连接GitHub接口构建以现有main为父的提交，并通过expected_sha校验更新，禁止强推和丢弃历史。

交付包含主项目源码、WeKnora累计70文件定制补丁、品牌PNG/HTML、新增文件清单与上游LICENSE/THIRD_PARTY_NOTICES、局域网入口及部署/接力说明，不重复上传整份上游仓库。新增docs/delivery-20261203.md与assets/branding/README.md，更新README入口和忽略规则。补丁在原始备份组成的隔离目录执行git apply --check --ignore-space-change通过；3项LAN转发测试通过；Ruff对相关4脚本通过（整理了两个脚本的import顺序，无业务逻辑变更）。沿用今天已通过的前端构建与52项相关测试，不再次调用付费模型。

待上传候选文件已按Git忽略规则枚举，.local/.env/数据库/日志/依赖不在候选中，并对本机已知密钥/密码与凭据模式做内存扫描，未发现命中。上传前还会重新对最终快照验证。快照、检查临时文件仅在.local/github-publish-20261203，不向用户索取Token或打印密码。最终推送结果需回读main与变更文件校验，以本段之后的回执为准；未将上传源码等同于已备份运行数据。

## 当前有效现场：自动化与其他产品文案统一为LinkStar

2026-12-03，用户截图指出自动化仍称WeKnora助手，要求将系统包装为LinkStar。本轮检查并修正默认产品文案，不改用户内容、权限、模型、密钥、任务与API标识，也未修改或重编译Go服务。

实际修改：6种语言的agent/datasource/knowledge/settings语言包共24文件、214条产品文案，将自身产品品牌改为LinkStar；包括自动化说明/新建卡片/编辑器说明、助手引导、知识库入口、目录访问提示及高级运行环境说明。仅处理字符串值，翻译键和实现标识不改；保护URL、代码片段及WeKnora Cloud、WeKnora CLI、WeKnora Skill真实外部服务/工具名称，X-WeKnora-Signature、WEKNORA_等实际协议字段保留。原有版权和许可证未改，不能把真实第三方服务包装为已自建服务。

其他可见遗漏：FAQEntryManager.vue下载模板的示例问答改为LinkStar；chunkingSamples.ts标题与产品介绍改LinkStar，源码克隆示例中的真实WeKnora仓库地址及cd目录保留；ToolApprovalCard.vue仅把原生操作的展示服务名映射为LinkStar，isOperation仍按服务端WeKnora标识判断，审批接口和事件参数不改。已检索Vue其余命中主要为实现名称/注释/第三方工具，未进行全局字符串替换。

验证：新增i18n/productBrand.test.ts校验六语言自动化关键说明全部使用LinkStar，并验证第三方云服务名、签名Header与环境变量前缀保留。连同localeKeyAudit（全部语言键一致、运行时键齐备、翻译消息编译）、automationInteractions、automationEditorLifecycle、ToolApprovalCard.description共52项通过。Vite build33.93秒通过（6981模块），保留上游chunk提示。未跑不相关后端测试或付费模型任务。

实际浏览器刷新后进入自动化，列表说明显示让LinkStar助手按计划执行，空卡片显示也可以直接让LinkStar助手创建；打开新建→手动配置，基本信息说明显示任务由LinkStar助手执行，随后关闭编辑器，最终截图确认自动化页面全为新文案。未填写、保存或运行自动化任务。原6个知识库、同账号登录与局域网入口未变。

备份.local/backups/weknora-brand-sweep-20261203/source；语言包变更清单.local/weknora-runtime/brand-sweep-20261203.json。累计原始备份和assets/branding/weknora-brand.patch已重新生成。新增assets/branding/weknora-added-files.json列出7个新增前端文件，之后再生成patch要合并该清单，不能只扫描原始备份。主项目及WeKnora无.git，未提交或推送。

后续用户/同事Ctrl+F5刷新即可。不要为去品牌而重命名CLI命令、Docker镜像、存储键、API Header、工具ID、数据库资源或删除上游LICENSE；这些会破坏兼容性或错误标识第三方服务。本次是前端产品展示品牌，未改变模型系统提示的后台产品知识、已有聊天内容或上游错误原文。

## 最新远端访问指导：同事使用v2rayN

2026-12-03，用户确认同事代理软件为v2rayN。截图172.18.0.1属于singbox_tun，非真实WLAN地址。本轮仅提供同事端指导，没有改本机代理或扩大LAN允许网段。建议先临时关闭TUN并清除系统代理测试，若可访问再在当前路由方案加入目标192.168.99.166/32、端口8080、出站direct的优先规则，保存启用并重启TUN；也可用内置绕过局域网方案。核对了v2rayN官方Wiki的系统代理/路由说明与自定义规则说明，不用Clash语法。若关代理后仍不能访问，需先查真实WLAN网段、路由/AP隔离，不将虚拟172.18网段加入服务器白名单。用户此前仅问代理如何接入，未授权登录同事电脑，未操作其配置。

## 当前有效现场：新密码生效，网页支持admin短账号登录

2026-12-03，用户要求修改现有知识库密码并追加登录账号改为admin。密码已经通过原生auth/change-password接口修改成功，当前凭据保存在受限.local/secrets/weknora-admin.json（不在文档写密码），新增login_account=admin字段，保留实际email与原username字段。旧密码登录401、旧session401，新密码经LAN登录与授权读取知识库200。首次修改后同秒新token读接口401，之后重新登录200；未扩大范围调查或改认证算法。

账号实现：当前后端只接受邮箱，SQLite只读检查还发现另有一个username=admin的用户。为保持当前账号ID、邮箱、角色、全部知识库和会话以及其他账号不变，采用网页登录短账号映射，不重命名/合并数据库用户，也不修改其他admin账号。frontend/src/utils/loginAccount.ts将admin（忽略大小写及首尾空白）映射为当前品牌域的同名邮箱；其他完整邮箱继续按原值登录，未知短名不映射。映射在原生前端api/auth/index.ts的login提交处执行；后端仍核验原邮箱与新密码，API直接登录仍传原email，不新增认证绕过。

Login.vue登录框改为账号/请输入admin或邮箱，autocomplete=username，admin跳过邮箱格式检查，其余保留原验证。注册邮箱验证不变。原sidebar个人名称仍是原username，这与本次短登录名不是同一字段；不要后续为了显示统一去重命名同名他人账号。

验证：utils/loginAccount.test.ts两项（别名正确对应原账号、原邮箱/未知短名不被重映射）与Login.mobile.test.mjs两项共4项通过；Vite build34.45秒通过、6981模块，上游chunk提示仍在。实际浏览器刷新/login显示账号输入框，用admin和新密码点击登录，最终进入/platform/knowledge-bases，原6个知识库与对话历史可见，四正式库各1篇仍保留。未执行模型请求或修改业务知识。

修改前前端备份.local/backups/weknora-login-account-20261203/source；累计原始备份与assets/branding/weknora-brand.patch已更新。再次生成补丁时需包括6个新增文件：LinkStarBrand.vue、linkstar-brand.css、config/settingsNavigation.ts及.test.ts、utils/loginAccount.ts及.test.ts（完整路径见patch）。未修改或重编译Go后端、未操作用户表；之前探索的后端用户名登录方案未实施。无Git提交/推送。

局域网入口继续运行192.168.99.166:8080，原localhost服务未重启。用户和同事须刷新登录页后用短账号admin及用户指定新密码登录；原邮箱依旧有效。关于LAN入口、无开机自启与同账号权限共享，见下方交接。

## 最新账号维护进行中：密码已修改，继续更改登录名

2026-12-03，用户明确要求修改已有知识库账号密码，已通过原生auth/change-password接口成功修改，并更新.local/secrets/weknora-admin.json；新密码经LAN地址登录和授权读取知识库均200，旧密码登录401，旧会话401。具体密码不写入项目文档。首次紧接修改后的同秒登录返回token但接口401，稍后重新登录验证200，未据此更改认证逻辑。随后用户追加要求登录账号改为admin，当前正在处理用户名登录支持及原账号更名，尚未声称完成。不要重新生成账号或覆盖知识数据。

## 当前有效现场：知识库已开放指定局域网，同事共用现有账号

2026-12-03，用户明确授权操作局域网接入，并指定同事使用现有账号密码。本轮遵照该选择，未创建账号、重置密码或更改账号权限。之前「同事必须独立账号」的建议不作为本轮阻塞。后台管理、模型调用与会话数据仍为同一账号范围。

实际入口 http://192.168.99.166:8080，限定来源192.168.99.0/24。原127.0.0.1:8080（WeKnora进程PID32564）保持不变、未重启；未开放8000/5173/数据库或公网路由。已发现Windows Private防火墙原本Enabled=false，未擅自更改总开关或其他程序规则。为确保限制实际生效，采用仅绑定LAN IPv4且逐连接检查来源网段的独立TCP入口，而非把原服务改为0.0.0.0。

实现scripts/weknora_lan.py：仅允许显式RFC1918 IPv4网段，绑定地址必须在该网段内；校验对端IP后才连接固定loopback8080，双向直接转发，不缓冲SSE/下载/上传；后端认证不变；后端离线返回503。禁止网段外连接的逻辑独立于系统防火墙。未添加自动启动任务或修改DHCP/休眠。

已用项目venv的Python后台无窗口启动；启动父PID26800，实际监听子PID6460（venv launcher派生，不能仅凭父PID判断状态）。当前配置/实际PID记录.local/weknora-runtime/lan-access.json，日志lan-access.log，不含请求内容或令牌。后续检查先从Get-NetTCPConnection 8080与state回读实际进程，避免对陈旧PID操作。

验证：Ruff format/check通过；scripts.test_weknora_lan三项unittest通过（网段外连接不触及后端、请求头正文及401原样转发、流数据在连接结束前可读）。HTTPX禁用代理实际GET局域网/login 200、前端资源200；未登录读知识库401；使用已有本地凭据经LAN地址POST登录200，随后Bearer读取知识库200。未输出或写入明文密码/token，未运行收费模型或写知识。loopback/login同样200；Get-NetTCPConnection显示127与192地址各有独立监听，无0.0.0.0。

浏览器验收未完整完成：IAB创建LAN/login页后，在库存中能看到该页标题与地址，但绑定/读取AX连续超时，未在浏览器填写凭据；后续改用原生API成功验证登录与知识库读取。不能声称已在另一台电脑或浏览器完整登录；同事首次打开后仍需实测其网段、路由/AP隔离或浏览器代理影响。当前已具备本机经LAN地址的连通/认证验证。

重启方式（主知识库须已运行）：在项目根目录执行 .\.venv\Scripts\python.exe scripts/weknora_lan.py --bind 192.168.99.166 --allow 192.168.99.0/24 。本轮后台方式使用subprocess.CREATE_NO_WINDOW，复启时同样保持隐藏窗口。电脑关机/休眠不可用；未设置开机自启。IP由当前网卡获取，变更后需改绑定地址，不能按旧IP继续监听。未来正式多人部署/标准版迁移仍是独立事项，不把共享账号临时入口称为分角色多人协作验收。

主项目无.git，未提交推送。后续如用户要求撤销，核验并停止此LAN监听进程即可，保留原loopback服务与数据；不需回滚模型、前端或数据库。

## 最新只读核对：知识库局域网使用

2026-12-03，用户询问同事如何在局域网使用。只读检查：8080实际仅监听127.0.0.1；以太网当前IPv4为192.168.99.166、网关192.168.99.1，网络为Private。scripts/weknora.py初始化把runtime/config/config.yaml host改为127.0.0.1，.env.lite的SERVER_HOST也为127.0.0.1；环境变量可覆盖配置。开放局域网需调整实际监听配置、重启8080并核对仅Private/Domain+LocalSubnet的Windows防火墙规则，再从另一电脑验证，未来地址http://192.168.99.166:8080（当前尚未开放，IP需固定或保留租约）。只需知识库8080，不需对同事开放LinkStar开发服务或数据库。电脑休眠/关机时服务不可用。

当前为Lite本机版，organizations能力明确关闭，多人账号和共享权限未在本次验收；团队使用前须验证独立登录、角色与知识库范围，不给同事共用管理账号。原项目约定正式多人部署采用标准版，保留数据、AES/JWT密钥和既有定制前端。此次用户只询问方式，没有修改监听、防火墙、认证、账户或重启服务。

接入职责补正：用户前面已澄清中台应直接调用独立知识库系统API，原生8080 /api/v1/knowledge-search + X-API-Key才是该场景；下方早先将8000 LinkStar转发接口作为推荐接入的说明是旧误解，不沿用。已有LinkStar桥接实现保留，不擅自删除。

## 最新只读核对：API空间完全访问

2026-12-03，核对原生TenantAPIKeyScope、APIKeyGate与集成文案：空间完全访问覆盖空间级能力授权并忽略细粒度能力及知识库范围，权限更广；平台专属或不开放给API Key的接口仍受门控。中台只检索时建议能力授权+retrieve+明确正式库范围。未创建/编辑Key或扩大权限。

## 最新只读核对：中台调用知识库需要提供的资料

2026-12-03，用户询问中台接入资料。本轮核对apps/api/app/weknora.py、knowledge_api.py与KnowledgeApiPanel.tsx，未创建密钥或提交查询。现有推荐接口POST /api/v1/knowledge/external/weknora/search，Bearer使用LinkStar专用lkb_只读Key，JSON为query(2–200字符)、department(content/bd/selection/ads)。服务端按Key部门与固定正式库映射限制范围，最多5个证据片段，含knowledge_base_id/knowledge_id/chunk_id/title/text/score，不直接生成答案或返回product.v1参数表/飞书原链接。密钥从LinkStar产品知识中心API页创建，区别于8080原生API集成配置；不把飞书/火山/管理密钥交调用方。127.0.0.1仅同机可用，异机/服务器接入需另行部署可达HTTPS地址，未调整监听或公网暴露。本轮仅解释契约，不修改配置和业务数据。

## 当前有效现场：全部设置收敛为常用四类与高级设置

2026-12-03，用户批准上一轮全部设置精简建议。本轮已完成本机原生前端调整并构建，不涉及后端、模型参数、密钥、权限值或业务文档。当前运行8080继续使用原进程，不需重启；主项目与上游无.git，未提交推送。

- 常用导航分为账号与外观（常规设置、用户信息）、助手配置、模型服务（模型管理、默认配置）、系统对接（API集成）。成员无API权限时不会额外创建入口；保持原角色/部署过滤。
- 高级设置默认折叠，内部分组为空间与成员、记忆管理、消息管理、凭据与密钥、文档与存储、工具运行、其他模型服务、更多接入方式，以及具备原平台权限时的系统管理。记忆等分组下的实际配置页各自保留原权限，不因合并导航扩大可见范围。
- Ollama/WeKnora Cloud、IM/嵌入/MCP Server/CLI/Chrome/Claw在相应高级分组保留。关于位于导航最后。飞书同步仍在知识库→数据源，未把IM集成当成文档同步，也未迁移LinkStar只读密钥到原生API设置。
- 新增src/config/settingsNavigation.ts，输入仅为Settings.vue已经过滤的navItems；分组只重排现有目的地。Settings.vue渲染可折叠高级区与嵌套分组，子菜单按真实section同步URL；直接链接/账号快捷入口自动展开对应高级组与子项，关闭设置重置折叠状态。原section路径和关闭返回行为保留。
- 新增src/config/settingsNavigation.test.ts验证四个常用分类、全部目的地恰好保留一次、被角色/部署过滤的页面不重新出现。更新views/settings/settingsNavigation.test.ts，校验API在常用区、其他集成仍可访问及原关闭行为。与settingsAccess、settingsRoute和AssistantSettings测试合计21项全部通过。Vite build通过（33.97秒、6980模块），原上游chunk提示保留；未跑不相关后端或全量类型检查。
- 实际浏览器从账号菜单打开全部设置，确认常用四类、高级折叠和关于；展开记忆管理，点击我的记忆/长期记忆URL及正文均正确；打开文档与存储→解析引擎，刷新后高级区和子项自动展开；默认配置页正常，随后回常规设置并收起高级区。最终保留该设置页面，未操作任何表单开关或保存。
- 原文件修改前备份.local/backups/weknora-settings-simplify-20261203/source。累计原始备份.local/backups/weknora-brand-20261203/source与assets/branding/weknora-brand.patch已更新。注意再生成累计patch时除原备份文件外，必须包含4个新增文件：LinkStarBrand.vue、linkstar-brand.css、config/settingsNavigation.ts及config/settingsNavigation.test.ts（前两个完整src路径见patch）。

后续：用户Ctrl+F5刷新即可。无需为本次导航变更触发同步、发消息、生成资料、修改权限或再跑收费模型请求。若继续精简应先判断是否只是隐藏入口；保留有用能力与既有用户配置，不清理数据库。

## 最新只读评估：全部设置精简建议

2026-12-03，用户询问全部设置还能否精简。本轮只读检查Settings.vue导航、toolbox.ts与integrations.ts，不修改界面或配置。建议常用设置合并为账号与外观、助手配置、模型服务、系统对接；成员/空间、记忆、凭据、解析/向量/存储/沙箱和网络搜索放高级配置，Ollama/WeKnora Cloud及CLI/Chrome/Claw等当前非主流程入口收起，版本放底部。保留API接入入口，注意WeKnora发布集成/API与LinkStar只读部门检索密钥是不同边界。飞书文档同步仍在知识库→数据源，IM集成用于消息渠道，不替代文档同步。若用户后续批准再实施，保留既有路由、配置与角色门控，不禁用底层引擎或删密钥。

## 当前有效现场：智能体入口与助手设置已精简

2026-12-03，用户在评估后明确「帮我精简」，已完成此前建议的界面收敛。主菜单现在只有新对话、知识库、自动化、工具箱；stores/menu.ts移除agents菜单项，原/agents路径、后端内置配置、旧会话均保留。没有删除或禁用内置代理、模型或工具，也未修改权限值。

设置入口：账号→全部设置→助手配置→高级配置（默认折叠）→管理专用助手。Settings.vue重命名现有assistant导航为助手配置；AssistantSettings.vue保留个人权限、助手名称、空间权限上限，去掉已被统一工作台取代的entry/layout选择器，新增受agents部署能力和contributor角色门控的高级管理按钮。按钮跳转agentList后关闭设置；没有新增角色授权。页面说明已改为名称、操作权限和专用助手，避免仍描述失效的入口偏好。

AgentList.vue作为高级配置页标题改为专用助手，增加返回新对话按钮；内置四模板默认折叠。输入搜索时自动展示匹配卡片，清空搜索恢复默认折叠。保留原新增/编辑/分享及后台配置，不代用户创建助手、执行分类或付费生成。

源码范围E:/linkstar/weknora/frontend/src/{stores/menu.ts,views/settings/Settings.vue,views/settings/AssistantSettings.vue,views/agent/AgentList.vue}；AssistantSettings.test.ts测试桩补路由/UI/能力依赖以继续验证原保存与跨身份保护。修改前备份.local/backups/weknora-agent-simplify-20261203/source，累计原始备份和assets/branding/weknora-brand.patch已更新。主项目/上游无.git，未提交或推送。

验证：AgentList.test.ts、AgentList.pageContext.test.ts、settingsNavigation.test.ts、settingsAccess.test.ts共22项通过；AssistantSettings.test.ts另5项通过（共27项）。上游测试fixture仍有expose重复调用告警。Vite首次构建34.06秒通过，保留chunk大小警告；最后仅补页面用途说明后的Vite构建也通过（34.09秒）。未做额外全量类型检查或不相关后端测试。

浏览器实测：刷新新对话确认左侧无产物/智能体；账号→全部设置→助手配置看到权限/名称/上限，旧入口位置和布局选择不存在；展开高级配置进入专用助手页，内置4项处于collapsed，点击返回新对话成功。未触碰权限radio或名称输入，不因读取当前自动执行上限而将其恢复旧值。最终保留新对话。后续用户如需表格分析或新建专用助手，自行从高级入口打开；不要把本次隐藏描述为能力删除。

## 最新只读评估：智能体页面是否必要

2026-12-03，用户询问智能体页面四项能力是否有冗余。只读核对本地config/builtin_agents.yaml与internal/types/custom_agent.go：快速问答是RAG问答预设；智能推理是ReAct工具预设；维基问答专查系统Wiki；数据分析师面向CSV/Excel统计。内置管理助手有独立操作授权，普通预设不能直接替代。建议当前主流程以新对话助手为主，重复入口隐藏，表格分析按需再开放，自定义智能体配置转高级设置。此为建议，用户未要求本轮删改，未改配置、入口、模型、权限或业务文档。不要因此删除内置agent或断言它们已从后台停用。

## 最新调整：产物入口迁入新对话右上角

2026-12-03，用户要求产物不用左侧独立大模块，迁入新对话右上角文件夹。已在 E:/linkstar/weknora/frontend 实施：stores/menu.ts移除artifacts主菜单项；AssistantPanel.vue增加有文字提示与aria-label的「生成的文件」文件夹按钮，通过open-artifacts事件打开platform/index.vue内侧边抽屉。按需加载原ArtifactLibrary，宽min(1000px,95vw)，不离开当前对话，支持关闭按钮、Esc及遮罩关闭。离开工作台自动关闭抽屉，不重置当前助手会话。

ArtifactLibrary.vue增加embedded展示：去除重复大标题，保留说明/分类/搜索/空态与原有文件预览、下载、删除确认逻辑。嵌入筛选不读取或改写对话URL；每次打开重新读取当前文件列表。文件预览抽屉z-index2300高于文件库抽屉2000，保留确认层。原对话入口由父层读取session详情：kind=assistant时恢复助手会话，其他类型沿用原聊天路径。旧/platform/artifacts页面路由兼容保留，未迁移或删除实际文件，API和所有权权限不变。

本轮备份.local/backups/weknora-files-entry-20261203/source；累计原始备份与assets/branding/weknora-brand.patch已更新（新增包含stores/menu.ts和ArtifactLibrary.vue）。主项目和上游目录无.git，未提交推送。

验证：AssistantPanel.test.ts与utils/artifactLibrary.test.mjs共40项通过（原有测试桩t-popup告警仍在）；首次Vite构建34.13秒通过，保留上游chunk警告。浏览器实测左菜单已无产物、右上角按钮打开生成文件抽屉、图片分类切换到无匹配状态且URL仍为/platform/creatChat、Esc关闭回当前对话。当前列表为空，未为验收调用模型生成文件；预览/下载和原对话跳转保留原实现并完成集成，但无实际文件验证。随后补明确关闭按钮，最终Vite构建34.11秒通过；浏览器重新打开抽屉显示「关闭生成的文件」，点击后文件列表卸载，返回同一新对话。未发送业务消息、改权限、删除文件或操作知识库。

下一步按用户实际生成文件后验收预览/下载及原对话返回；不要为了测试自动代用户创建产品文档或运行付费任务。

## 最新界面调整：恢复居中宽版新对话

2026-12-03，用户认为助手对话框过于靠下，要求沿用原新对话UI、视觉更大气。已仅调整 E:/linkstar/weknora/frontend/src/components/assistant/AssistantPanel.vue 的 workspace 欢迎区域：取消原上下撑满/贴底布局及底部渐变，标题与输入框作为整体垂直居中稍上移；复用原 createChat.title 品牌欢迎标题，24–30px加粗，平衡窄屏换行；正文说明独立一行；输入框恢复普通高度（workspace下compact=false），内容最大宽960px，快捷问题放在输入框下方横向居中，窄屏自动换行。会话内消息布局、模型、工具、历史、引用和权限逻辑不变。

修改前文件备份.local/backups/weknora-composer-20261203/AssistantPanel.vue，累计补丁assets/branding/weknora-brand.patch已同步。本轮为低影响可逆布局修改，没有新增实现镜像测试或重新执行业务任务。Vite首次构建通过（34.45秒，6979模块；保留上游chunk提示），随后仅加text-wrap:balance防止窄屏标题最后落单字，最终构建通过（34.60秒）。最终默认尺寸浏览器刷新确认标题均衡分成两行、输入框居中，不再贴底。

实际浏览器已查看默认840x900与1920x1000：输入框均处于页面中部，宽屏960px、普通高度约120px，标题紧邻上方，快捷问题下方横排/自动换行，模型与权限控件仍可见。临时viewport已恢复，最终浏览器保留新对话入口。未发送消息、修改权限或写入文档。

## 当前有效现场：新对话合并为助手工作台

2026-12-03，用户明确要求将助手迁入「新对话」，去掉原来的新对话功能模块。本轮已在 E:/linkstar/weknora/frontend 实施并构建，运行地址 http://127.0.0.1:8080/platform/creatChat。主项目与上游目录均无 .git，未提交或推送。主项目前后端接口、模型额度、权限设置、飞书同步范围和业务文档未由本轮修改，未重新执行用户的整理分发任务。

- 路由 globalCreatChat/kbCreatChat 使用空路由出口，platform/index.vue 在对应路径显示同一个全页 AssistantPanel，其他页面仍走 RouterView。menu.vue「新对话」重置当前助手视图后进入该路径；保留普通 /platform/chat/:id 历史。助手的历史从工作台右上角「历史对话」查看，普通旧聊天仍在左栏。
- 保持 builtin-weknora-assistant、kind=assistant 与原 ChatView 执行链，保留模型、引用、页面上下文和修改前确认机制。入口不再提供原快速问答/智能推理模式选择。移除侧栏星形助手和 AssistantLauncher 重复入口，页面内和命令面板的助手操作通过 store 的导航事件回到同一工作台。未修改原生默认 agent 的工具或权限。
- AssistantPanel.vue 新增 workspace 展示方式（整列宽度、独立欢迎文案、隐藏悬浮/停靠/关闭按钮）；关闭其他页面的可见面板时仍保留会话。新对话清除历史列表视图但不删除任何记录。
- AssistantPanel.test.ts 增加两项回归：进入工作台不建会话/不调用模型；发送使用助手会话且保持只读等级；新对话后历史仍可查看且不重放任务。连同 AssistantActionButton.test.ts、AssistantWorkflows.test.ts 共42项通过。测试桩原有 t-popup 未注册告警仍在。Vite 最终构建通过（34.38秒），上游大 chunk 提示仍在；不是 TypeScript 全量类型检查。
- 实际浏览器刷新、点击新对话确认整页助手及无旧模式选择；展开权限菜单确认入口存在，未修改权限；打开已有助手历史并成功恢复正文；切换知识库再点击新对话恢复欢迎页。最终保留新对话页面，未发送新消息、创建文档或扩大权限。
- 当前业务数据是用户自行继续测试的结果：浏览器看到四个正式知识库各1篇，待审核2篇、原始资料2篇。已有助手历史14:19记录用户补做达人BD/广告任务，不能沿用下方「正式库只有两篇」作为当前计数；本轮只读取。解析最终状态未逐项检查，不把历史中 finalizing 当作当前状态。
- 本轮源码修改前备份 .local/backups/weknora-workspace-20261203/source；累计原始备份 .local/backups/weknora-brand-20261203/source，复用补丁 assets/branding/weknora-brand.patch 已重新生成，包含本轮源码与测试。后续替换官方源码仍须应用品牌及工作台补丁。

未完成/边界：历史助手曾发生第三轮模型超时而界面显示完成，下面的只读诊断保留，本次入口整合不声称修复该执行问题。尚未重新发起计费模型任务验收，也未改变模型输出额度。后续优先让用户从新入口自行测试；若明确要求修复中断/部分完成反馈，再单独处理超时与状态展示。其他设置中的助手入口位置选项属于上游偏好，当前统一入口优先，不再控制侧栏/悬浮按钮。

以下为历史记录，发生冲突以本段为准。

## 最新只读诊断：助手只完成两个部门文档

2026-12-03，用户正在自行测试系统，已明确不要代做业务/修改配置。本轮仅排查，不补写或更改任何模型/权限/超时配置。用户已通过原生助手批准两个正式文档，不能再按旧记录认为四正式库全空，更不能重置/清空。

确认本次四目标任务仅内容库1篇、选品库1篇已完成解析，达人BD/广告仍0。两次knowledge.create_manual均success且审批done，不是权限拒绝。用户助手session 55575b57-b256-41ca-9f17-798a52dda2ba，最后消息dedcb394-a72e-4fff-9ccb-becb5c830fbd，request_id eo2C5UVvJYbV；最后is_completed=true、content为空、仅两轮agent_steps/3次工具调用、duration100297ms。

同request_id私有service.log实际记录：第三轮调用火山chat completions在12:04:51起连续timeout，attempt1/2、2/2重试仍超时，12:05:19最终综合/收尾也超时（synthesis also failed）。因此不是只允许写两个或再次证明token不足。UI最后显示完成却没有明确反馈剩余未执行，属于失败/部分成功状态展示问题；本轮未修。已写入成功的两个文档保留，未回滚。

私有证据：.local/weknora-runtime/assistant-run-inspection-20261203.json含该助手会话历史；assistant-partial-run-diagnosis-20261203.json为脱敏诊断摘要。未在公共文档粘贴产品内容、密钥或完整日志。若继续由用户测试，提示只补达人BD/广告并先检查存在性，避免重复写已完成两库。用户未授权开发修复，不自动改代理、模型输出额度/思考或重新执行原任务。

前一轮额度报错的排查同样未实际改参数：读取到quick-answer原配置thinking=true/reasoning_effort=high/max_completion_tokens=0（继承），但用户自行后续调整和重试，不得按助手当时计划擅自关闭思考或增额。

## 最新文案调整：面向用户的知识库用途说明

2026-12-03，用户指出原始资料库「不向LinkStar正式查询密钥开放」等开发备注不适合产品界面。已通过原生API更新既有6个知识库description：原始库为「集中管理从飞书同步的产品资料，保留原始内容与来源。」；工作库为「整理产品参数、使用说明和常见问题，审核后供团队使用。」；四部门正式库改为各团队使用的产品资料/使用说明/常见问题用途。未修改名称、模型、索引或Wiki配置，逐项GET回读断言这些配置一致，未同步/发布文档。

修改前6库详情私有备份.local/weknora-runtime/descriptions-before-20261203.json；scripts/configure_weknora.py初始化默认描述同步调整，Ruffformat/F检查通过。仅可逆文案调整，未新增测试或重建前端。实际浏览器刷新、打开原始资料库确认新说明显示。用户新建目录及文档未改动，当前列表存在2份文档/目录内容是用户操作结果，不按早期计数恢复。上方格式解析告警仍保留，本次用户指出的是知识库用途描述，不隐藏真实能力限制。

用户产品文案要求已写入PROJECT：用户界面采用用途、状态、下一步操作表述，开发约束/密钥白名单/测试验证备注放运维或开发文档；API配置等确有技术用户需求的页面保留必要技术信息。

## 最新排查：飞书链接误走普通网页导入

2026-12-03，用户截图指原始资料库新增网页条目失败。通过私有API读取确认：失败条目type=url、channel=web、file_type=html；error_message为DocReader解析服务不可连接。与已配置Feishu数据源resource_ids的C316 Wiki节点匹配，是同一份资料。下方既有同步条目channel=feishu/type=file/file_type=md/parse_status=completed。

已对既有单节点Feishu数据源执行一次手动增量同步，HTTP200，SyncLog success、items_total0/created0/updated0/failed0，无变更，无正式发布。元数据.local/weknora-runtime/feishu-resync-20261203.json；失败详情私有.local/weknora-runtime/failed-import-inspection.json。没有删除用户新建的失败网页副本，也没有安装/修改解析引擎。无源码或权限变更，不跑无关测试。

初次检查脚本漏指定UTF8读取中文私有JSON，出现GBK decode错误，发生在触发同步前；修正后仅实际提交一次同步。用户操作应为原始资料库→设置→数据源→已有Feishu数据源→更多→立即同步，新增范围走编辑选择范围；不将私有飞书链接当普通网页添加。当前页面的Word/PDF等解析引擎提示属于另一个未配置能力，不能把飞书Markdown已同步说成全格式已接通。

## 最新界面精简：移除无关外部入口

2026-12-03，用户截图要求删掉与业务系统无关的模块。仅移除登录页右上角官网/GitHub链接，保留语言切换；移除左下角账号菜单的帮助与文档/GitHub推广入口，保留个人/成员/模型/全部设置及退出。源码Login.vue删除两个header链接；UserMenu.vue删除两个菜单块和未再使用的openDocs/openGithub函数及docsUrl导入。保留LICENSE、上游技术接口、其他设置页帮助链接，未改账号/知识/权限/数据。

修改前本地定制文件备份.local/backups/weknora-links-20261203，累计补丁assets/branding/weknora-brand.patch同步。原生Vite build通过（43.55秒，6987模块，上游chunk大小提示仍在），低影响可逆UI删除未新增镜像测试或跑无关后端全量测试。

浏览器实测reload并打开账号菜单：GitHub文本0、帮助与文档文本0、退出按钮1；实际退出到/login，登录页header外部链接0，语言切换存在。随后使用已有本地管理账号重新登录成功，最终保留知识库列表。用户其他浏览器Ctrl+F5即可更新。无Git提交/推送。

## 最新修复：Lite 显示退出登录

2026-12-03，用户找不到退出按钮。源码确认 UserMenu.vue 用 !authStore.isLiteMode 隐藏退出；已仅移除此显示限制，让左下角账号菜单最底部显示「退出」，加role=button、Tab/Enter/Space操作。复用既有logout API/store清理和/login跳转，不改后端认证、自动初始化规则或权限。

源文件修改 E:/linkstar/weknora/frontend/src/components/UserMenu.vue，原件备份.local/backups/weknora-brand-20261203/source/src/components/UserMenu.vue，已纳入assets/branding/weknora-brand.patch。两轮构建均成功；第一轮去掉v-if但留下普通template导致内容不显示，浏览器发现后已移除该惰性wrapper，最终构建33.98s通过（仍有上游chunk大小提示）。未为此低影响显示修复新增镜像测试或重跑无关后端测试。

实际浏览器reload → 点击左下角账号 → 看到退出 → 点击后到/login，随后用已有本地凭据重新登录成功，重新展开账号菜单，最终保留菜单可见的「退出」。用户Chrome需Ctrl+F5更新资源。没有修改/发布知识或重置密码。

## 补记：飞书同步操作入口核对

2026-12-03，用户询问云文档连接与同步。只读查看管理端：01飞书原始资料 → 设置 → 数据源，现有 C316 selected Feishu source 已连接，最近同步成功+1。卡片点击可编辑，向导为选择类型/配置凭证/选择范围/同步策略，现有凭证已配置无需重发。卡片右侧更多菜单有编辑/立即同步/日志/暂停/删除。未点击立即同步、修改范围或保存配置；已取消编辑向导，最终保留数据源页更多菜单供查看。打开原始库时关闭首次欢迎引导，未修改业务资料。

## 当前调整：登录页与管理端完整品牌替换

2026-12-03，用户截图指出侧栏、登录页仍显示WeKnora。已扩展品牌范围，不再只改浏览器标签。上游源码 E:/linkstar/weknora/frontend 为本地定制，无.git；主项目无.git，未提交/推送。

- 新组件 src/components/LinkStarBrand.vue 使用原始PNG，以CSS容器展示中间logo区域（原图未重绘/裁切或覆盖）。登录页及menu.vue左上角使用此组件；登录logo回到本站，不再点击logo跳去GitHub。侧栏128x44、登录190x66，窄屏适配。
- 新 src/assets/theme/linkstar-brand.css 覆盖主题色为品牌深蓝，Login.vue背景改深蓝/橙色渐变。原生状态色和示意图部分绿色仍有业务含义，不全局替换所有颜色。
- 六语言auth/common/chat显示文案替换主品牌；agent.ts前三个助手介绍品牌文案替换，assistant store仅将默认WeKnora助手名称映射为LinkStar（自定义名称保留）。技术接口名、存储键、CLI/Cloud产品名称、第三方链接及LICENSE保留，不全局替换实现标识。
- main.ts启动时设置品牌document.title，源index标题与favicon仍按上一轮配置；screenshot-1.svg内示意标题改LinkStar。构建hashed资源更新，旧已打开浏览器需刷新，Chrome可Ctrl+F5。
- 修改前源文件备份 .local/backups/weknora-brand-20261203/source；可复用统一diff在 assets/branding/weknora-brand.patch（从frontend目录应用，新增组件/CSS也包含）。原品牌图仍 assets/branding/linkstar-brand.png。重新获取官方源码后需应用HTML/图标及此patch，不能把本地目录称为完全未改官方源码。
- 第一轮原生Vite build通过（46.92s，6987模块，上游chunk大小提示）；浏览器实际刷新后登录页左上角新logo、深蓝背景、首次使用LinkStar文案均已显示；使用本地已有管理账号登录成功，看到6个知识库和新logo/欢迎引导。最终补默认助手名/侧栏宽度后第二次build通过（35.32秒）。Login.mobile.test.mjs 两项通过。首次误用.local/tools/node.exe路径不存在，随后用npm包装脚本内实际node路径执行成功。
- 没有重编译后端、改凭据/权限、移动或发布知识；仅前端品牌和现有账号登录。主程序与WeKnora继续运行。最终浏览器reload验收通过：标题LinkStar联星出海知识库、侧栏品牌图、Lite标记、LinkStar联星出海助手均显示；logo128px小于父容器151px，无此前边缘截断。已恢复默认viewport并保留登录后的知识库页。

以下为此前现场。

## 最新调整：管理端浏览器品牌名称

2026-12-03。用户提供品牌PNG并要求将浏览器名称改为自己的品牌。已将 WeKnora 管理端标签标题改为「LinkStar 联星出海 · 知识库」，使用原PNG作为favicon/apple-touch-icon，原图逐字节复制，未重绘或裁切。品牌资产归档 assets/branding/linkstar-brand.png；运行资源位于 E:/linkstar/weknora/frontend/public/linkstar-brand.png、dist/linkstar-brand.png。

同时修改外部WeKnora源码 frontend/index.html 与当前dist/index.html 的标题、图标链接（带v=20261203避免旧缓存）、HTML语言zh-CN。仅静态HTML和图标调整，未修改JS、页面内WeKnora标识、版权/LICENSE、模型、权限或数据；无需重启或重编译Go。未跑无关全量测试/前端构建。后续npm build会从源index/public保留此品牌；更换上游源码时需重新应用，不能假设纯官方源码无改动。

验证：HTTP /login返回新标题，图标HTTP200且与原图字节相同；浏览器reload后tab标题及document.title均为「LinkStar 联星出海 · 知识库」，icon链接为/linkstar-brand.png?v=20261203。已保留该浏览器tab。页面正文的WeKnora仍是原生界面，本次只按用户要求改浏览器标签与图标。项目及上游均无Git元数据，无提交/推送。其余运行状态和边界见下方现场。

## 当前有效现场：WeKnora 收尾完成，知识中心界面优化

2026-12-03，Asia/Shanghai。用户要求继续昨日工作并优化新知识库界面。主项目 E:/linkstar/linkstar-main，仍无 .git，未提交或推送。本段优先于下方暂停记录。

### 本轮完成

- 恢复服务：LinkStar dev 会话 25766（API8000/worker/Vite5173/PostgreSQL55432），WeKnora 会话74665（8080）。关机后按 README 两条命令启动，不重新初始化或重置凭据。
- 昨日登录提交修复已实测：连续5次登录后立即请求 provider 均成功；四部门正式查询 HTTP200且0结果；匿名外部调用401。readiness ready/database ok/worker online。旧数据保留1来源/1版本/1合集、0发布、0 LinkStar API Key，规范稿revision6。
- WeKnora AES/模型/数据持久保留：工作库6页Wiki、pending_tasks0；正式只读Key访问原始/待审核库仍403。未重复调用整理/模型debug，不自动审核发布。真实核验元数据 .local/weknora-runtime/resume-verification-20261203.json（私有）。
- 昨日停写备份 .local/backups/weknora-20261202-final/data/weknora.db 只读 PRAGMA integrity_check=ok；没有执行完整恢复演练，不能称恢复已验证。
- 界面更新 WeKnoraWorkspace.tsx，新增隔离样式 weknora-workspace.css：独立侧栏五入口「知识总览、资料来源、整理与审核、知识查询、API接入」，首页显示知识阶段与快捷操作，查询按部门按钮切换、示例问题和空态，API表单只在对应页显示。URL area参数支持刷新/浏览器导航。查询和API组件保持挂载，切页保留输入，不把表单堆在首页。
- 视觉为浅底蓝白工作空间，卡片、图标、清晰留白和移动端横向导航。移动端保留退出与返回工作台，390px无页面横向溢出。旧规范表格与原始LinkStar资料仍在 /knowledge-legacy，可从来源/审核页进入。文档的新增编辑、数据源和Wiki仍在WeKnora管理端；本轮优化LinkStar知识门户，未更改上游WeKnora原生管理UI或新增发布能力。配置状态明确写「连接配置就绪」，不伪装实时在线/待审核数量。

### 验证结果

- 完整 pytest **69 passed**（30.57秒），包括昨日新增登录提交时序用例；1条既有Starlette/httpx弃用警告。
- Ruff --select F及format --check全部55个Python文件通过；根format:check通过。TypeScript/Vite build通过，最后补移动端退出入口/流程图标签后再次build通过。没有新增应用依赖、数据库迁移或锁文件变动；未声称全规则lint或上游全量测试通过。
- 浏览器用已有本地凭据登录（未输出明文）；最初仍显示旧已加载资源，reload后确认新版。实际逐页查看来源、审核、查询、API；查询示例C316、空结果符合正式库为空；切换API再返回输入仍保留。查看桌面默认825px布局和390x844手机首页/查询，手机API页亦测documentWidth375<=viewport390；恢复默认viewport，最终保留知识总览tab。最后确认手机退出按钮与工作台返回链接存在。未在浏览器登录WeKnora管理端，也未在飞书修改原文/创建正式API Key。

### 接续与边界

当前可供用户查看入口 http://127.0.0.1:5173/knowledge-center；文档管理 http://127.0.0.1:8080，独立账号admin@linkstar.local，密码在受限.local/secrets/weknora-admin.json。用户无需重发API凭据。下一步由用户核对C316原文/规范稿与6页AI Wiki，决定正式知识内容与部门范围，再在WeKnora维护正式副本。

保持正式库空直到内容获人工审核。现阶段没有跨库不可变发布/源变化自动撤权、SSO、办公室自动任务注入、服务器/Docker/标准版多人及全格式导入验收。旧product.v1 API独立保留，新WeKnora接口返回带引用证据包。具体操作/启动/备份说明见docs/weknora-integration.md。

以下为历史记录。

## 最新现场：用户要求暂停，明天继续 WeKnora 收尾

2026-12-02，用户明确「暂停，我要下班了，明天再弄」。本轮停止继续开发与联调，仅保存接续记录。主目录仍为 E:/linkstar/linkstar-main，无 .git，未提交/推送。以下内容优先于历史记录。

### 已完成的实际结果

- 用户已提供向量模型 doubao-embedding-vision-251215，火山北京 multimodal embeddings 文本测试 HTTP 200，2048 维。既有聊天 doubao-seed-2-1-lite-260915 和向量模型在 WeKnora debug 接口均实际通过，无需用户再提供 Key/模型 ID。
- 官方 WeKnora v0.9.1，固定 commit 71c32af9273482e0dad013d0e3bea2f4d719516c；源码 E:/linkstar/weknora。Windows 原生 Lite 后端和前端构建成功，管理入口 http://127.0.0.1:8080，仅 loopback；没有启用 WSL/Docker/Windows 功能或重启。
- 独立运行目录 .local/weknora-runtime，工具 .local/weknora-tools。Go 1.26.11、Winlibs GCC 16.2.0；源码/工具哈希与构建说明在 docs/weknora-integration.md。首次 clone 残留保留在 E:/linkstar/weknora-incomplete-clone-20261202 和 .local/weknora-tools/failed-clone；有效版本来自固定 commit 归档。SQLite-vec 所需头文件取锁定 go-sqlite3 v1.14.24，不改依赖源码。
- DUCKDB_SKIP_EXTENSION_LOAD=1 避免启动可选扩展下载阻塞；XLS/XLSX 导入未验证。Lite 单空间，标准版多人/服务器部署未验收。
- 本机管理账号 admin@linkstar.local，随机密码在受限 .local/secrets/weknora-admin.json；绝不能在回复/公共文档中输出密码。WeKnora 与 LinkStar 分别登录，无 SSO。AES/JWT 存 .local/weknora-runtime/.env.lite，迁移必须保留。
- 已创建原始资料库、待审核工作库、四个部门正式库。原生飞书数据源仅选择 C316 节点，手动同步实际 success（1 created/0 failed），文档 parse completed。原有 C316 规范稿复制为未索引 draft；另建工作库「C316 整理验证（待审核，不供业务查询）」副本，索引 completed，生成 6 页 AI Wiki，pending_tasks=0，实际检索 4 个证据片段。原 LinkStar 草稿和来源保留，不自动审核发布。
- 四个正式库均为 0 文档。LinkStar 服务端只读原生 Key 仅有四个正式库的 retrieve 权限；请求原始/工作库均实测 403。为非空检索验证创建的临时工作库 Key 已撤销。最初误取原生创建响应加密 api_key 字段导致 401，已改用 token 字段，重建正确正式 Key 并撤销旧 Key；正确 Key 在 WeKnora 重启后仍 HTTP 200。
- 新 app/weknora.py：组织绑定、URL 校验、部门白名单、片段上限、拒绝上游越界/不静默全库 fallback。登录查询 POST /api/v1/knowledge/weknora/search，外部 Bearer 查询 POST /api/v1/knowledge/external/weknora/search，复用现有只读 API Key 的部门/到期/撤权检查。GET /knowledge/provider 仅 owner 获管理 URL。服务端配置 .local/secrets/weknora.json，Key 不交浏览器。返回证据片段及知识库/文档/分块 ID，不伪装成旧 product.v1。
- 新 WeKnoraWorkspace.tsx 为 /knowledge-center（/knowledge 兼容）管理/查询/API 门户；四部门工作台切换为 WeKnora 查询，/knowledge-legacy 保留原规范表格与草稿。KnowledgeApiPanel 支持新接口示例。浏览器已实际查看门户、查询 C316 空态，WeKnora 登录页可打开；没有在浏览器登录管理端。两入口 tab 已标记保留。
- scripts/weknora.py 提供 prepare/run/status；scripts/build-weknora.ps1 重建后端；scripts/configure_weknora.py 读取已有凭据做初始化，不自动全库同步或审核。README、PROJECT、DECISIONS D013、docs/weknora-integration.md 已写入当前路线和限制。
- 已停止 WeKnora 并确认 8080 无监听后备份 data、.env.lite、bootstrap-state、连接及管理凭据到受限 .local/backups/weknora-20261202-final，随后重启成功。SQLite integrity_check 和恢复演练尚未完成；不声称已验证恢复。LinkStar 原有两份备份仍保留。

### 暂停时的最后改动与验证边界

- 联调发现既有登录偶发「POST login 200，紧接 GET 401」：请求级 yield 事务可能在响应发送后才提交。已在 main.py 的 auth_login 审计后显式 db.commit()，确保 Cookie 交付前持久化；没有调整全库事务依赖或引入新库。依据核对 FastAPI 官方 dependencies-with-yield 文档。
- 新 test_auth_commit.py 在 ASGI response.start 观察独立事务能否看到新会话，并用延迟请求清理强制覆盖时序；定向测试 1 passed。修复前 WeKnora 及主集成代码全量 pytest 68 passed；新增登录修复后的全量测试已启动，exec session 54598，用户要求暂停时尚未取回最终结果，因此最终 69 项结果待明天读取或重跑。
- 已通过 LinkStar TypeScript/Vite build、根 format:check；ruff --select F 和 format --check（54 文件）在新增 auth 测试前通过；最后 full pytest 后也串联了两项 Ruff，结果待取回。未声称全规则 lint 通过（FastAPI Depends 等既有规则告警）。上游 WeKnora frontend build 通过但有 chunk 大小提示，未跑上游全量测试/类型检查。
- 最后一次公共文件扫描 102 个源码/文档候选文件，实际飞书/模型/WeKnora凭据无命中；新增登录测试不含凭据。未将 .local 或内部来源链接写入公开源码。
- 登录修复后的主服务已重新启动，exec session 45010；WeKnora 最后运行 session 77100。用户暂停时未停止本地服务；电脑关机后重新执行两个启动命令即可。旧主进程 15094/3229、旧 WeKnora 33014 已替换，不要沿用旧状态。
- 最后一次最终核验脚本在登录提交修复之前被偶发 401 中断，未执行后续 legacy 计数和备份完整性检查。不要把脚本未执行的部分算通过；修复后还未执行真实连续登录和最终部门查询。

### 明天直接接续

1. 读取 AGENTS/PROJECT/HANDOFF/DECISIONS，核对服务监听和源码；先取回 54598 测试输出（失效则跑全量 pytest），确认新增 auth 修复不破坏既有行为。
2. 用本地凭据在内存中测试主服务连续登录后立即 provider/查询均成功，结束注销；不输出任何 Token。核对健康端点、四部门正式库仍空、无匿名外部查询、旧 C316 来源 pending/规范稿 revision=6/无自动发布。不要重复调用收费模型，已有模型/Wiki成功证据足够。
3. 对备份 SQLite 只读 integrity_check（Path.resolve().as_uri），必要时独立目录恢复演练；不要覆盖现有数据。核对停止/重启后数据、AES 和只读 Key 持久保留。
4. 更新最终文档/验证结果，再给用户两个可访问入口及密码文件位置。用户没有批准任何产品事实；保持正式库空，后续由用户审核内容决定允许部门。

当前边界：正式文档由负责人在 WeKnora 人工复制/编辑/撤下，尚无跨库不可变发布或飞书源变动自动撤权；旧 product.v1 API 独立保留，WeKnora 新接口为证据检索。办公室自动任务仍为 demo，未注入真实知识。没有服务器/Docker/多人权限/全格式导入验收。所有实际资源 ID、联调元数据在私有 bootstrap-state.json、model-verification.json 和 integration-verification.json，不需要用户重新提供凭据。

以下为历史记录。

## 当前有效现场：独立产品知识库与规范版本

2026-12-02，Asia/Shanghai。项目仍为 `E:\linkstar\linkstar-main` 的无 `.git` 解压副本，无提交或推送。用户最新要求独立产品知识界面，展示原文/链接，用表格存简单属性、文档存使用说明与 QA，支持 AI 整理、文档新增编辑、工作台和 API 查询。用户已明确选择「打开飞书云文档编辑原文，回系统同步」，不需要系统直接写回飞书。

### 已完成

- 独立全屏 `/knowledge-center`，旧 `/knowledge` 也显示新系统；同一登录、API/worker 与数据库，独立页不展示办公室布局。产品目录、飞书文档管理、API 接入；产品下分规范知识、原文与来源、发布与权限。四部门工作台增加正式知识查询和规范版查看，入口可回独立知识库。
- 0005 新增合集/发布的 product_key 与 JSON 规范内容、整理作业输出格式、knowledge_api_keys。`product_knowledge.py` 验证 `product.v1`：概述、属性名/值/单位/条件/依据表、可独立新增编辑的 guide/faq/notes 文档。规范编辑原子更新 JSON 和渲染全文；正式版复制结构与全文。兼容旧文本编辑并清除不一致规范 JSON，未显式修改的产品标识保留。
- 火山 Responses 增加严格 JSON 规范整理；格式/字段/总长度/唯一文档 ID 校验失败保留原稿。沿用原有超时、续租、修订隔离和不自动重试策略，不启用联网工具。来源仍人工确认后才可发布。
- `knowledge_api.py` 提供负责人创建/列出/撤销只读 API token，限定部门、1–365 天有效期，只存基于 session secret 的 HMAC，明文仅创建响应返回。external 产品/搜索接口按组织、部门交集、来源状态校验，过期/撤销或创建者被停用/失去 owner 即失效；token 无管理写权限。API 审计不存密钥或查询正文。
- 前端新文件 `KnowledgeCenter.tsx`、`ProductContent.tsx`、`KnowledgeApiPanel.tsx`、`PublishedKnowledge.tsx`、`knowledge-center.css`；App 接入独立壳层与工作台，FeishuKnowledge 文案同步，OpenAPI/schema.d.ts 更新。旧 `KnowledgeCollections.tsx` 文件仍保留，但新页面不再引用。未引入新应用依赖或锁文件变动。
- README、PROJECT、DECISIONS D012、architecture、runbook、feishu-integration 已按最新路线更新，下方四入口页面记录属于历史。

### 本机数据与运行

升级 0005 前已明确停止本项目 API/worker 并检查 8000 无监听，完成 `.local/backups/product-knowledge-20261202-before-0005` 数据库与文件备份，再升级及共同重启。收尾再次确认停写，完成 `.local/backups/knowledge-center-20261202-final`（含当前规范草稿）后启动最终代码。模型凭据、会话 secret 等仍需独立安全备份。当前迁移 0005，API 8000、前端 5173、数据库 55432；整体开发进程会话 **15094**。无需重置管理员或重新初始化。上述两个备份本轮未执行恢复演练。

实际 C316 从已同步原文重建草稿并成功调用用户配置的火山模型，得到 20 项属性、4 篇文档（安装与使用指南、指示灯与故障自查、常见问题、限制与待确认）。本次 usage 输入 4374、输出 3576、合计 7950 tokens，元数据 `.local/feishu/product-standard-verification.json`。前一份文本草稿保存在迁移前备份；原来源版本保留。当前 1 来源/1 pending 来源版本、1 产品（c316）、2 succeeded 整理作业、0 发布、0 正式 API 密钥；未代用户确认来源、发布知识或扩大飞书权限。

### 实际验证

- 全量 pytest 64 passed，1 条原有 Starlette/httpx 弃用警告；最后补旧客户端编辑保留产品标识后定向测试 `test_product_knowledge.py` 6 passed。新增覆盖规范验证、JSON/全文/发布一致性、跨企业与部门、过期/撤销/创建者撤权、无 Cookie 的只读调用、token 不能写管理接口、来源失效隔离、规范模型错误保留原稿。
- `ruff check apps/api scripts --select F`、`ruff format --check apps/api scripts`（50 文件）通过；OpenAPI/前端类型生成、TypeScript/Vite build、根 format:check 通过。不声称全规则 lint 或 Docker 已通过。
- 浏览器真实查看独立桌面布局、属性表、文档目录、规范预览、原文同步快照及 23 个未解析组件提示、飞书原文编辑链接、来源待确认时禁用发布、API 配置页。创建一篇临时未保存 QA，切换原文再返回验证保留；删除临时 QA 后保存原本的 4 篇文档，保存成功且未保存提示消失，当前 revision=6。未留下临时文档或创建真实调用密钥。
- 四部门共用的工作台查询组件已在内容工作台实际检查；C316 查询返回 0 份正式知识符合当前未发布状态。浏览器最终保留 `/knowledge-center`。没有本轮手机尺寸验收；没有在飞书实际改原文。
- 第一轮联调脚本在服务刚启动时未检查 GET 响应直接取 items 报 KeyError；改为逐请求检查状态后成功，失败发生在模型提交之前，未重复付费请求。QA 登录会话均已注销。
- 最终重启后复核：readiness ready/database ok/worker online，`/knowledge-center` HTTP 200，external 产品接口无密钥返回 401；20 属性/4 文档、pending 来源、0 发布、2 整理作业、0 正式 API 密钥、revision=6 持久保留。88 个公共源码/文档候选文件扫描实际 App ID/Secret、模型 Key 和内部源 URL 无命中，`.local` 仍被 Git/Docker 忽略。

### 下一步与边界

用户在独立知识库核对 C316 原文和规范内容、确认来源、按部门发布后，工作台/API 才返回该知识。调用方可在「API 接入」自行创建只读密钥；当前配置足够，无待提供的 Key 或模型标识。保持来源声明与实测证据区分，AI 草稿不当作产品事实认证。

尚无飞书原文写回（用户选择云文档编辑）、图片视频解析、向量问答、定时同步、自动任务知识注入或服务器/Docker 部署验证。手动同步不能即时感知飞书修改/撤权；发布内容仅在已知来源有效时可查。列表/关键词查询沿用首版数量上限，后续大量资料时需分页/索引优化。迁移必须保留 org_id 和 session secret，后者也用于 API token HMAC。

以下为历史记录，以本段、PROJECT、D012 和源码为准。

## 最新页面调整：知识管理按用途分区

2026-12-02，用户反馈产品信息整理混乱，并明确问题在管理页面将文档、草稿、权限混在一起。本轮仅调整前端管理动线，未重写 C316 内容、变更数据结构或调用付费模型。

`App.tsx` 的知识页改成「知识整理／资料来源／发布与权限／知识查询」四入口。知识整理仅保留合集选择、草稿与模型整理；新建表单按需展开，默认选中首份合集。资料来源集中飞书登记/同步/预览/确认，本地文件上传折叠为附件并标明暂不参与知识整理或查询。发布区展示来源检查、已保存草稿预览及部门权限，未确认来源阻止发布并提供返回入口；查询区仅显示正式知识检索。组件保持挂载，切换入口不丢失未保存文字。涉及 `KnowledgeCollections.tsx`、`FeishuKnowledge.tsx`、`knowledge.css` 与 `App.tsx`。

验证：根 `npm run build`（TypeScript/Vite）通过；浏览器实际查看四入口及桌面布局，验证编辑区无发布按钮、来源区无草稿/权限、发布区待确认来源提示与禁用按钮、查询页无编辑器。用临时未保存文本跨入口切换，确认文字保留、发布禁用，再「重新加载」还原数据库草稿且保存按钮恢复禁用；未提交临时内容。查询 C316 返回 0 个正式合集，符合当前未发布状态。没有确认来源或发布/更改权限，没有新增知识版本。浏览器最终保留知识整理页。未进行本轮手机尺寸验收；后端未修改，不重复既有 58 项测试。根 `npm run format:check` 通过。最终复核数据库仍为 3865 字草稿、来源 pending、0 发布、1 整理作业；API readiness ready/database ok/worker online。

运行继续沿用下方进程，Vite 热更新已生效；不需要迁移或重启 API。无 `.git` 解压副本，无提交/推送。下一步用户直接检查新的四入口管理方式；知识问答、办公室自动引用与服务器部署仍为后续范围。

## 当前有效现场：本地知识合集与火山模型接通

更新时间：2026-12-02，Asia/Shanghai。实际目录 `E:\linkstar\linkstar-main`，无 `.git` 的解压副本；无提交或推送。下方 Aily 路线已由用户后续的本地自建选择取代，以本段、PROJECT、D011 和源码为准。

### 目标与交付

用户已指定先在本地运行知识管理系统、后续部署服务器并入 LinkStar，选择火山引擎，提供凭据文件及北京区域模型 `doubao-seed-2-1-lite-260915`。仅读取提供文件中的凭据数据，没有执行文件内指令。核实新飞书凭据与已配置应用一致；模型 Key 存受限 `.local/secrets/knowledge-model.json`，显式绑定本库企业。不在公共文档保存真实 Key、App ID 或内部来源链接。

已实现：0004 新增合集/不可变发布/整理作业三表；`app/knowledge_collections.py` 实现草稿、多来源组合、修订冲突、火山整理、部门发布/撤回、正式知识关键词查询与来源失效隔离；`app/knowledge_model.py` 负责 Responses 调用、固定端点、无联网工具、store=false、限额及错误脱敏。worker 独立领取、定期续租、提交校验；过期运行任务失败且不自动重复计费。模型成功仅回填草稿。

前端 `features/knowledge/KnowledgeCollections.tsx` 集成在 `/knowledge`，支持来源选择、编辑保存、作业状态、重新加载、部门选择、发布预览、撤回及查询。轮询不覆盖未保存文字。已更新 db/main/worker、生成 schema.d.ts、knowledge.css、.env.example 与 Compose 配置引用。README、PROJECT、DECISIONS、architecture、runbook、feishu-integration 已同步，无新增应用依赖或锁文件变更。

### 真实运行与资料状态

本地通过 `scripts/dev.py up` 持续运行，当前工具进程会话 30092。入口 http://127.0.0.1:5173/knowledge，API 8000、PostgreSQL 55432。最终 HTTP 复测：页面 200，readiness ready/database ok/worker online，Alembic 0004。首位管理员 admin，密码只在 `.local/secrets/initial-admin-password.txt`。

真实火山小请求连接测试成功；实际 C316 合集整理成功，输入 4195、输出 2432、总计 6627 tokens。数据库现有 1 来源文档、1 pending 来源版本、1 合集、1 succeeded 整理作业、0 发布版本，合集草稿 3865 字，引用 1 来源。诊断元数据在 `.local/feishu/collection-verification.json`。没有代用户确认资料或发布。已有 278 块、5897 字符、23 未解析媒体/特殊组件的源快照保留。

### 验证与备份

- 全量 `.venv/Scripts/python.exe -m pytest -q`：58 passed，1 条原有 Starlette/httpx 警告。新增合集测试覆盖跨企业、部门范围、草稿隔离、发布不可变、来源撤销、修订冲突、作业去重/输入变更/过期不重发、Responses 协议与错误脱敏。
- OpenAPI 和前端类型生成通过；`npm run build` 的 TypeScript/Vite 通过；根 `npm run format:check` 通过。
- `ruff check apps/api scripts --select F`、`ruff format --check apps/api scripts`（46 文件）通过。额外全规则 ruff 检查报告 143 项（含既有 FastAPI Depends B008/导入风格等），不声称全规则 lint 通过，未为消除这些而批量改动无关代码。
- 真实 HTTP 登录、触发 worker 模型整理成功，QA 会话已注销；重启后状态和草稿仍在。未做本轮浏览器视觉验收，不将构建/HTTP 检查写成视觉通过。
- 升级前 `.local/backups/knowledge-collections-20261202` 的 pg_dump 成功，但第一次停进程过滤未匹配未带引号的 Python 命令行，不能认定是停写文件检查点。随后修正过滤（限定本项目虚拟环境绝对路径和 API/worker/dev 命令），明确检查 API/worker 已停止且 8000 无监听，完成 `.local/backups/knowledge-local-20261202-final` 数据库与文件一致备份，再启动服务。该最终备份在 0004 与真实草稿生成之后；未恢复演练，secret 需独立安全备份。

### 边界与下一步

当前可用范围是来源登记/同步、合集整理、人工发布及部门关键词查询。飞书内容管理仍在飞书，准入与查询权限在 LinkStar，不回写原文或原权限、不继承逐用户飞书权限。手动同步无法即时察觉飞书修改/撤权。图片视频未解析；无向量问答、定时同步、服务间 API Key 或办公室任务自动引用。办公室 MODEL_PROVIDER=demo 与插件门控保持原有语义。Compose 添加 secret 引用但 Docker/服务器部署尚未验证。

下一步：用户在 `/knowledge` 检查 C316 原始资料与整理草稿，确认来源可引用后选择部门发布；按需求再扩展问答、办公室任务固定知识引用和服务器部署。当前配置已足够，无需追加密钥或模型标识。仅用户手动审核和部署环境属于后续工作，不把模型草稿当成已认证产品事实。

以下保留历史记录，其中技术路线与运行状态均需以上文为准。

## 最新需求方向 飞书端知识管理

2026-12-02，用户澄清希望飞书端整理文档、控制哪些知识提供给 LinkStar、汇总成知识合集、随时增加文档，LinkStar 通过 API 查询。已核对官方现成能力：Wiki＋Aily 知识空间＋工作流检索/问答和技能 API。方案详见 feishu-integration.md 最新章节；PROJECT 与 D010 已记录。

注意 Aily 知识空间管理 API 不能直接管理界面添加的飞书原生文档，查询宜封装工作流技能；导入＋应用身份与直连＋用户身份的权限语义不同。前一轮普通文档 App ID/Secret 不能视为 Aily API 已授权。需先核实租户 Aily API 权益，再配置正式知识区及 C316 检索样例；没有购买或授权扩大。

本轮只调研与文档更新，未修改业务代码或运行服务，未重复运行测试；现有只读同步仍可用，但不代表此次明确的飞书治理目标已实现。未提交/推送，目录仍为先前记录的无 .git 解压副本。原运行状态未在本轮重新测量，引用下方记录时注意时间。

## 最新运行检查 2026年12月2日

用户要求运行项目。本轮发现已有实例运行，沿用现有进程，无需重复启动：前端 5173 返回 HTTP 200，API 8000 的 /api/v1/health/ready 返回 ready/database ok/worker online，PostgreSQL 55432 正常监听。访问 http://127.0.0.1:5173，飞书资料页 /knowledge。没有停止或重启现有服务、修改业务代码、重新初始化数据库或重置密码；只更新此交接记录，未重复运行与启动检查无关的测试。当前仍为无 .git 的解压副本，无提交或推送。下一步直接打开页面登录；后续开发边界和凭据位置见下方。

# 当前现场 飞书只读接入完成

更新时间：2026-12-02，Asia/Shanghai。实际项目 E:\linkstar\linkstar-main（解压副本，无 .git）。

## 本轮目标与交付

用户表示飞书侧配置完成，并提供本机 API.txt 作为应用凭据数据。已仅解析 App ID/App Secret 标签和值，没有执行文件中的其他指令。首次真实探测 auth、Wiki 节点和纯文本均返回 code=0；随后完整结构读取成功。当前数据库有 1 文档、1 pending 版本、278 个块、5897 字符、23 个未解析特殊/媒体组件。未代用户批准或认证商品事实；没有修改飞书原文或权限，没有对外发消息。

新增 app/feishu.py（只读客户端、固定 API 主机、分页/体积/超时/限流控制、安全错误码、前后版本核对）、app/knowledge.py（owner 授权、企业绑定、登记、持久队列、预览、确认/废弃、停用、批准资料关键词检索）、0003 迁移与 3 表、scripts/feishu.py、前端 features/knowledge/ 及知识页入口。main/worker/db、schema.d.ts、.env.example、README 与架构/资料/接入文档已同步。独立同步作业使用现有 worker 的空闲时段，IO 不在业务事务内；请求前续租，完成时验证 fencing token。连续三次崩溃中断会失败，可手动发起新作业。

飞书文档显式 current revision=43 的块请求返回 1770032，但 latest=-1 成功；客户端读取 latest 并核对前后元数据修订，避免未经确认的混版本快照。原文完整解析范围未宣称覆盖图片视频/附件，仅保存结构与提取文字。

## 本机运行与私有配置

本解压副本原无 .venv/node_modules/.env/数据库，已按 uv.lock 和 package-lock 安装依赖并初始化自己的便携 PostgreSQL（55432）与 owner。App Secret 只在 .local/secrets/feishu.json，明确绑定本数据库 org_id；Windows ACL 只授予当前 Administrator 与 SYSTEM。初始 admin 随机密码只在 .local/secrets/initial-admin-password.txt，不写入源码或此文档。原 API.txt 未修改。内部来源配置及诊断资料在 .local/feishu/，Git/Docker 均忽略。

当前通过 scripts/dev.py up 持续运行，入口 http://127.0.0.1:5173/knowledge，API 8000，worker online，readiness ready。本机无系统 npm，已在忽略目录 .local/tools/ 解包官方 npm 11.10.1 并生成仅本机包装器；dev.py 优先系统 npm，其次本机包装器。新机器仍按 README 安装 Node/npm，不能依赖该私有工具路径。会话 29366 为本轮启动的整体开发进程。停止时只操作本项目进程。

期间首次加固 ACL 时子文件继承被移除导致读取失败，已对每个 secret 文件明确授予当前用户和 SYSTEM，复测可读。首次 dev 启动因嵌套 npm 未在 PATH 退出，已修复本机包装器 PATH 后完整启动；未把这些失败记为成功。

## 实际验证

- uv sync --locked、npm ci --ignore-scripts 完成，无新增应用依赖或锁文件变更。
- alembic upgrade head 至 0003 成功；新副本原无生产数据，不涉及旧库迁移前备份。旧环境升级须按 runbook 先备份。
- 全量 pytest 最终 51 passed，1 条既有 Starlette/httpx 弃用警告。9 个新用例覆盖待审隔离、幂等同步、变更/回退重审、错误脱敏、停用取消、实际跨企业拒绝、角色拒绝、租约重领拒绝旧提交、URL 校验及分页结构。
- ruff check apps/api scripts --select F、ruff format --check apps/api scripts（42 文件）通过。
- OpenAPI 与前端类型生成通过；npm run build（TypeScript/Vite）和 format:check 通过。
- 真实 HTTP 登录后查询文库/预览成功，创建同步由 worker 执行至 succeeded，再同步仍 1 版本；pending 不进入检索；QA 会话已注销。最终 readiness ready/database ok/worker online，前端 /knowledge 返回 200。
- 常见私有值扫描覆盖 apps/scripts/docs，实际 App ID/Secret 与内部源 URL 无命中；.dockerignore/.gitignore 包含 .local。前端未做浏览器视觉验收，不把 HTTP 200 或构建通过称为视觉验证。

## 当前边界与后续

资料初始待人工确认，用户在知识与素材预览后确认可引用，关键词检索才返回该版本。未实现定时同步、媒体解析、飞书原文写入、其他角色/用户原权限继承、向量检索、真实模型问答或脚本生成。原插件 demo 门控没有删除，办公室任务仍为演示，不能声称已自动消费 C316 内容。

下一步：1. 用户审核当前资料及未解析组件；2. 需要真实内容任务时实现严格商品事实 schema、固定 task_knowledge_bindings、受控 imported 快照连接器和真实内容策略；3. 按用户选定模型与权限完成真实模型运行控制；4. 再扩展定时同步与媒体解析。当前只读接入无授权阻塞。无 .git，无法报告分支/提交/diff；没有提交或推送。

以下为历史记录，涉及功能和 Git 状态以本段及磁盘为准。

# 当前现场补充 2026年12月2日

本轮目标：用户提供飞书产品文档及 E:\linkstar 项目路径，询问如何接入，以及能否通过企业自建应用建立文档管理系统。

已完成：阅读 AGENTS/PROJECT/HANDOFF/DECISIONS、架构与插件协议，并核对 runtime/contracts/registry/builtin/demo_logic/settings 等源码；新增 docs/feishu-integration.md，补充 PROJECT 的需求与 DECISIONS D009（提议）。方案为自建应用授权 + LinkStar 文档管理与异步同步 + 已审核商品事实快照连接器；首版只读单文档。没有实现生产接口或修改应用行为。

实际目录：E:\linkstar\linkstar-main，是 zip 解压目录；本轮 git -C 此路径 status 报 not a git repository。不能沿用下方旧记录声称本目录当前 main 或干净。未提交、未推送；未操作用户 PyCharm 服务。

文档访问：web 工具无法访问内部链接；CUA 创建/读取标签页超时，清单中看到 C316 标题，未获得本轮正文，不标记已读或 API 已通。以前整理的本地产品资料是否随该副本迁入尚未验证。内部链接和凭据未写入本方案。

关键实际限制：runtime.enforce_host_policy 拒绝 imported/live；read_data 只适合短时本地数据；任务只固定插件版本不固定真实资料快照；demo_logic.generate_content 为固定话术。因此同步成功不代表真实 AI 生成已接通。

验证：完成源码静态检查与官方飞书访问凭证、云文档/Wiki 接口及资源授权文档核验；本轮只改文档，未执行 pytest/build，未进行真实 token/API 联调。无 .git，无法提供当前分支、提交或 diff。

下一步：1. 用户在飞书同租户创建/选择企业自建应用，发布最小只读权限并向目标节点授权，在本机配置 secret；不要聊天传 App Secret。2. 按 feishu-integration.md 实现客户端和单文档读取测试。3. 增加持久同步队列、商品事实版本/人工审核。4. 定向开放 imported 快照并冻结 task_knowledge_bindings，最后衔接真实内容策略与模型。没有授权扩展全组织资料、修改原文或对外发消息。

以下保留历史记录，其中路径、Git、能力和验证状态需以当前磁盘核对。

# 最新交接记录

更新时间：2026-11-30（Asia/Shanghai）。工作目录 E:\linkstar。

## GitHub 上传完成

用户明确要求上传至 `https://github.com/anwh9968817-sketch/linkstar.git`，并指定使用 GitHub 插件，后续已完成仓库授权。本轮提交/上传获得明确授权，覆盖此前默认不自动提交/推送规则；后续开发仍不自动提交/推送。仓库当前 public（由用户侧设置，本助手没有修改可见性），main 为默认分支。

已通过 GitHub 插件实际写入：README 初始化提交 `371f6be77483f4c7d58a1e8b863637db02c84732`，完整项目提交 **`0eb89180948cc9beca9b8092d165d589a69f2b58`**。95 个文件覆盖源码、演示 fixtures、运行配置、锁文件、规格和跨模型文档；远端 Git 树 **`01e66634e712b9f9e8e08631afd26d753aba2eab`** 与上传前本地 HEAD 完全一致，已重新读取远端 main 确认指向该提交。没有强推或覆盖既有内容；首次确认远端为空。此交接补充另经插件更新，最终 HEAD 用 `git log -1` 或 GitHub main 查看。

已重新扫描候选文件的常见密钥格式、私有飞书链接及本机 secret 原值，95 文件无命中；`.env`、`.local/`（数据库/密钥/备份/内部产品资料）、`.venv/`、node_modules、output 和浏览器状态均被忽略，没有上传。审计与一次性上传脚本/数据在被忽略的 `.local/github-upload-*`。本轮没有修改业务实现，不重复上一轮 42 项测试；Git 暂存检查只报告原样归档规格的四处 Markdown 硬换行尾空格及 pyproject.toml 既有 EOF 空行。

同步方式：插件在远端创建提交，其提交标识与本地原始提交历史不同；本地原始首次提交 `e75a37d` 及后续交接记录保留在 `local-upload-baseline-20261130` 分支。完成远端内容核对后，将本地 main 接续到 origin/main 并设置跟踪，文件保持一致。认证使用插件，没有导出或保存插件令牌；此前等待的 Git Credential Manager 设备流程已取消。本机独立 Git push 凭据不等于插件权限，以后直接 git push 若要求认证，需单独完成 Git 登录。

当前上传无阻塞。继续开发从本地 main 与 plugins.md/本文件接续。GitHub 上传不是部署：本轮未启动/停止应用。此前用户另发 127.0.0.1 拒绝连接截图，尚未提供端口；当时检查 55432 数据库及10809代理在监听、5173/8000未监听、PyCharm/python未运行。若要运行应用，在 PyCharm 启动 LinkStar 配置或执行 `.venv/Scripts/python.exe scripts/dev.py up`；不要将该本地服务状态误判为 GitHub 上传失败。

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
