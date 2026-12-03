import { useEffect, useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  BookOpen,
  LogOut,
  Search,
  LayoutDashboard,
  Files,
  Sparkles,
  KeyRound,
  ArrowUpRight,
  ArrowRight,
  ShieldCheck,
  Database,
  ChevronRight,
} from "lucide-react";
import { api, departmentLabel } from "../../lib/api";
import type { components } from "../../lib/schema";
import KnowledgeCenter from "./KnowledgeCenter";
import KnowledgeApiPanel from "./KnowledgeApiPanel";
import PublishedKnowledge from "./PublishedKnowledge";
import { KnowledgeText } from "./ProductContent";
import "./knowledge-center.css";
import "./weknora-workspace.css";

type Provider = components["schemas"]["ProviderView"];
type Pack = components["schemas"]["KnowledgePack"];
type Department = "content" | "bd" | "selection" | "ads";
const allDepartments: Department[] = ["content", "bd", "selection", "ads"];

function useProvider() {
  const [provider, setProvider] = useState<Provider | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    api<Provider>("/knowledge/provider")
      .then((p) => {
        if (active) setProvider(p);
      })
      .catch((e: Error) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, []);
  return { provider, error };
}

export function WeKnoraSearch({ department }: { department: Department }) {
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<Pack | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function search(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(
        await api<Pack>("/knowledge/weknora/search", {
          method: "POST",
          body: JSON.stringify({ query, department }),
        }),
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="panel workbench-knowledge">
      <div className="section-heading">
        <h2>
          <BookOpen size={18} /> 正式知识查询
        </h2>
        <Link to="/knowledge-center">知识库入口 →</Link>
      </div>
      <p>
        检索{departmentLabel[department]}
        可使用的正式知识，返回原文片段和引用。待整理资料不参与查询。
      </p>
      {error && (
        <div className="error-box" role="alert">
          {error}
        </div>
      )}
      <form onSubmit={search}>
        <input
          aria-label="查询正式知识"
          required
          minLength={2}
          maxLength={200}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="例如：C316 的供电方式和使用限制"
        />
        <button className="primary" disabled={busy}>
          <Search size={16} />
          {busy ? "检索中…" : "查询知识"}
        </button>
      </form>
      {!result && !busy && !error && (
        <div className="wk-search-intro">
          <Search size={28} />
          <h3>从已审核的知识中寻找答案</h3>
          <p>输入产品名称和具体问题，查询结果会附带文档引用。</p>
          <div>
            {["C316 的供电方式", "安装方法与使用限制", "常见故障如何排查"].map(
              (q) => (
                <button key={q} type="button" onClick={() => setQuery(q)}>
                  {q}
                  <ArrowUpRight size={14} />
                </button>
              ),
            )}
          </div>
        </div>
      )}
      {result && !result.items.length && (
        <div className="empty-state">
          <h3>没有可返回的正式知识</h3>
          <p>请先审核整理结果，再将允许该部门使用的文档放入对应正式知识库。</p>
        </div>
      )}
      {result?.items.map((item, i) => (
        <article
          className="pk-card"
          key={`${item.knowledge_id}:${item.chunk_id}:${i}`}
        >
          <h3>{item.title}</h3>
          <KnowledgeText text={item.text} />
          <small className="pk-muted">
            引用：文档 {item.knowledge_id} · 片段 {item.chunk_id} · 检索分{" "}
            {item.score.toFixed(3)}
          </small>
        </article>
      ))}
    </section>
  );
}

export function KnowledgeWorkbench({ department }: { department: string }) {
  const { provider, error } = useProvider();
  if (error)
    return (
      <div className="error-box" role="alert">
        知识服务配置读取失败：{error}
      </div>
    );
  if (!provider) return <p>正在读取知识服务…</p>;
  if (provider.provider === "weknora")
    return allDepartments.includes(department as Department) ? (
      <WeKnoraSearch key={department} department={department as Department} />
    ) : (
      <p>部门无效</p>
    );
  return <PublishedKnowledge department={department} />;
}

type Area = "overview" | "sources" | "review" | "search" | "api";
const navigation = [
  {
    id: "overview",
    label: "知识总览",
    icon: LayoutDashboard,
    description: "让产品资料，成为团队可用的知识。",
  },
  {
    id: "sources",
    label: "资料来源",
    icon: Files,
    description: "保留原始依据，从飞书文档开始。",
  },
  {
    id: "review",
    label: "整理与审核",
    icon: Sparkles,
    description: "将零散资料整理为清晰、可核对的规范。",
  },
  {
    id: "search",
    label: "知识查询",
    icon: Search,
    description: "按部门查找正式知识，让每个结果都有出处。",
  },
  {
    id: "api",
    label: "API 接入",
    icon: KeyRound,
    description: "把经过审核的知识，安全地提供给业务系统。",
  },
] as const;

export default function WeKnoraWorkspace({
  canManage,
  login,
  onLogout,
  scopes,
}: {
  canManage: boolean;
  login: string;
  onLogout: () => Promise<void>;
  scopes: unknown;
}) {
  const { provider, error } = useProvider();
  const [params, setParams] = useSearchParams();
  const area: Area = navigation.some((n) => n.id === params.get("area"))
    ? (params.get("area") as Area)
    : "overview";
  const current = navigation.find((n) => n.id === area)!;
  const allowed = canManage
    ? allDepartments
    : allDepartments.filter((d) => Array.isArray(scopes) && scopes.includes(d));
  const [department, setDepartment] = useState<Department>(
    allowed[0] || "content",
  );
  const changeArea = (next: Area) => {
    setParams({ area: next });
  };
  const manageLink = (label = "打开文档管理") =>
    canManage && provider?.management_url ? (
      <a
        className="wk-primary"
        href={provider.management_url}
        target="_blank"
        rel="noreferrer"
      >
        {label}
        <ArrowUpRight size={17} />
      </a>
    ) : null;
  if (provider?.provider === "local")
    return (
      <KnowledgeCenter
        canManage={canManage}
        login={login}
        onLogout={onLogout}
      />
    );
  return (
    <div className="pk-shell wk-shell">
      <aside className="wk-sidebar">
        <Link className="wk-brand" to="/knowledge-center">
          <span>
            <BookOpen size={23} />
          </span>
          <div>
            LinkStar<small>产品知识中心</small>
          </div>
        </Link>
        <div className="wk-nav-caption">知识工作空间</div>
        <nav aria-label="知识库功能">
          {navigation.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => changeArea(id)}
              aria-current={area === id ? "page" : undefined}
            >
              <Icon size={19} />
              {label}
              {area === id && <ChevronRight size={15} />}
            </button>
          ))}
        </nav>
        <div className="wk-sidebar-note">
          <ShieldCheck size={20} />
          <strong>审核后，才能被使用</strong>
          <p>原始资料与整理草稿独立保存，部门仅查询正式知识。</p>
        </div>
        <Link className="wk-back" to="/office">
          ← 返回 LinkStar 工作台
        </Link>
        <div className="wk-account">
          <span>{login.slice(0, 1).toUpperCase()}</span>
          <div>
            {login}
            <small>{canManage ? "知识库负责人" : "团队成员"}</small>
          </div>
          <button aria-label="退出登录" title="退出登录" onClick={onLogout}>
            <LogOut size={17} />
          </button>
        </div>
      </aside>
      <div className="wk-body">
        <header className="wk-topbar">
          <span>
            产品知识中心 <ChevronRight size={14} />{" "}
            <strong>{current.label}</strong>
          </span>
          <span className="wk-config">
            <i className={provider?.configured ? "ready" : ""} />
            {error
              ? "配置读取失败"
              : !provider
                ? "正在读取配置"
                : provider.configured
                  ? "连接配置就绪"
                  : "待配置连接"}
          </span>
        </header>
        <main className="wk-main">
          <div className="wk-page-heading">
            <div>
              <span className="wk-eyebrow">PRODUCT KNOWLEDGE</span>
              <h1>{current.label}</h1>
              <p>{current.description}</p>
            </div>
            {area !== "api" && manageLink()}
          </div>
          {error && (
            <div className="error-box" role="alert">
              {error}
            </div>
          )}
          {provider && !provider.configured && (
            <div className="error-box" role="alert">
              知识服务连接未配置完整，请负责人检查服务端配置。
            </div>
          )}
          {area === "overview" && (
            <>
              <section className="wk-hero">
                <div>
                  <span className="wk-eyebrow">从产品资料到团队知识</span>
                  <h2>
                    一份可信知识，
                    <br />
                    连接每一个工作场景。
                  </h2>
                  <p>
                    收集飞书原文，用 AI 辅助整理，经人工核对后，
                    <br className="wk-desktop-break" />
                    供内容、达人、选品与广告团队按需查询。
                  </p>
                  <button
                    className="wk-primary"
                    onClick={() => changeArea(canManage ? "sources" : "search")}
                  >
                    {canManage ? "开始管理资料" : "查询正式知识"}
                    <ArrowRight size={17} />
                  </button>
                </div>
                <div className="wk-hero-map" aria-hidden="true">
                  <div>
                    <Files size={20} />
                    飞书原文<span>保留依据</span>
                  </div>
                  <i>↓</i>
                  <div>
                    <Sparkles size={20} />
                    规范知识<span>AI 整理 · 人工审核</span>
                  </div>
                  <i>↓</i>
                  <div>
                    <Database size={20} />
                    业务应用<span>工作台 · API</span>
                  </div>
                </div>
              </section>
              <div className="wk-section-heading">
                <h2>知识的三个阶段</h2>
                <span>资料、草稿与正式内容，各有归处</span>
              </div>
              <div className="wk-stage-grid">
                {[
                  {
                    area: "sources" as Area,
                    number: "01",
                    icon: Files,
                    title: "资料来源",
                    tag: "原文与依据",
                    text: "从选定的飞书文档同步资料，保留原文链接，随时回到来源核对。",
                    action: "查看资料管理",
                  },
                  {
                    area: "review" as Area,
                    number: "02",
                    icon: Sparkles,
                    title: "整理与审核",
                    tag: "工作区",
                    text: "将产品参数、使用方法和 QA 整理成规范，逐项检查条件和引用。",
                    action: "了解整理流程",
                  },
                  {
                    area: "search" as Area,
                    number: "03",
                    icon: ShieldCheck,
                    title: "正式知识",
                    tag: "可供业务使用",
                    text: "审核后的内容放入部门正式库，工作台与 API 使用同一查询范围。",
                    action: "查询正式知识",
                  },
                ].map(
                  ({
                    area: target,
                    number,
                    icon: Icon,
                    title,
                    tag,
                    text,
                    action,
                  }) => (
                    <button
                      className="wk-stage"
                      key={target}
                      onClick={() => changeArea(target)}
                    >
                      <div>
                        <span className="wk-stage-icon">
                          <Icon size={21} />
                        </span>
                        <span className="wk-stage-number">{number}</span>
                      </div>
                      <h3>
                        {title}
                        <small>{tag}</small>
                      </h3>
                      <p>{text}</p>
                      <strong>
                        {action}
                        <ArrowRight size={16} />
                      </strong>
                    </button>
                  ),
                )}
              </div>
              <section className="wk-bottom-card">
                <div className="wk-stage-icon">
                  <KeyRound size={22} />
                </div>
                <div>
                  <h3>让你的系统调用知识</h3>
                  <p>创建按部门授权的只读密钥，返回知识片段与来源引用。</p>
                </div>
                <button onClick={() => changeArea("api")}>
                  查看 API 接入
                  <ArrowUpRight size={17} />
                </button>
              </section>
            </>
          )}
          {area === "sources" && (
            <section className="wk-guide">
              <div className="wk-guide-banner">
                <Files size={29} />
                <div>
                  <h2>飞书维护原文，这里组织知识</h2>
                  <p>在文档管理端选择来源、查看预览，并手动同步更新。</p>
                </div>
              </div>
              <ol>
                <li>
                  <strong>选择要作为知识来源的文档</strong>
                  <p>
                    在 WeKnora
                    原始资料库中管理飞书数据源，仅选择业务需要的文档。
                  </p>
                </li>
                <li>
                  <strong>查看原文与同步预览</strong>
                  <p>
                    保留原文链接。需要修改时打开飞书云文档编辑，再回文档管理端同步。
                  </p>
                </li>
                <li>
                  <strong>送入待审核工作区</strong>
                  <p>
                    原始资料不会直接参与部门查询，先整理、核对，再放入正式库。
                  </p>
                </li>
              </ol>
              <div className="wk-guide-actions">
                {manageLink("进入 WeKnora 管理来源")}
                {canManage && (
                  <Link to="/knowledge-legacy">
                    查看原有资料与规范表格
                    <ArrowUpRight size={16} />
                  </Link>
                )}
              </div>
              <p className="wk-footnote">
                文档管理使用独立的 WeKnora
                登录账号。当前为手动同步，飞书修改不会即时更新正式知识。
              </p>
            </section>
          )}
          {area === "review" && (
            <section className="wk-guide">
              <div className="wk-guide-banner">
                <Sparkles size={29} />
                <div>
                  <h2>让 AI 整理，让人来确认</h2>
                  <p>在待审核工作库中新增、编辑文档，使用 AI Wiki 汇总知识。</p>
                </div>
              </div>
              <div className="wk-review-grid">
                <article>
                  <h3>产品属性</h3>
                  <p>用表格记录参数、单位、适用批次、条件和原文依据。</p>
                </article>
                <article>
                  <h3>方法与 QA</h3>
                  <p>
                    按使用步骤、常见问题和限制编排文档，保留未知与待确认项。
                  </p>
                </article>
                <article>
                  <h3>部门使用范围</h3>
                  <p>审核完成后，将允许使用的内容放入对应部门正式库。</p>
                </article>
              </div>
              <div className="wk-review-note">
                <ShieldCheck size={20} />
                <p>
                  AI
                  生成内容仍需人工核对。原文变化后，请同步检查并更新或撤下正式副本。
                </p>
              </div>
              <div className="wk-guide-actions">
                {manageLink("进入 WeKnora 整理文档")}
                {canManage && (
                  <Link to="/knowledge-legacy">
                    编辑原有规范表格
                    <ArrowUpRight size={16} />
                  </Link>
                )}
              </div>
            </section>
          )}
          <section hidden={area !== "search"} aria-label="知识查询区域">
            <div
              className="wk-department-tabs"
              role="group"
              aria-label="查询部门"
            >
              {allowed.map((d) => (
                <button
                  key={d}
                  aria-pressed={department === d}
                  onClick={() => setDepartment(d)}
                >
                  {departmentLabel[d]}
                </button>
              ))}
            </div>
            {provider?.configured && allowed.length > 0 ? (
              <WeKnoraSearch key={department} department={department} />
            ) : (
              <p className="wk-footnote">
                {!allowed.length
                  ? "当前账号没有部门查询权限。"
                  : "连接配置就绪后可查询正式知识。"}
              </p>
            )}
          </section>
          <section hidden={area !== "api"} aria-label="API 接入区域">
            <KnowledgeApiPanel canManage={canManage} provider="weknora" />
          </section>
          <footer className="wk-footer">
            <Link to="/office">返回 LinkStar 工作台</Link>
            <span>文档管理由 WeKnora 提供</span>
          </footer>
        </main>
      </div>
    </div>
  );
}
