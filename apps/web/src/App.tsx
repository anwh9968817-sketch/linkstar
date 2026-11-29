import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type FormEvent,
  type ReactNode,
} from "react";
import {
  Link,
  NavLink,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
  useSearchParams,
} from "react-router-dom";
import {
  ArrowDownToLine,
  ArrowRight,
  Bell,
  BarChart3,
  BookOpen,
  Check,
  ChevronDown,
  ChevronRight,
  CircleHelp,
  ClipboardCheck,
  Clock3,
  FileText,
  Film,
  GraduationCap,
  LayoutGrid,
  List,
  Loader2,
  LogOut,
  Megaphone,
  Network,
  Package,
  Plus,
  Puzzle,
  RefreshCw,
  Search,
  Send,
  Settings,
  ShieldCheck,
  Sparkles,
  Users,
  X,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import {
  api,
  ApiError,
  dateTime,
  departmentColor,
  departmentLabel,
  setCsrf,
  statusLabel,
  templateLabel,
  type Agent,
  type Approval,
  type ApprovalPage,
  type Artifact,
  type Auth,
  type Snapshot,
  type Task,
  type TaskCreate,
  type TaskDetail,
  type TaskPage,
} from "./lib/api";
import OfficeScene from "./OfficeScene";
import BusinessOverview from "./features/overview/BusinessOverview";
import PluginCenter, { type PluginPage } from "./features/plugins/PluginCenter";

function useResource<T>(
  path: string,
  generation = 0,
  enabled = true,
  scope = "",
) {
  const key = `${scope}:${path}`;
  const [result, setResult] = useState<{
    key: string;
    data: T | null;
    error: string;
  } | null>(null);
  useEffect(() => {
    if (!enabled) {
      setResult(null);
      return;
    }
    let active = true;
    api<T>(path)
      .then((value) => {
        if (active) setResult({ key, data: value, error: "" });
      })
      .catch((err) => {
        if (active) setResult({ key, data: null, error: err.message });
      });
    return () => {
      active = false;
    };
  }, [path, key, generation, enabled]);
  const current = enabled && result?.key === key ? result : null;
  return {
    data: current?.data || null,
    error: current?.error || "",
    loading: enabled && !current,
  };
}

function ErrorBox({ message, retry }: { message: string; retry?: () => void }) {
  return (
    <div className="error-box" role="alert">
      {message}
      {retry && (
        <button className="text-button" onClick={retry}>
          重新加载
        </button>
      )}
    </div>
  );
}
function Empty({
  icon,
  title,
  description,
  children,
}: {
  icon?: ReactNode;
  title: string;
  description: string;
  children?: ReactNode;
}) {
  return (
    <div className="empty-state">
      <div className="empty-icon">{icon || <FileText size={26} />}</div>
      <h3>{title}</h3>
      <p>{description}</p>
      {children}
    </div>
  );
}
function Status({ status }: { status: string }) {
  return (
    <span className={`status status-${status}`}>
      <i />
      {statusLabel[status] || status}
    </span>
  );
}
function Mode() {
  return (
    <span className="mode-label">
      <span />
      演示数据 · 演示模型
    </span>
  );
}
function Loading() {
  return (
    <div className="loading">
      <Loader2 className="spin" size={22} />
      正在读取办公室数据…
    </div>
  );
}

function Login({ onLogin }: { onLogin: (auth: Auth) => void }) {
  const [login, setLogin] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault();
    setPending(true);
    setError("");
    try {
      onLogin(
        await api<Auth>("/auth/login", {
          method: "POST",
          body: JSON.stringify({ login, password }),
        }),
      );
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setPending(false);
    }
  }
  return (
    <main className="login-page">
      <div className="login-art">
        <div className="brand">
          <span className="brand-icon">
            <Network size={26} />
          </span>
          <span>
            LinkStar <small>AI OFFICE</small>
          </span>
        </div>
        <div className="login-message">
          <span className="eyebrow">YOUR TEAM, CONNECTED.</span>
          <h1>
            让好想法，
            <br />
            成为团队的下一步。
          </h1>
          <p>
            一个办公室，连接内容、达人、选品与增长。
            <br />
            让每份成果都有来源，让每一步工作都看得见。
          </p>
          <div className="login-rooms">
            {Object.entries(departmentLabel).map(([key, name], i) => (
              <div
                key={key}
                style={
                  {
                    "--dept": departmentColor[key],
                    transform: `translateY(${(i % 2) * 26}px)`,
                  } as React.CSSProperties
                }
              >
                <span>
                  {[<Film />, <Users />, <Package />, <Megaphone />][i]}
                </span>
                <strong>{name}</strong>
                <small>AI TEAM</small>
              </div>
            ))}
          </div>
        </div>
        <span className="login-caption">
          本地部署 · 团队协作 · 可追溯工作流
        </span>
      </div>
      <div className="login-panel">
        <form onSubmit={submit}>
          <span className="eyebrow">WELCOME BACK</span>
          <h2>进入你的 AI 办公室</h2>
          <p>使用本地企业账号登录</p>
          {error && <ErrorBox message={error} />}
          <label>
            账号
            <input
              name="login"
              autoComplete="username"
              required
              value={login}
              onChange={(e) => setLogin(e.target.value)}
              placeholder="输入管理员配置的账号"
            />
          </label>
          <label>
            密码
            <input
              name="password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="输入你的密码"
            />
          </label>
          <button className="primary full" disabled={pending}>
            {pending ? (
              <Loader2 className="spin" size={17} />
            ) : (
              <>
                进入办公室
                <ArrowRight size={17} />
              </>
            )}
          </button>
          <div className="login-note">
            <ShieldCheck size={18} />
            <span>
              账号由部署管理员初始化，没有预设通用密码。
              <br />
              首次使用请参阅项目 README 的初始化步骤。
            </span>
          </div>
        </form>
        <small>LinkStar AI Office · 企业本地工作空间</small>
      </div>
    </main>
  );
}

const navigation = [
  { to: "/overview", title: "经营总览", icon: BarChart3 },
  { to: "/office", title: "虚拟办公室", icon: LayoutGrid },
  { to: "/tasks", title: "任务中心", icon: ClipboardCheck },
  { to: "/approvals", title: "审批中心", icon: ShieldCheck },
];
const workbenches = [
  { key: "content", title: "短视频内容", icon: Film },
  { key: "bd", title: "达人 BD", icon: Users },
  { key: "selection", title: "选品研究", icon: Package },
  { key: "ads", title: "广告增长", icon: Megaphone },
];

export default function App() {
  const [auth, setAuth] = useState<Auth | null>(null);
  const [checking, setChecking] = useState(true);
  const [generation, setGeneration] = useState(0);
  const [connection, setConnection] = useState("连接中");
  const [sessionNotice, setSessionNotice] = useState("");
  const location = useLocation();
  const refresh = useCallback(() => setGeneration((g) => g + 1), []);
  function acceptAuth(value: Auth) {
    setCsrf(value.csrf_token);
    setAuth(value);
    setSessionNotice("");
  }
  useEffect(() => {
    api<Auth>("/auth/me")
      .then(acceptAuth)
      .catch(() => {})
      .finally(() => setChecking(false));
  }, []);
  useEffect(() => {
    const expire = () => {
      setAuth(null);
      setCsrf("");
      setSessionNotice("会话已失效，请重新登录");
    };
    window.addEventListener("session-expired", expire);
    return () => window.removeEventListener("session-expired", expire);
  }, []);
  const office = useResource<Snapshot>(
    "/office/snapshot",
    generation,
    !!auth,
    auth?.user.id || "",
  );

  useEffect(() => {
    if (!auth) return;
    let stopped = false,
      source: EventSource | undefined,
      cursor = 0,
      fallback = false;
    let retryTimer: ReturnType<typeof setTimeout>,
      pollTimer: ReturnType<typeof setTimeout>;
    function connect() {
      if (stopped) return;
      source = new EventSource(`/api/v1/events?after=${cursor}`);
      source.onopen = () => {
        if (!stopped) {
          fallback = false;
          setConnection("实时连接");
        }
      };
      source.onmessage = (event) => {
        if (stopped) return;
        const page = JSON.parse(event.data);
        cursor = page.cursor;
        refresh();
      };
      source.addEventListener("session.expired", () =>
        window.dispatchEvent(new Event("session-expired")),
      );
      source.onerror = () => {
        source?.close();
        fallback = true;
        if (!stopped) {
          setConnection("轮询同步");
          retryTimer = setTimeout(connect, 5000);
        }
      };
    }
    async function poll() {
      if (stopped) return;
      if (fallback) {
        try {
          const page = await api<{ cursor: number; items: unknown[] }>(
            "/events/poll?after=" + cursor,
          );
          cursor = page.cursor;
          if (page.items.length) refresh();
        } catch {
          if (!stopped) setConnection("连接中断");
        }
      }
      if (!stopped)
        pollTimer = setTimeout(poll, document.hidden ? 15000 : 3000);
    }
    api<Snapshot>("/office/snapshot")
      .then((value) => {
        if (!stopped) {
          cursor = value.cursor;
          connect();
          poll();
          refresh();
        }
      })
      .catch(() => {
        if (!stopped) setConnection("连接中断");
      });
    const heartbeat = setInterval(refresh, 10000);
    return () => {
      stopped = true;
      source?.close();
      clearTimeout(retryTimer);
      clearTimeout(pollTimer);
      clearInterval(heartbeat);
    };
  }, [auth?.user.id, refresh]);

  if (checking) return <Loading />;
  if (!auth)
    return (
      <>
        {sessionNotice && <div className="session-notice">{sessionNotice}</div>}
        <Login onLogin={acceptAuth} />
      </>
    );
  const pending =
    (office.data?.counters.in_review || 0) +
    (office.data?.counters.waiting_approval || 0);
  const title = location.pathname.startsWith("/workbench/")
    ? `${departmentLabel[location.pathname.split("/")[2]] || ""}工作台`
    : {
        "/overview": "经营总览",
        "/office": "虚拟办公室",
        "/tasks": "任务中心",
        "/new-task": "交代任务",
        "/approvals": "审批中心",
        "/knowledge": "知识与素材",
        "/training": "培训中心",
        "/connections": "数据连接",
        "/plugins": "插件中心",
        "/settings": "企业设置",
      }[location.pathname] || "任务详情";
  async function logout() {
    try {
      await api("/auth/logout", { method: "POST" });
    } finally {
      setAuth(null);
      setCsrf("");
    }
  }
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Link className="brand" to="/office">
          <span className="brand-icon">
            <Network size={23} />
          </span>
          <span>
            LinkStar<small>AI OFFICE</small>
          </span>
        </Link>
        <div className="workspace-label">
          <span className="workspace-avatar">L</span>
          <div>
            <strong>LinkStar 工作空间</strong>
            <small>企业本地办公室</small>
          </div>
          <ChevronDown size={14} />
        </div>
        <Link className="primary new-task-button" to="/new-task">
          <Plus size={18} />
          交代新任务<span>↗</span>
        </Link>
        <nav aria-label="主导航">
          {navigation
            .filter(
              (item) =>
                item.to !== "/overview" || auth.membership.role === "owner",
            )
            .map((item) => (
              <NavLink key={item.to} to={item.to}>
                <item.icon size={18} />
                {item.title}
                {item.to === "/approvals" && pending > 0 && (
                  <b className="nav-count">{pending}</b>
                )}
              </NavLink>
            ))}
          <span className="nav-heading">业务工作台</span>
          {workbenches.map((item) => (
            <NavLink key={item.key} to={`/workbench/${item.key}`}>
              <item.icon size={18} />
              {item.title}
              <i style={{ background: departmentColor[item.key] }} />
            </NavLink>
          ))}
          <span className="nav-heading">团队与资源</span>
          <NavLink to="/knowledge">
            <BookOpen size={18} />
            知识与素材
          </NavLink>
          <NavLink to="/training">
            <GraduationCap size={18} />
            培训中心
          </NavLink>
          <NavLink to="/connections">
            <Network size={18} />
            数据连接
          </NavLink>
          <NavLink to="/plugins">
            <Puzzle size={18} />
            插件中心
          </NavLink>
          <NavLink to="/settings">
            <Settings size={18} />
            企业设置
          </NavLink>
        </nav>
        <div className="sidebar-bottom">
          <div className="local-card">
            <ShieldCheck size={18} />
            <div>
              <strong>本地工作空间</strong>
              <small>外部模型与执行未开放</small>
            </div>
          </div>
          <button onClick={logout} className="user-button">
            <span className="user-avatar">
              {auth.user.login.slice(0, 1).toUpperCase()}
            </span>
            <span>
              <strong>{auth.user.login}</strong>
              <small>
                {auth.membership.role === "owner"
                  ? "企业负责人"
                  : String(auth.membership.role)}
              </small>
            </span>
            <LogOut size={16} />
          </button>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <div className="breadcrumb">
            工作空间
            <ChevronRight size={14} />
            <strong>{title}</strong>
          </div>
          <div className="topbar-right">
            <Mode />
            <Link
              className="icon-button"
              to="/approvals"
              aria-label={`查看待处理审批，共 ${pending} 项`}
            >
              <Bell size={18} />
              {pending > 0 && <i />}
            </Link>
            <a
              href="/api/docs"
              target="_blank"
              rel="noreferrer"
              className="icon-button"
              aria-label="打开 API 文档"
            >
              <CircleHelp size={18} />
            </a>
          </div>
        </header>
        <main className="page-content">
          <Routes>
            <Route
              path="/overview"
              element={<BusinessOverview generation={generation} />}
            />
            <Route path="/" element={<Navigate to="/office" replace />} />
            <Route
              path="/office"
              element={
                <Office
                  snapshot={office.data}
                  error={office.error}
                  refresh={refresh}
                  generation={generation}
                  connection={connection}
                />
              }
            />
            <Route
              path="/new-task"
              element={<NewTask refresh={refresh} auth={auth} />}
            />
            <Route
              path="/tasks"
              element={<Tasks generation={generation} refresh={refresh} />}
            />
            <Route
              path="/tasks/:id"
              element={
                <TaskDetails generation={generation} refresh={refresh} />
              }
            />
            <Route
              path="/approvals"
              element={<Approvals generation={generation} refresh={refresh} />}
            />
            <Route
              path="/workbench/:department"
              element={<Workbench generation={generation} />}
            />
            <Route
              path="/employees/:id"
              element={<EmployeePage snapshot={office.data} />}
            />
            <Route path="/knowledge" element={<Knowledge />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route
              path="/plugins"
              element={
                <PluginCenter
                  auth={auth}
                  generation={generation}
                  refresh={refresh}
                />
              }
            />
            <Route path="/training" element={<FuturePage kind="training" />} />
            <Route
              path="/connections"
              element={<Navigate to="/plugins?kind=connector" replace />}
            />
            <Route
              path="*"
              element={
                <Empty
                  title="页面不存在"
                  description="请从左侧导航继续访问。"
                />
              }
            />
          </Routes>
        </main>
        <footer className="app-footer">
          <span>
            <i
              className={
                office.data?.worker_online ? "online-dot" : "offline-dot"
              }
            />
            {office.data?.worker_online ? "执行服务在线" : "执行服务离线"}
            <span className="footer-divider">/</span>
            {connection}
          </span>
          <span>
            本地存储 · Asia/Shanghai <span className="footer-divider">/</span>{" "}
            LinkStar AI Office · M1 开发版
          </span>
        </footer>
      </div>
    </div>
  );
}

function PageHeading({
  eyebrow,
  title,
  description,
  children,
}: {
  eyebrow: string;
  title: string;
  description: string;
  children?: ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        <span className="eyebrow">{eyebrow}</span>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      <div className="heading-actions">{children}</div>
    </div>
  );
}

function Office({
  snapshot,
  error,
  refresh,
  generation,
  connection,
}: {
  snapshot: Snapshot | null;
  error: string;
  refresh: () => void;
  generation: number;
  connection: string;
}) {
  const [view, setView] = useState<"scene" | "list">(() =>
    window.matchMedia("(max-width: 800px)").matches ? "list" : "scene",
  );
  const [filter, setFilter] = useState("all");
  const [zoom, setZoom] = useState(100);
  const [selected, setSelected] = useState<Agent | null>(null);
  const recent = useResource<TaskPage>("/tasks?limit=4", generation);
  const liveSelected =
    snapshot?.agents.find((a) => a.id === selected?.id) || null;
  if (error) return <ErrorBox message={error} retry={refresh} />;
  if (!snapshot) return <Loading />;
  const counts = snapshot.counters;
  const stats = [
    {
      label: "团队岗位",
      value: snapshot.agents.length,
      unit: "位",
      icon: Users,
      detail: `${snapshot.departments.length} 个部门协同`,
    },
    {
      label: "正在推进",
      value: (counts.running || 0) + (counts.queued || 0),
      unit: "项",
      icon: Sparkles,
      detail: `${counts.queued || 0} 项任务排队中`,
    },
    {
      label: "等待你的决定",
      value: (counts.in_review || 0) + (counts.waiting_approval || 0),
      unit: "项",
      icon: ClipboardCheck,
      detail: "验收成果，推动下一步",
    },
    {
      label: "已验收成果",
      value: counts.succeeded || 0,
      unit: "项",
      icon: Check,
      detail: "来自真实任务记录",
    },
  ];
  return (
    <>
      <PageHeading
        eyebrow="YOUR AI WORKSPACE"
        title="让团队的每一步，看得见。"
        description="交代目标，让四个部门协同推进。你掌握方向，团队专注执行。"
      >
        <button className="secondary" onClick={refresh}>
          <RefreshCw size={15} />
          刷新
        </button>
        <Link className="primary" to="/new-task">
          <Plus size={17} />
          交代任务
        </Link>
      </PageHeading>
      <div className="stats-grid">
        {stats.map((stat, i) => (
          <div className="stat-card" key={stat.label}>
            <div>
              <span>{stat.label}</span>
              <span className={`stat-icon stat-icon-${i}`}>
                <stat.icon size={17} />
              </span>
            </div>
            <strong>
              {stat.value}
              <small>{stat.unit}</small>
            </strong>
            <p>{stat.detail}</p>
          </div>
        ))}
      </div>
      <div className="office-layout">
        <section className="office-panel panel">
          <div className="panel-toolbar">
            <div className="tabs" aria-label="部门筛选">
              {[["all", "全部部门"], ...Object.entries(departmentLabel)].map(
                ([key, name]) => (
                  <button
                    key={key}
                    onClick={() => setFilter(key)}
                    className={filter === key ? "active" : ""}
                  >
                    {name}
                  </button>
                ),
              )}
            </div>
            <div className="view-switch" aria-label="办公室视图">
              <button
                onClick={() => setView("scene")}
                className={view === "scene" ? "active" : ""}
                aria-label="场景视图"
              >
                <LayoutGrid size={16} />
              </button>
              <button
                onClick={() => setView("list")}
                className={view === "list" ? "active" : ""}
                aria-label="列表视图"
              >
                <List size={17} />
              </button>
            </div>
          </div>
          <div className="scene-heading">
            <span>
              <i
                className={
                  snapshot.worker_online ? "online-dot" : "offline-dot"
                }
              />
              {snapshot.worker_online ? "团队已就位" : "执行服务未连接"}
              <small>{connection} · 点击员工查看工作</small>
            </span>
            <span className="scene-tag">LINKSTAR / OFFICE 01</span>
          </div>
          {view === "scene" ? (
            <OfficeScene
              snapshot={snapshot}
              selected={liveSelected}
              onSelect={setSelected}
              filter={filter}
              zoom={zoom}
              onDepartment={setFilter}
            />
          ) : (
            <div className="agent-grid">
              {snapshot.agents
                .filter((a) => filter === "all" || a.department_key === filter)
                .map((agent) => (
                  <button
                    className={`agent-card ${selected?.id === agent.id ? "selected" : ""}`}
                    key={agent.id}
                    onClick={() => setSelected(agent)}
                  >
                    <span
                      className="avatar"
                      style={
                        {
                          "--dept": departmentColor[agent.department_key],
                        } as React.CSSProperties
                      }
                    >
                      {agent.name.slice(0, 1)}
                    </span>
                    <strong>{agent.name}</strong>
                    <small>{departmentLabel[agent.department_key]}</small>
                    <Status status={agent.status} />
                  </button>
                ))}
            </div>
          )}
          <div className="scene-footer">
            <div className="legend">
              <span>
                <i className="online-dot" />
                工作 / 待命
              </span>
              <span>
                <i className="amber-dot" />
                等待 / 验收
              </span>
              <span>
                <i className="offline-dot" />
                离线 / 需处理
              </span>
            </div>
            <div className="zoom-controls">
              <button
                aria-label="缩小办公室"
                disabled={zoom <= 80}
                onClick={() => setZoom((z) => z - 10)}
              >
                <ZoomOut size={16} />
              </button>
              <button onClick={() => setZoom(100)} aria-label="重置缩放">
                {zoom}%
              </button>
              <button
                aria-label="放大办公室"
                disabled={zoom >= 140}
                onClick={() => setZoom((z) => z + 10)}
              >
                <ZoomIn size={16} />
              </button>
            </div>
          </div>
        </section>
        <aside className="activity-panel panel">
          {liveSelected ? (
            <>
              <div className="side-heading">
                <h3>员工档案</h3>
                <button
                  className="icon-button"
                  onClick={() => setSelected(null)}
                  aria-label="关闭员工档案"
                >
                  <X size={17} />
                </button>
              </div>
              <div className="employee-profile">
                <span
                  className="avatar large"
                  style={
                    {
                      "--dept": departmentColor[liveSelected.department_key],
                    } as React.CSSProperties
                  }
                >
                  {liveSelected.name.slice(0, 1)}
                </span>
                <h3>{liveSelected.name}</h3>
                <span>{departmentLabel[liveSelected.department_key]}部</span>
                <Status status={liveSelected.status} />
              </div>
              <dl className="employee-facts">
                <div>
                  <dt>直属主管</dt>
                  <dd>
                    {snapshot.agents.find(
                      (a) => a.id === liveSelected.supervisor_id,
                    )?.name || "真人部门负责人"}
                  </dd>
                </div>
                <div>
                  <dt>模型模式</dt>
                  <dd>演示模型</dd>
                </div>
                <div>
                  <dt>排队任务</dt>
                  <dd>{liveSelected.counters.queued || 0} 项</dd>
                </div>
                <div>
                  <dt>真人负责人</dt>
                  <dd>尚未配置</dd>
                </div>
              </dl>
              <div className="employee-current">
                <span className="eyebrow">CURRENT TASK</span>
                {liveSelected.current_task ? (
                  <Link to={`/tasks/${liveSelected.current_task.id}`}>
                    {liveSelected.current_task.goal}
                    <ArrowRight size={16} />
                  </Link>
                ) : (
                  <p>当前没有进行中的任务</p>
                )}
              </div>
              <div className="tool-list">
                <small>允许工具</small>
                {liveSelected.tools.map((t) => (
                  <code key={t}>{t}</code>
                ))}
              </div>
              <Link
                className="primary full"
                to={`/new-task?template=${Object.keys(templateLabel).find((k) => k.startsWith(liveSelected.department_key === "content" ? "content" : liveSelected.department_key)) || "content_package"}`}
              >
                <Plus size={16} />
                交代任务
              </Link>
              <Link
                className="secondary full"
                to={`/training?agent=${liveSelected.id}`}
              >
                <GraduationCap size={16} />
                岗位培训
              </Link>
            </>
          ) : (
            <>
              <div className="side-heading">
                <h3>
                  工作动态 <span className="live-mark">LIVE</span>
                </h3>
                <Clock3 size={16} />
              </div>
              <p className="side-description">每份工作，都有清晰的去向。</p>
              <div className="activity-list">
                {recent.data?.items.length ? (
                  recent.data.items.map((task) => (
                    <Link to={`/tasks/${task.id}`} key={task.id}>
                      <span
                        className="activity-dot"
                        style={{
                          background: departmentColor[task.department_key],
                        }}
                      />
                      <div>
                        <small>
                          {departmentLabel[task.department_key]} ·{" "}
                          {dateTime(task.updated_at)}
                        </small>
                        <p>{task.goal}</p>
                        <Status status={task.status} />
                      </div>
                      <ChevronRight size={14} />
                    </Link>
                  ))
                ) : (
                  <div className="side-empty">
                    团队正在等待第一项任务。
                    <br />
                    从一个具体目标开始吧。
                  </div>
                )}
              </div>
              <div className="side-tip">
                <Sparkles size={17} />
                <strong>一个清晰目标，就是好的开始</strong>
                <p>
                  试试“为产品准备 30 秒西语脚本”，团队会把工作拆成可追踪的步骤。
                </p>
                <Link to="/new-task">
                  创建第一项任务
                  <ArrowRight size={14} />
                </Link>
              </div>
            </>
          )}
        </aside>
      </div>
      <div className="section-heading">
        <h2>从一个目标开始</h2>
        <span>四个部门，连接每个业务环节</span>
      </div>
      <div className="quick-grid">
        {workbenches.map((w, i) => (
          <Link
            key={w.key}
            to={`/new-task?template=${Object.keys(templateLabel)[i]}`}
          >
            <span
              style={{
                background: departmentColor[w.key] + "16",
                color: departmentColor[w.key],
              }}
            >
              <w.icon size={21} />
            </span>
            <div>
              <strong>{Object.values(templateLabel)[i]}</strong>
              <small>
                {
                  [
                    "从产品资料到可交付制作包",
                    "从筛选条件到候选名单",
                    "可复核公式与成本假设",
                    "从报表指标到测试建议",
                  ][i]
                }
              </small>
            </div>
            <ArrowRight size={16} />
          </Link>
        ))}
      </div>
    </>
  );
}

function NewTask({ refresh, auth }: { refresh: () => void; auth: Auth }) {
  const [params] = useSearchParams();
  const requested = params.get("template");
  const initial =
    requested && requested in templateLabel
      ? (requested as TaskCreate["template_key"])
      : "content_package";
  const [template, setTemplate] = useState<TaskCreate["template_key"]>(initial);
  const [goal, setGoal] = useState("");
  const [language, setLanguage] = useState("es-US");
  const [product, setProduct] = useState("dashcam");
  const [duration, setDuration] = useState(30);
  const [limit, setLimit] = useState(20);
  const [scenario, setScenario] = useState("normal");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();
  const plugins = useResource<PluginPage>("/plugins");
  const [strategyId, setStrategyId] = useState(params.get("strategy") || "");
  const [connectorId, setConnectorId] = useState("source.synthetic");
  const [strategyConfig, setStrategyConfig] = useState<Record<string, unknown>>(
    {},
  );
  const strategies =
    plugins.data?.items.filter(
      (p) => p.manifest.kind === "strategy" && p.template_key === template,
    ) || [];
  const strategy =
    strategies.find((p) => p.manifest.id === strategyId) ||
    strategies.find((p) => p.is_default) ||
    strategies[0];
  const connectors =
    plugins.data?.items.filter(
      (p) =>
        p.manifest.kind === "connector" &&
        strategy?.manifest.capabilities.every((c) =>
          p.manifest.capabilities.includes(c),
        ),
    ) || [];
  const connector =
    connectors.find((p) => p.manifest.id === connectorId) || connectors[0];
  const properties = (strategy?.parameters_schema?.properties || {}) as Record<
    string,
    {
      title?: string;
      description?: string;
      default?: unknown;
      pattern?: string;
    }
  >;
  useEffect(() => {
    const properties = (strategy?.parameters_schema?.properties ||
      {}) as Record<string, { default?: unknown }>;
    setStrategyConfig(
      Object.fromEntries(
        Object.entries(properties).map(([key, value]) => [
          key,
          value.default ?? "",
        ]),
      ),
    );
    key.current = crypto.randomUUID();
  }, [strategy?.manifest.id]);
  const key = useRef(crypto.randomUUID());
  useEffect(() => {
    const before = (e: BeforeUnloadEvent) => {
      if (goal.trim()) e.preventDefault();
    };
    window.addEventListener("beforeunload", before);
    const leave = (e: MouseEvent) => {
      const link = (e.target as Element).closest?.("a[href]");
      if (!goal.trim() || !link) return;
      const next = new URL(link.getAttribute("href")!, window.location.href);
      if (
        next.href !== window.location.href &&
        !window.confirm("任务草稿尚未提交，确定离开吗？")
      ) {
        e.preventDefault();
        e.stopPropagation();
      }
    };
    document.addEventListener("click", leave, true);
    return () => {
      window.removeEventListener("beforeunload", before);
      document.removeEventListener("click", leave, true);
    };
  }, [goal]);
  async function submit(e: FormEvent) {
    e.preventDefault();
    if (pending) return;
    setPending(true);
    setError("");
    try {
      const input = {
        language,
        product_key: product,
        duration_seconds: duration,
        candidate_limit: limit,
        simulate_failure: scenario === "failure",
        missing_language: scenario === "missing",
      };
      const task = await api<Task>("/tasks", {
        method: "POST",
        headers: { "Idempotency-Key": key.current },
        body: JSON.stringify({
          template_key: template,
          goal,
          input,
          strategy_id: strategy?.manifest.id,
          connector_id: connector?.manifest.id,
          strategy_config: strategyConfig,
        }),
      });
      setGoal("");
      refresh();
      navigate(`/tasks/${task.id}`);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setPending(false);
    }
  }
  function edit() {
    key.current = crypto.randomUUID();
  }
  return (
    <>
      <PageHeading
        eyebrow="A NEW BEGINNING"
        title="下一步，想让团队做什么？"
        description="给出目标与必要资料，工作会从这里开始。"
      />
      <div className="task-composer panel">
        <div className="composer-top">
          <span className="sparkle-box">
            <Sparkles size={22} />
          </span>
          <div>
            <h2>交代一项具体任务</h2>
            <p>描述交付物、目标受众和限制条件，会更容易得到合适的成果。</p>
          </div>
          <Mode />
        </div>
        {error && <ErrorBox message={error} />}
        {plugins.error && <ErrorBox message={plugins.error} />}
        <form onSubmit={submit} onChange={edit}>
          <label className="sr-only" htmlFor="goal">
            任务目标
          </label>
          <textarea
            id="goal"
            value={goal}
            onChange={(e) => setGoal(e.target.value)}
            minLength={3}
            maxLength={4000}
            required
            placeholder="例如：为行车记录仪准备一份 30 秒西语短视频制作资料包，采用第一人称视角，不添加未经确认的产品参数。"
          />
          <div className="composer-fields">
            <label>
              工作流程
              <select
                value={template}
                onChange={(e) =>
                  setTemplate(e.target.value as TaskCreate["template_key"])
                }
              >
                {Object.entries(templateLabel).map(([key, label]) => (
                  <option key={key} value={key}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              目标语言
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
              >
                <option value="es-US">美国西语</option>
                <option value="en-US">美国英语</option>
                <option value="zh-CN">简体中文</option>
              </select>
            </label>
            {template === "content_package" ? (
              <>
                <label>
                  演示产品
                  <select
                    value={product}
                    onChange={(e) => setProduct(e.target.value)}
                  >
                    <option value="dashcam">四摄行车记录仪 · 待确认</option>
                    <option value="organizer">车载收纳盒 · 待确认</option>
                    <option value="mount">车载手机支架 · 待确认</option>
                  </select>
                </label>
                <label>
                  时长（秒）
                  <input
                    type="number"
                    min={6}
                    max={120}
                    value={duration}
                    onChange={(e) => setDuration(Number(e.target.value))}
                  />
                </label>
              </>
            ) : template === "bd_shortlist" ? (
              <label>
                候选人数上限
                <input
                  type="number"
                  min={1}
                  max={100}
                  value={limit}
                  onChange={(e) => setLimit(Number(e.target.value))}
                />
              </label>
            ) : (
              <div className="field-note">
                使用已入库的合成
                {template === "ads_analysis" ? "30 天广告记录" : "产品成本表"}
                ，不连接真实平台。
              </div>
            )}
          </div>
          <div className="composer-fields">
            <label>
              业务策略
              <select
                value={strategy?.manifest.id || ""}
                onChange={(e) => setStrategyId(e.target.value)}
                required
              >
                <option value="" disabled>
                  请选择策略
                </option>
                {strategies.map((p) => (
                  <option
                    key={p.manifest.id}
                    value={p.manifest.id}
                    disabled={!p.enabled}
                  >
                    {p.manifest.name}
                    {p.enabled ? "" : "（已停用）"}
                  </option>
                ))}
              </select>
            </label>
            <label>
              数据连接
              <select
                value={connector?.manifest.id || ""}
                onChange={(e) => setConnectorId(e.target.value)}
                required
              >
                <option value="" disabled>
                  没有兼容的数据连接
                </option>
                {connectors.map((p) => (
                  <option
                    key={p.manifest.id}
                    value={p.manifest.id}
                    disabled={!p.enabled}
                  >
                    {p.manifest.name}
                    {p.enabled ? "" : "（已停用）"}
                  </option>
                ))}
              </select>
            </label>
          </div>
          {strategy && (
            <p className="composer-plugin-note">
              {strategy.manifest.description} · v{strategy.manifest.version}
            </p>
          )}
          {Object.keys(properties).length > 0 && (
            <div className="plugin-parameters">
              {Object.entries(properties).map(([name, schema]) => (
                <label key={name}>
                  {schema.title || name}
                  <input
                    required
                    value={String(strategyConfig[name] ?? schema.default ?? "")}
                    pattern={schema.pattern}
                    onChange={(e) =>
                      setStrategyConfig((old) => ({
                        ...old,
                        [name]: e.target.value,
                      }))
                    }
                  />
                  <small>{schema.description}</small>
                </label>
              ))}
            </div>
          )}
          {plugins.loading && (
            <p className="composer-plugin-note">正在读取可用策略…</p>
          )}
          {(!strategy?.enabled || !connector?.enabled) && !plugins.loading && (
            <p className="composer-plugin-note">
              当前策略或数据连接不可用，请选择其他插件，或前往
              <Link to="/plugins">插件中心</Link>启用。
            </p>
          )}
          <details className="advanced">
            <summary>演示场景与执行范围</summary>
            <label>
              场景
              <select
                value={scenario}
                onChange={(e) => setScenario(e.target.value)}
              >
                <option value="normal">正常演示</option>
                <option value="missing">缺少语言资料 → 补充后继续</option>
                <option value="failure">首次执行失败 → 人工重试恢复</option>
              </select>
            </label>
            <p>
              仅使用本地合成记录和演示模型。外部模型、发送、发布与预算调整均未开放。文件上传及用户文件业务分析将在
              M2 接入此任务流程。
            </p>
          </details>
          <div className="composer-submit">
            <span>
              <ShieldCheck size={16} />
              资料保存在本地 · 成果需真人验收
            </span>
            <button
              className="primary"
              disabled={
                pending ||
                !auth.permissions.create_tasks ||
                !strategy?.enabled ||
                !connector?.enabled ||
                !!plugins.error
              }
            >
              {pending ? (
                <Loader2 size={17} className="spin" />
              ) : (
                <Send size={17} />
              )}
              交给团队
            </button>
          </div>
        </form>
      </div>
      <div className="section-heading">
        <h2>也可以从这些任务开始</h2>
        <span>点击只填入草稿，不会立即执行</span>
      </div>
      <div className="suggestion-grid">
        {Object.entries(templateLabel).map(([key, label], i) => (
          <button
            key={key}
            onClick={() => {
              setTemplate(key as TaskCreate["template_key"]);
              setGoal(
                [
                  "为演示产品准备 30 秒西语脚本与制作资料包，参数待企业确认。",
                  "筛选美国西语汽车类达人，输出候选名单和待人工确认的邀约草稿。",
                  "对比演示产品成本，列明贡献利润公式和所有缺失字段。",
                  "分析 30 天合成广告报表，核对聚合指标并提出待验证的实验建议。",
                ][i],
              );
              edit();
            }}
          >
            <span className="suggestion-number">0{i + 1}</span>
            <strong>{label}</strong>
            <ArrowRight size={18} />
          </button>
        ))}
      </div>
    </>
  );
}

function TaskRows({ tasks }: { tasks: Task[] }) {
  return (
    <div className="table-scroll">
      <table className="task-table">
        <thead>
          <tr>
            <th>任务</th>
            <th>部门</th>
            <th>状态</th>
            <th>来源</th>
            <th>更新时间</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {tasks.map((task) => (
            <tr key={task.id}>
              <td>
                <Link to={`/tasks/${task.id}`}>
                  <span
                    className="task-row-icon"
                    style={{ color: departmentColor[task.department_key] }}
                  >
                    <FileText size={18} />
                  </span>
                  <strong>{task.goal}</strong>
                </Link>
              </td>
              <td>{departmentLabel[task.department_key]}</td>
              <td>
                <Status status={task.status} />
              </td>
              <td>
                <span className="small-mode">演示</span>
              </td>
              <td className="muted">{dateTime(task.updated_at)}</td>
              <td>
                <Link
                  to={`/tasks/${task.id}`}
                  aria-label={`查看任务：${task.goal}`}
                >
                  <ChevronRight size={16} />
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Tasks({
  generation,
  refresh,
}: {
  generation: number;
  refresh: () => void;
}) {
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [cursor, setCursor] = useState("0");
  const result = useResource<TaskPage>(
    `/tasks?status=${status}&q=${encodeURIComponent(query)}&cursor=${cursor}`,
    generation,
  );
  return (
    <>
      <PageHeading
        eyebrow="WORK IN MOTION"
        title="每项任务，都有进展可循。"
        description="从目标到交付，查看每一步、每份成果和每个待办。"
      >
        <Link className="primary" to="/new-task">
          <Plus size={17} />
          新建任务
        </Link>
      </PageHeading>
      <section className="panel">
        <div className="list-toolbar">
          <div className="tabs">
            {[
              ["", "全部任务"],
              ["running", "工作中"],
              ["in_review", "待验收"],
              ["succeeded", "已完成"],
              ["failed", "需处理"],
            ].map(([key, label]) => (
              <button
                className={status === key ? "active" : ""}
                key={key}
                onClick={() => {
                  setStatus(key);
                  setCursor("0");
                }}
              >
                {label}
              </button>
            ))}
          </div>
          <form
            className="search-field"
            onSubmit={(e) => {
              e.preventDefault();
              setQuery(search);
              setCursor("0");
            }}
          >
            <Search size={16} />
            <input
              aria-label="搜索任务"
              placeholder="搜索任务，按回车确认"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </form>
        </div>
        {result.error ? (
          <ErrorBox message={result.error} retry={refresh} />
        ) : result.loading ? (
          <Loading />
        ) : result.data?.items.length ? (
          <TaskRows tasks={result.data.items} />
        ) : (
          <Empty
            title="这里还没有任务"
            description="交代一个具体目标，团队会在这里记录工作进展。"
          >
            <Link to="/new-task" className="primary">
              <Plus size={16} />
              交代任务
            </Link>
          </Empty>
        )}
        <div className="pagination">
          <span>每页最多 25 项 · 以服务器任务记录为准</span>
          <div>
            {cursor !== "0" && (
              <button className="secondary" onClick={() => setCursor("0")}>
                返回首页
              </button>
            )}
            {result.data?.next_cursor && (
              <button
                className="secondary"
                onClick={() => setCursor(result.data!.next_cursor!)}
              >
                下一页
                <ArrowRight size={14} />
              </button>
            )}
          </div>
        </div>
      </section>
    </>
  );
}

function ApprovalButtons({
  approval,
  refresh,
}: {
  approval: Approval;
  refresh: () => void;
}) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  async function decide(decision: "approve" | "reject") {
    setPending(true);
    setError("");
    try {
      await api(`/approvals/${approval.id}/decision`, {
        method: "POST",
        body: JSON.stringify({
          decision,
          expected_revision: approval.revision,
          payload_hash: approval.payload_hash,
          comment: "",
        }),
      });
      refresh();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setPending(false);
    }
  }
  return (
    <div className="approval-action">
      {error && <ErrorBox message={error} />}
      <Link
        className="secondary"
        to={`/tasks/${approval.task_id}?tab=artifacts`}
      >
        查看成果
      </Link>
      {approval.can_decide ? (
        <>
          <button
            className="secondary"
            disabled={pending}
            onClick={() => decide("reject")}
          >
            退回
          </button>
          <button
            className="primary"
            disabled={pending}
            onClick={() => decide("approve")}
          >
            <Check size={16} />
            通过验收
          </button>
        </>
      ) : (
        <small>当前角色无验收权限</small>
      )}
    </div>
  );
}

function Approvals({
  generation,
  refresh,
}: {
  generation: number;
  refresh: () => void;
}) {
  const result = useResource<ApprovalPage>("/approvals", generation);
  return (
    <>
      <PageHeading
        eyebrow="YOUR DECISION MATTERS"
        title="把关成果，推动下一步。"
        description="每次验收都绑定当前成果版本；通过草稿不代表已执行外部动作。"
      />
      {result.error ? (
        <ErrorBox message={result.error} retry={refresh} />
      ) : result.loading ? (
        <Loading />
      ) : result.data?.items.length ? (
        <div className="approval-list">
          {result.data.items.map((a) => (
            <article className="approval-card panel" key={a.id}>
              <div
                className="approval-icon"
                style={{
                  color: departmentColor[a.department_key],
                  background: departmentColor[a.department_key] + "15",
                }}
              >
                <ClipboardCheck size={25} />
              </div>
              <div className="approval-body">
                <span className="eyebrow">
                  {departmentLabel[a.department_key]} · 成果验收
                </span>
                <h3>{a.title}</h3>
                <p>{a.goal}</p>
                <small>
                  有效期至 {dateTime(a.expires_at)} · 合成数据 / 演示模型
                </small>
              </div>
              <ApprovalButtons approval={a} refresh={refresh} />
            </article>
          ))}
        </div>
      ) : (
        <section className="panel">
          <Empty
            icon={<Check size={28} />}
            title="待办已清空"
            description="新的成果准备好后，会在这里等待你的验收。"
          />
        </section>
      )}
    </>
  );
}

function ArtifactContent({ artifact }: { artifact: Artifact }) {
  const content = artifact.content as Record<string, any>;
  return (
    <article className="artifact-block">
      <div className="section-heading">
        <h3>{artifact.title}</h3>
        <span>
          v{artifact.version} ·{" "}
          {artifact.status === "accepted" ? "已验收" : "草稿"}
        </span>
      </div>
      <div className="artifact-notice">
        演示模型 +
        合成数据。内容、推荐与措辞需人工确认；未执行发布、发送或视频生成。
      </div>
      {content.shots && (
        <div className="shot-grid">
          {content.shots.map((shot: any) => (
            <div key={shot.shot_id}>
              <span>
                {shot.shot_id}
                <small>
                  {shot.start_sec}–{shot.end_sec}s
                </small>
              </span>
              <h4>{shot.visual}</h4>
              <p>{shot.dialogue}</p>
              <small>
                {shot.camera} · {shot.action}
              </small>
            </div>
          ))}
        </div>
      )}
      {content.candidates && (
        <div className="candidate-list">
          <p>
            请求 {content.requested} 人，实际匹配 {content.actual} 人。
            {content.reason}
          </p>
          {content.candidates.map((c: any) => (
            <div key={c.creator_id}>
              <strong>@{c.handle}</strong>
              <span>{c.matched_filters.join(" · ")}</span>
              <p>{c.draft}</p>
              <small>未发送 · 合作条件待确认 · 来源 {c.evidence_refs[0]}</small>
            </div>
          ))}
        </div>
      )}
      {content.results && (
        <div className="metric-results">
          {content.results.map((r: any) => (
            <div key={r.key}>
              <strong>{r.title}</strong>
              <span>
                {r.status === "complete"
                  ? `${r.currency} ${r.ad_cost_ceiling_per_order ?? r.unit_contribution_before_ads}`
                  : "资料不完整"}
              </span>
              <small>
                {"ad_cost_ceiling_per_order" in r
                  ? "单单广告成本上限"
                  : "广告前单位贡献利润"}
              </small>
              {"target_contribution" in r && (
                <p>
                  目标单件贡献利润：{r.currency} {r.target_contribution}
                  {r.target_feasible_before_ads === false &&
                    " · 目标不可达，广告前贡献已低于目标"}
                </p>
              )}
              {r.missing_fields?.length > 0 && (
                <p>待补充：{r.missing_fields.join(", ")}</p>
              )}
            </div>
          ))}
          <p>{content.assumptions}</p>
          {content.notice && <p>{content.notice}</p>}
          <code>{content.formula}</code>
        </div>
      )}
      {content.summaries && (
        <div className="metric-results">
          {content.summaries.map((r: any, i: number) => (
            <div key={i}>
              <strong>聚合 ROAS</strong>
              <span>{r.roas === null ? "—" : Number(r.roas).toFixed(2)}</span>
              <small>
                {r.currency} · {r.source_timezone} · {r.attribution_window}
              </small>
              <p>
                花费 {r.spend} / 归因收入 {r.attributed_revenue}
              </p>
            </div>
          ))}
          <p>{content.notes?.join(" ")}</p>
        </div>
      )}
      <details className="raw-output">
        <summary>查看完整结构化内容与来源</summary>
        <pre>{JSON.stringify(content, null, 2)}</pre>
      </details>
      <div className="download-row">
        {artifact.files.map((file) => (
          <a
            className="secondary"
            key={file.id}
            href={`/api/v1/files/${file.id}/download`}
          >
            <ArrowDownToLine size={16} />
            {file.original_name.endsWith(".json")
              ? "下载 JSON"
              : "下载制作资料 Markdown"}
            <small>{Math.ceil(file.size_bytes / 1024)} KB</small>
          </a>
        ))}
      </div>
    </article>
  );
}

function TaskDetails({
  generation,
  refresh,
}: {
  generation: number;
  refresh: () => void;
}) {
  const id = useLocation().pathname.split("/")[2];
  const [taskParams] = useSearchParams();
  const requestedTab = taskParams.get("tab");
  const [tab, setTab] = useState(
    requestedTab === "artifacts" ? "artifacts" : "steps",
  );
  useEffect(() => {
    setTab(requestedTab === "artifacts" ? "artifacts" : "steps");
  }, [id, requestedTab]);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [language, setLanguage] = useState("es-US");
  const result = useResource<TaskDetail>(`/tasks/${id}`, generation);
  const events = useResource<{
    items: {
      id: string;
      cursor: number;
      type: string;
      payload: Record<string, any>;
      occurred_at: string;
    }[];
    next_cursor: string | null;
  }>(`/tasks/${id}/events`, generation);
  async function act(action: string) {
    setPending(true);
    setError("");
    try {
      await api(`/tasks/${id}/${action}`, {
        method: "POST",
        body: JSON.stringify({
          expected_revision: result.data!.task.revision,
          ...(action === "input" ? { input: { language } } : {}),
        }),
      });
      refresh();
    } catch (err) {
      setError((err as Error).message);
      refresh();
    } finally {
      setPending(false);
    }
  }
  if (result.error) return <ErrorBox message={result.error} retry={refresh} />;
  if (!result.data) return <Loading />;
  const { task, runs, artifacts, approvals, allowed_actions } = result.data;
  const run = runs[runs.length - 1];
  return (
    <>
      <Link to="/tasks" className="back-link">
        ← 返回任务中心
      </Link>
      <PageHeading
        eyebrow={`${departmentLabel[task.department_key]} / TASK`}
        title={task.goal}
        description={`创建于 ${dateTime(task.created_at)} · ${task.id.slice(0, 8)} · 配置 ${task.config_snapshot_refs.agent_config_id?.slice(0, 8)}`}
      >
        <Status status={task.status} />
        {allowed_actions.cancel && (
          <button
            className="secondary"
            disabled={pending}
            onClick={() => act("cancel")}
          >
            取消任务
          </button>
        )}
        {allowed_actions.retry && (
          <button
            className="primary"
            disabled={pending}
            onClick={() => act("retry")}
          >
            <RefreshCw size={16} />
            重试失败节点
          </button>
        )}
      </PageHeading>
      {error && <ErrorBox message={error} />}
      <div className="task-mode-banner">
        <Mode />
        <span>
          <ShieldCheck size={15} />
          数据不外发 · 不执行外部动作
        </span>
        <span>费用：未配置计价</span>
      </div>
      {task.execution_plan && (
        <div className="plugin-task-summary">
          本次方法：{task.execution_plan.strategy.name} · v
          {task.execution_plan.strategy.version}　资料：
          {task.execution_plan.connector.name} · v
          {task.execution_plan.connector.version}
          {task.execution_plan.legacy_adopted && " · 从旧任务接续"}
        </div>
      )}
      {task.blocked_reason && (
        <div
          className={
            task.status === "waiting_input"
              ? "input-request panel"
              : "error-box"
          }
        >
          <strong>
            {task.status === "waiting_input"
              ? "需要你补充资料"
              : "任务需要处理"}
          </strong>
          <p>{task.blocked_reason}</p>
          {allowed_actions.input && (
            <div className="inline-form">
              <label>
                确认目标语言
                <select
                  value={language}
                  onChange={(e) => setLanguage(e.target.value)}
                >
                  <option value="es-US">美国西语</option>
                  <option value="en-US">美国英语</option>
                  <option value="zh-CN">简体中文</option>
                </select>
              </label>
              <button
                disabled={pending}
                className="primary"
                onClick={() => act("input")}
              >
                补充并继续
              </button>
            </div>
          )}
        </div>
      )}
      <section className="panel task-detail-panel">
        <div className="tabs detail-tabs">
          {[
            ["steps", "执行步骤"],
            ["artifacts", `成果 ${artifacts.length}`],
            ["sources", "资料来源"],
            ["approvals", "审批"],
            ["events", "活动记录"],
          ].map(([key, label]) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              className={tab === key ? "active" : ""}
            >
              {label}
            </button>
          ))}
        </div>
        {tab === "steps" && (
          <div className="steps-content">
            <div className="section-heading">
              <h3>从目标到成果</h3>
              <span>
                第 {run?.attempt || 1} 次执行 · {Math.min(run?.step || 0, 4)}/4
                步已完成
              </span>
            </div>
            {[
              "核对输入与岗位权限",
              "读取授权演示资料",
              "生成并校验结构化成果",
              "保存文件并提交真人验收",
            ].map((label, i) => (
              <div
                className={`step-row ${(run?.step || 0) > i ? "step-done" : ""}`}
                key={label}
              >
                <span className="step-number">
                  {(run?.step || 0) > i ? <Check size={17} /> : i + 1}
                </span>
                <div>
                  <strong>{label}</strong>
                  <p>
                    {
                      [
                        "确认目标、输入和冻结的岗位配置",
                        "由白名单工具读取本企业合成记录",
                        "演示 provider 返回可复现结构化草稿",
                        "写入真实文件；只有真人验收后任务才完成",
                      ][i]
                    }
                  </p>
                </div>
                <span>
                  {(run?.step || 0) > i
                    ? "已完成"
                    : i === (run?.step || 0) && task.status === "running"
                      ? "进行中"
                      : "等待"}
                </span>
              </div>
            ))}
            {artifacts.length > 0 && (
              <button className="primary" onClick={() => setTab("artifacts")}>
                查看生成成果
                <ArrowRight size={16} />
              </button>
            )}
          </div>
        )}
        {tab === "artifacts" &&
          (artifacts.length ? (
            artifacts.map((a) => <ArtifactContent key={a.id} artifact={a} />)
          ) : (
            <Empty
              title="成果尚未就绪"
              description="执行完成后，真实生成的文件会出现在这里。"
            />
          ))}
        {tab === "sources" && (
          <div className="sources-content">
            <h3>可追溯的输入与配置</h3>
            <p>
              数据模式：合成演示数据。以下引用不代表真实平台数据或已确认产品参数。
            </p>
            <pre>
              {JSON.stringify(
                {
                  input: task.input,
                  config_snapshot_refs: task.config_snapshot_refs,
                  source_refs: artifacts.flatMap((a) => a.source_refs),
                },
                null,
                2,
              )}
            </pre>
          </div>
        )}
        {tab === "approvals" &&
          (approvals.length ? (
            <div className="approval-detail-list">
              {approvals.map((a) => (
                <div key={a.id}>
                  <h3>{a.title}</h3>
                  <p>
                    {a.state === "pending"
                      ? "等待真人验收"
                      : a.state === "approved"
                        ? "已通过验收"
                        : "已退回或取消"}{" "}
                    · 绑定版本内容哈希 {a.payload_hash.slice(0, 12)}
                  </p>
                  {a.state === "pending" && (
                    <ApprovalButtons approval={a} refresh={refresh} />
                  )}
                </div>
              ))}
            </div>
          ) : (
            <Empty
              title="还没有审批"
              description="成果生成后，会创建绑定具体版本的验收请求。"
            />
          ))}
        {tab === "events" && (
          <div className="event-list">
            {events.error && <ErrorBox message={events.error} />}{" "}
            {events.data?.items.map((ev) => (
              <div key={ev.id}>
                <span className="event-dot" />
                <time>{dateTime(ev.occurred_at)}</time>
                <div>
                  <strong>
                    {ev.payload.label ||
                      {
                        "task.created": "任务已创建",
                        "task.status.changed": "任务状态更新",
                        "tool.started": "工具开始执行",
                        "tool.completed": "工具已完成",
                        "artifact.created": "成果已保存",
                        "approval.requested": "已提交真人验收",
                        "approval.decided": "真人已处理审批",
                        "artifact.reviewed": "成果验收已记录",
                      }[ev.type] ||
                      ev.type}
                  </strong>
                  <small>
                    {ev.payload.status
                      ? statusLabel[ev.payload.status]
                      : ev.payload.name || ev.type}{" "}
                    · #{ev.cursor}
                  </small>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </>
  );
}

function Workbench({ generation }: { generation: number }) {
  const department = useLocation().pathname.split("/")[2];
  const result = useResource<TaskPage>(
    `/tasks?department=${department}`,
    generation,
  );
  const records = useResource<{ items: Record<string, any>[] }>(
    `/demo/${{ content: "product", bd: "creator", selection: "cost", ads: "ad" }[department] || "product"}`,
    generation,
  );
  return (
    <>
      <PageHeading
        eyebrow="BUSINESS WORKBENCH"
        title={`${departmentLabel[department] || ""}，从工作到成果。`}
        description="当前展示合成资料与演示任务；用户文件分析和业务编辑在 M2 开放。"
      >
        <Link
          className="primary"
          to={`/new-task?template=${Object.keys(templateLabel).find((k) => k.startsWith(department)) || "content_package"}`}
        >
          <Plus size={16} />
          发起任务
        </Link>
      </PageHeading>
      <section className="panel">
        <div className="section-heading panel-heading">
          <h2>部门任务与成果</h2>
          <Mode />
        </div>
        {result.error ? (
          <ErrorBox message={result.error} />
        ) : result.data?.items.length ? (
          <TaskRows tasks={result.data.items} />
        ) : (
          <Empty
            title="尚无部门任务"
            description="发起一个目标，完成的成果会保留在任务详情中。"
          />
        )}
      </section>
      <section className="panel demo-data-panel">
        <div className="section-heading">
          <h2>演示资料</h2>
          <span>来源：固定种子合成数据</span>
        </div>
        {records.error ? (
          <ErrorBox message={records.error} />
        ) : !records.data ? (
          <Loading />
        ) : (
          <>
            <p>
              已读取 {records.data.items.length} 条合成
              {department === "bd"
                ? "达人"
                : department === "ads"
                  ? "广告报表"
                  : department === "selection"
                    ? "成本"
                    : "产品"}
              记录。演示资料与真实业务隔离，不表示已同步平台。
            </p>
            <div className="demo-record-grid">
              {records.data.items.slice(0, 6).map((r, i) => (
                <div key={r.id}>
                  <span>{String(i + 1).padStart(2, "0")}</span>
                  <strong>{r.title || r.handle || r.date}</strong>
                  <small>
                    {r.language || r.notice || r.currency || "demo"}
                  </small>
                  {r.followers && (
                    <p>{r.followers.toLocaleString()} 合成粉丝数</p>
                  )}
                </div>
              ))}
            </div>
          </>
        )}
      </section>
    </>
  );
}

function Knowledge() {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [file, setFile] = useState<{
    id: string;
    original_name: string;
  } | null>(null);
  async function upload(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setPending(true);
    setError("");
    try {
      const form = new FormData(e.currentTarget);
      setFile(await api("/files", { method: "POST", body: form }));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setPending(false);
    }
  }
  return (
    <>
      <PageHeading
        eyebrow="YOUR TEAM'S LIBRARY"
        title="把资料，变成共同的上下文。"
        description="M1 支持受控文本文件保存与下载；知识提取、检索和任务引用将在 M2 开放。"
      />
      <section className="panel upload-panel">
        <BookOpen size={30} />
        <h2>保存一份本地资料</h2>
        <p>
          UTF-8 TXT、Markdown、CSV、JSON，最大
          5MB。上传后不会自动运行、抓取链接或发送给模型。
        </p>
        {error && <ErrorBox message={error} />}
        <form onSubmit={upload}>
          <label>
            选择资料
            <input
              name="file"
              type="file"
              accept=".txt,.md,.csv,.json"
              required
            />
          </label>
          <button disabled={pending} className="primary">
            <Plus size={16} />
            保存到本地
          </button>
        </form>
        {file && (
          <div className="upload-success">
            <Check size={17} />
            已保存：{file.original_name}
            <a href={`/api/v1/files/${file.id}/download`}>下载文件</a>
          </div>
        )}
      </section>
    </>
  );
}

function SettingsPage() {
  const diagnostics = useResource<Record<string, any>>("/settings/diagnostics");
  const audits = useResource<{ items: Record<string, string>[] }>(
    "/audit-events",
  );
  return (
    <>
      <PageHeading
        eyebrow="WORKSPACE SETTINGS"
        title="清晰配置，放心协作。"
        description="当前为 M1 演示阶段；成员管理、模型配置等编辑功能尚未开放。"
      />
      {diagnostics.error ? (
        <ErrorBox message={diagnostics.error} />
      ) : (
        <div className="settings-grid">
          <section className="panel">
            <h3>
              <ShieldCheck size={18} />
              执行与数据策略
            </h3>
            <dl className="employee-facts">
              <div>
                <dt>数据库</dt>
                <dd>PostgreSQL</dd>
              </div>
              <div>
                <dt>执行服务</dt>
                <dd>{diagnostics.data?.worker_online ? "在线" : "离线"}</dd>
              </div>
              <div>
                <dt>模型</dt>
                <dd>演示 provider</dd>
              </div>
              <div>
                <dt>外部模型</dt>
                <dd>未开放</dd>
              </div>
              <div>
                <dt>外部业务动作</dt>
                <dd>未开放</dd>
              </div>
              <div>
                <dt>费用</dt>
                <dd>未配置计价</dd>
              </div>
            </dl>
          </section>
          <section className="panel">
            <h3>
              <Clock3 size={18} />
              部署与恢复
            </h3>
            <p>
              数据库、文件与 secret
              均需备份。当前阶段的操作步骤和已验证范围请查阅项目 README
              与运维手册。
            </p>
            <span className="small-mode">服务端持久化 · 本地文件卷</span>
          </section>
        </div>
      )}
      <section className="panel audit-panel">
        <h3>最近审计记录</h3>
        {audits.error ? (
          <ErrorBox message={audits.error} />
        ) : (
          audits.data?.items.map((row) => (
            <div key={row.id}>
              <code>{row.action}</code>
              <span>{row.target_ref.slice(0, 12)}</span>
              <time>{dateTime(row.created_at)}</time>
            </div>
          ))
        )}
      </section>
    </>
  );
}

function FuturePage({ kind }: { kind: "training" | "connections" }) {
  const training = kind === "training";
  return (
    <>
      <PageHeading
        eyebrow={
          training ? "HELP YOUR TEAM GROW" : "CONNECTED, WITH PERMISSION"
        }
        title={
          training ? "让每次反馈，成为下一次进步。" : "连接资料，保留边界。"
        }
        description={
          training
            ? "岗位培训与配置评测计划于 M2 开放。"
            : "先验证能力与授权，再连接真实业务。"
        }
      />
      <section className="panel">
        <Empty
          icon={training ? <GraduationCap size={30} /> : <Network size={30} />}
          title={training ? "培训发布流程尚未开放" : "真实平台连接尚未配置"}
          description={
            training
              ? "后续支持纠错、规则草稿、评测、真人发布与回退；当前任务使用冻结的初始岗位配置。"
              : "当前任务仅读取本地合成数据。TikTok Shop、达人平台与广告账号尚未接入，不显示连接成功。"
          }
        >
          <span className="small-mode">
            {training ? "计划阶段 M2-C" : "数据接入 M3 · 外部执行 M4"}
          </span>
        </Empty>
      </section>
    </>
  );
}

function EmployeePage({ snapshot }: { snapshot: Snapshot | null }) {
  const id = useLocation().pathname.split("/")[2];
  const agent = snapshot?.agents.find((a) => a.id === id);
  return agent ? (
    <>
      <PageHeading
        eyebrow="TEAM MEMBER"
        title={agent.name}
        description={`${departmentLabel[agent.department_key]}部 · 岗位 ${agent.role_key}`}
      />
      <section className="panel employee-page">
        <Status status={agent.status} />
        <p>允许工具：{agent.tools.join(", ")}</p>
        <p>配置版本：{agent.active_config_id}</p>
        <Link className="primary" to="/office">
          返回办公室
        </Link>
      </section>
    </>
  ) : (
    <Empty
      title="岗位不存在或无权访问"
      description="请返回办公室查看当前授权范围。"
    />
  );
}
