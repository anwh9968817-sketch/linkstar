import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import {
  ArrowLeft,
  BookOpen,
  Check,
  ExternalLink,
  FileText,
  KeyRound,
  Library,
  Plus,
  RefreshCw,
  Save,
  Search,
  ShieldCheck,
  Sparkles,
  Trash2,
} from "lucide-react";
import { api, dateTime } from "../../lib/api";
import type { components } from "../../lib/schema";
import FeishuKnowledge from "./FeishuKnowledge";
import KnowledgeApiPanel from "./KnowledgeApiPanel";
import {
  emptyContent,
  KnowledgeText,
  StandardRead,
  type StandardContent,
  type Article,
} from "./ProductContent";
import "./knowledge-center.css";

type Collection = components["schemas"]["CollectionView"];
type Collections = components["schemas"]["CollectionsView"];
type Sources = components["schemas"]["LibraryView"];
type Preview = components["schemas"]["PreviewView"];
type Department = "content" | "bd" | "selection" | "ads";
const departments: Record<Department, string> = {
  content: "内容制作",
  bd: "达人合作",
  selection: "选品研究",
  ads: "广告增长",
};
const jobLabels: Record<string, string> = {
  queued: "等待整理",
  running: "正在生成规范草稿",
  succeeded: "规范草稿已生成",
  failed: "整理失败",
};
const articleLabels = {
  guide: "使用说明",
  faq: "常见问题 QA",
  notes: "限制与备注",
};

export default function KnowledgeCenter({
  canManage,
  login,
  onLogout,
}: {
  canManage: boolean;
  login: string;
  onLogout: () => Promise<void>;
}) {
  const [area, setArea] = useState<"products" | "sources" | "api">("products");
  const [tab, setTab] = useState<"standard" | "original" | "publish">(
    "standard",
  );
  const [page, setPage] = useState<Collections | null>(null),
    [library, setLibrary] = useState<Sources | null>(null);
  const [selected, setSelected] = useState<Collection | null>(null),
    [content, setContent] = useState<StandardContent>(emptyContent);
  const [name, setName] = useState(""),
    [productKey, setProductKey] = useState(""),
    [description, setDescription] = useState("");
  const [dirty, setDirty] = useState(false),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [filter, setFilter] = useState(""),
    [creating, setCreating] = useState(false),
    [newName, setNewName] = useState(""),
    [newProduct, setNewProduct] = useState("");
  const [sourceIds, setSourceIds] = useState<string[]>([]),
    [preview, setPreview] = useState<Preview | null>(null),
    [sourceUrl, setSourceUrl] = useState("");
  const [articleId, setArticleId] = useState(""),
    [editing, setEditing] = useState(true),
    [showPublished, setShowPublished] = useState(!canManage);
  const [audience, setAudience] = useState<Department[]>(["content"]);
  const load = useCallback(async () => {
    try {
      const values = await Promise.all([
        api<Collections>("/knowledge/collections"),
        canManage ? api<Sources>("/knowledge") : Promise.resolve(null),
      ]);
      setPage(values[0]);
      setLibrary(values[1]);
    } catch (e) {
      setError((e as Error).message);
    }
  }, [canManage]);
  useEffect(() => {
    void load();
    const timer = setInterval(() => void load(), 5000);
    return () => clearInterval(timer);
  }, [load]);
  useEffect(() => {
    const previous = document.title;
    document.title = "产品知识库 · LinkStar";
    return () => {
      document.title = previous;
    };
  }, []);
  function choose(item: Collection) {
    setSelected(item);
    setContent(item.draft_content || emptyContent());
    setName(item.name);
    setProductKey(
      item.product_key || String(item.source_refs?.[0]?.product_key || ""),
    );
    setDescription(item.description);
    setDirty(false);
    setSourceIds((item.source_refs || []).map((r) => String(r.version_id)));
    setAudience(item.publication?.departments || ["content"]);
    setArticleId(item.draft_content?.documents?.[0]?.id || "");
    setPreview(null);
  }
  const fresh = page?.items.find((i) => i.id === selected?.id);
  const newer = !!(fresh && selected && fresh.revision !== selected.revision);
  useEffect(() => {
    if (!selected && page?.items[0]) choose(page.items[0]);
    else if (
      fresh &&
      selected &&
      fresh.revision !== selected.revision &&
      !dirty
    )
      choose(fresh);
  }, [page, selected, dirty, fresh]);
  const job = fresh?.latest_summary;
  const active = !!(job && ["queued", "running"].includes(job.state));
  const locked = busy || newer || active;
  async function action(fn: () => Promise<Collection | void>) {
    setBusy(true);
    setError("");
    try {
      const item = await fn();
      if (item) choose(item);
      await load();
      return true;
    } catch (e) {
      setError((e as Error).message);
      return false;
    } finally {
      setBusy(false);
    }
  }
  const revision = (extra: object = {}) =>
    JSON.stringify({ expected_revision: selected?.revision, ...extra });
  const post = (suffix: string, extra: object = {}) =>
    api<Collection>(`/knowledge/collections/${selected!.id}/${suffix}`, {
      method: "POST",
      body: revision(extra),
    });
  const update = (next: StandardContent) => {
    setContent(next);
    setDirty(true);
  };
  function saveStandard() {
    if (!name.trim() || !/^[a-zA-Z0-9_-]{1,80}$/.test(productKey)) {
      setError(
        "请填写产品名称，以及由英文字母、数字、下划线或连字符组成的产品标识。",
      );
      return;
    }
    if (
      (content.attributes || []).some(
        (a) => !a.name.trim() || !a.value.trim(),
      ) ||
      (content.documents || []).some((d) => !d.title.trim())
    ) {
      setError("属性名、属性值和文档标题不能为空，请补充或删除空白项。");
      return;
    }
    void action(() =>
      api<Collection>(`/knowledge/collections/${selected!.id}/standard`, {
        method: "PATCH",
        body: revision({ name, description, product_key: productKey, content }),
      }),
    );
  }
  async function create(e: FormEvent) {
    e.preventDefault();
    if (dirty) {
      setError("当前产品有未保存修改，请先保存。");
      return;
    }
    const ok = await action(() =>
      api<Collection>("/knowledge/collections", {
        method: "POST",
        body: JSON.stringify({ name: newName, product_key: newProduct }),
      }),
    );
    if (ok) {
      setCreating(false);
      setNewName("");
      setNewProduct("");
      setArea("products");
      setTab("standard");
      setShowPublished(false);
    }
  }
  const attributes = content.attributes || [],
    documents = content.documents || [];
  const article = documents.find((d) => d.id === articleId) || documents[0];
  const refs = fresh?.source_refs || [];
  const bound =
    library?.items.filter(
      (d) =>
        d.product_key === productKey ||
        d.versions.some((v) => refs.some((r) => r.version_id === v.id)),
    ) || [];
  const checks = refs.map((ref) => {
    const doc = library?.items.find((d) =>
      d.versions.some((v) => v.id === ref.version_id),
    );
    const v = doc?.versions.find((v) => v.id === ref.version_id);
    return {
      title: String(ref.title),
      ready: !!(doc?.enabled && !doc.last_error && v?.state === "approved"),
    };
  });
  const publishReady =
    !!library && checks.every((c) => c.ready) && !!selected?.draft_text?.trim();
  const published = selected?.publication;
  const visibleContent =
    !canManage || showPublished ? published?.content : content;
  function addArticle(kind: Article["kind"]) {
    const item: Article = {
      id: crypto.randomUUID(),
      kind,
      title: articleLabels[kind || "guide"],
      body: "",
    };
    update({ ...content, documents: [...documents, item] });
    setArticleId(item.id);
  }
  return (
    <div className="pk-shell">
      <header className="pk-header">
        <Link className="pk-brand" to="/knowledge-center">
          <span>
            <Library size={23} />
          </span>
          <div>
            产品知识库<small>LINKSTAR KNOWLEDGE</small>
          </div>
        </Link>
        <div className="pk-header-actions">
          <Link to="/office">
            <ArrowLeft size={15} />
            返回 LinkStar
          </Link>
          <span>{login}</span>
          <button className="text-button" onClick={() => void onLogout()}>
            退出
          </button>
        </div>
      </header>
      <aside className="pk-sidebar">
        <div className="pk-sidebar-caption">知识管理</div>
        <nav aria-label="知识库导航">
          <button
            className={area === "products" ? "active" : ""}
            onClick={() => setArea("products")}
          >
            <BookOpen size={17} />
            产品知识<span>{page?.items.length || 0}</span>
          </button>
          {canManage && (
            <button
              className={area === "sources" ? "active" : ""}
              onClick={() => setArea("sources")}
            >
              <FileText size={17} />
              飞书文档管理
            </button>
          )}
          <button
            className={area === "api" ? "active" : ""}
            onClick={() => setArea("api")}
          >
            <KeyRound size={17} />
            API 接入
          </button>
        </nav>
        <div className="pk-product-list">
          <div className="pk-list-heading">
            <strong>产品目录</strong>
            {canManage && (
              <button
                aria-label="新增产品知识"
                className="text-button"
                onClick={() => setCreating((v) => !v)}
              >
                <Plus size={17} />
              </button>
            )}
          </div>
          <label className="pk-filter">
            <Search size={15} />
            <input
              aria-label="筛选产品"
              placeholder="搜索名称或产品标识"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            />
          </label>
          {page?.items
            .filter((i) =>
              (i.name + " " + i.product_key)
                .toLowerCase()
                .includes(filter.toLowerCase()),
            )
            .map((i) => (
              <button
                key={i.id}
                className={`pk-product-item ${i.id === selected?.id ? "selected" : ""}`}
                onClick={() => {
                  if (dirty && i.id !== selected?.id) {
                    setError(
                      "当前产品有未保存修改，请先保存，或重新加载放弃修改。",
                    );
                    return;
                  }
                  if (i.id !== selected?.id) choose(i);
                  setArea("products");
                  setShowPublished(!canManage);
                }}
              >
                <span className="pk-product-avatar">
                  {(i.product_key || i.name).slice(0, 2).toUpperCase()}
                </span>
                <div>
                  <strong>{i.name}</strong>
                  <small>
                    {i.product_key || "待设置产品标识"} ·{" "}
                    {i.publication_available
                      ? "已发布"
                      : i.publication
                        ? "来源待处理"
                        : "草稿"}
                  </small>
                </div>
              </button>
            ))}
          {page && !page.items.length && (
            <p className="pk-muted">
              {canManage
                ? "新增产品，建立第一份知识。"
                : "暂无获授权的正式知识。"}
            </p>
          )}
        </div>
        <div className="pk-sidebar-note">
          原文 → 规范草稿 → 人工发布
          <br />
          工作台与 API 共用正式版本
        </div>
      </aside>
      <main className="pk-main">
        {error && (
          <div className="error-box pk-error" role="alert">
            {error}
            <button className="text-button" onClick={() => setError("")}>
              关闭
            </button>
          </div>
        )}
        {creating && canManage && (
          <form className="pk-card pk-create" onSubmit={create}>
            <h2>新增产品知识</h2>
            <label>
              产品名称
              <input
                required
                maxLength={120}
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="例如 C316 行车记录仪"
              />
            </label>
            <label>
              产品标识
              <input
                required
                maxLength={80}
                pattern="[a-zA-Z0-9_-]{1,80}"
                value={newProduct}
                onChange={(e) => setNewProduct(e.target.value)}
                placeholder="例如 c316，用于 API 查询"
              />
            </label>
            <div className="pk-actions">
              <button className="primary" disabled={busy || dirty}>
                创建
              </button>
              <button
                type="button"
                className="secondary"
                onClick={() => setCreating(false)}
              >
                取消
              </button>
            </div>
          </form>
        )}
        {area === "sources" && canManage && (
          <>
            <div className="pk-page-heading">
              <h1>飞书文档管理</h1>
              <p>
                登记来源、预览原文与确认版本。在飞书云文档编辑后，回到这里重新同步。
              </p>
            </div>
            <FeishuKnowledge />
          </>
        )}
        {area === "api" && <KnowledgeApiPanel canManage={canManage} />}
        {area === "products" &&
          (!page ? (
            <p>正在读取产品知识…</p>
          ) : !selected ? (
            <div className="pk-empty">
              <BookOpen size={42} />
              <h1>建立产品的规范知识</h1>
              <p>
                保留飞书原文，将简单属性整理成表格，将使用方法与 QA 整理成文档。
              </p>
              {canManage && (
                <button className="primary" onClick={() => setCreating(true)}>
                  新增产品知识
                </button>
              )}
            </div>
          ) : (
            <>
              <div className="pk-page-heading">
                <div>
                  <small>
                    PRODUCT KNOWLEDGE · {productKey || "未设置标识"}
                  </small>
                  <h1>{selected.name}</h1>
                  <p>
                    {selected.description ||
                      "属性、使用说明和 QA 统一管理，发布后供工作台与 API 查询。"}
                  </p>
                </div>
                <span
                  className={`pk-badge ${selected.publication_available ? "ready" : ""}`}
                >
                  {selected.publication_available
                    ? `正式版 v${published?.version}`
                    : published
                      ? "来源需处理"
                      : "待审核草稿"}
                </span>
              </div>
              <nav className="pk-tabs" aria-label="产品知识视图">
                <button
                  className={tab === "standard" ? "active" : ""}
                  onClick={() => setTab("standard")}
                >
                  <BookOpen size={16} />
                  规范知识
                </button>
                {canManage && (
                  <>
                    <button
                      className={tab === "original" ? "active" : ""}
                      onClick={() => setTab("original")}
                    >
                      <FileText size={16} />
                      原文与来源 <span>{refs.length}</span>
                    </button>
                    <button
                      className={tab === "publish" ? "active" : ""}
                      onClick={() => setTab("publish")}
                    >
                      <ShieldCheck size={16} />
                      发布与权限
                    </button>
                  </>
                )}
              </nav>
              {dirty && (
                <div className="pk-notice">
                  有未保存修改，切换视图会保留文字。发布前请保存。
                  {tab !== "standard" && (
                    <button
                      className="text-button"
                      onClick={() => setTab("standard")}
                    >
                      返回保存
                    </button>
                  )}
                </div>
              )}
              {newer && (
                <div className="pk-notice">
                  服务端已有新版本，请保留未保存内容后重新加载。
                  <button
                    className="text-button"
                    onClick={() =>
                      void action(() =>
                        api<Collection>(
                          `/knowledge/collections/${selected.id}`,
                        ),
                      )
                    }
                  >
                    重新加载
                  </button>
                </div>
              )}
              {tab === "standard" && (
                <>
                  <div className="pk-toolbar">
                    <div className="pk-segment">
                      <button
                        className={!showPublished ? "active" : ""}
                        onClick={() => setShowPublished(false)}
                        disabled={!canManage}
                      >
                        规范草稿
                      </button>
                      <button
                        className={showPublished ? "active" : ""}
                        onClick={() => setShowPublished(true)}
                        disabled={!published}
                      >
                        已发布版本
                      </button>
                    </div>
                    {canManage && !showPublished && (
                      <div className="pk-actions">
                        <button
                          className="secondary"
                          onClick={() => setEditing((v) => !v)}
                        >
                          {editing ? "预览规范版" : "编辑内容"}
                        </button>
                        <button
                          className="secondary"
                          disabled={
                            locked ||
                            dirty ||
                            !selected.draft_text?.trim() ||
                            !page.model_ready
                          }
                          onClick={() =>
                            void action(() =>
                              post("summarize", { output_format: "product" }),
                            )
                          }
                        >
                          <Sparkles size={15} />
                          AI 整理为规范版
                        </button>
                        <button
                          className="primary"
                          disabled={locked || !dirty}
                          onClick={saveStandard}
                        >
                          <Save size={15} />
                          保存草稿
                        </button>
                      </div>
                    )}
                  </div>
                  {job && !showPublished && (
                    <p className="pk-job" aria-live="polite">
                      {jobLabels[job.state] || job.state}
                      {job.error_code && ` · ${job.error_code}`}
                      {active && "，完成后自动载入，已有未保存文字会保留。"}
                    </p>
                  )}
                  {!canManage || showPublished || !editing ? (
                    <div className="pk-card">
                      <StandardRead
                        content={visibleContent || null}
                        text={
                          showPublished || !canManage
                            ? published?.text
                            : selected.draft_text || undefined
                        }
                      />
                      {showPublished && (
                        <p className="pk-muted">
                          发布于 {published && dateTime(published.created_at)} ·
                          查询部门：
                          {published?.departments
                            .map((d) => departments[d])
                            .join("、")}
                        </p>
                      )}
                    </div>
                  ) : (
                    <div className="pk-editor" aria-busy={active}>
                      <section className="pk-card">
                        <h2>产品信息</h2>
                        <div className="pk-fields">
                          <label>
                            产品名称
                            <input
                              maxLength={120}
                              value={name}
                              onChange={(e) => {
                                setName(e.target.value);
                                setDirty(true);
                              }}
                            />
                          </label>
                          <label>
                            产品标识
                            <input
                              maxLength={80}
                              pattern="[a-zA-Z0-9_-]{0,80}"
                              value={productKey}
                              onChange={(e) => {
                                setProductKey(e.target.value);
                                setDirty(true);
                              }}
                            />
                          </label>
                          <label className="pk-wide">
                            内部说明
                            <input
                              maxLength={1000}
                              value={description}
                              onChange={(e) => {
                                setDescription(e.target.value);
                                setDirty(true);
                              }}
                            />
                          </label>
                        </div>
                      </section>
                      {!selected.draft_content && selected.draft_text && (
                        <section className="pk-card pk-legacy">
                          <h3>已有资料尚未转换成规范结构</h3>
                          <p>
                            点击上方「AI
                            整理为规范版」，把现有文字拆成属性表、使用说明和
                            QA。原始草稿保留在下方预览中。
                          </p>
                          <details>
                            <summary>查看现有文字草稿</summary>
                            <KnowledgeText text={selected.draft_text} />
                          </details>
                        </section>
                      )}
                      <section className="pk-card">
                        <h2>产品概述</h2>
                        <textarea
                          aria-label="产品概述"
                          rows={3}
                          maxLength={5000}
                          value={content.overview || ""}
                          onChange={(e) =>
                            update({ ...content, overview: e.target.value })
                          }
                          placeholder="一句话说明产品定位、适用场景与主要特点。"
                        />
                      </section>
                      <section className="pk-card">
                        <div className="pk-section-title">
                          <h2>产品属性</h2>
                          <button
                            className="secondary"
                            disabled={attributes.length >= 100}
                            onClick={() =>
                              update({
                                ...content,
                                attributes: [
                                  ...attributes,
                                  {
                                    name: "",
                                    value: "",
                                    unit: "",
                                    condition: "",
                                    evidence: "",
                                  },
                                ],
                              })
                            }
                          >
                            <Plus size={14} />
                            新增属性
                          </button>
                        </div>
                        <p className="pk-muted">
                          简单参数用表格维护，批次、限制和依据与属性一起保留。
                        </p>
                        <div className="pk-table-scroll">
                          <table className="pk-attribute-editor">
                            <thead>
                              <tr>
                                <th>属性名</th>
                                <th>属性值</th>
                                <th>单位</th>
                                <th>适用条件 / 限制</th>
                                <th>来源依据</th>
                                <th />
                              </tr>
                            </thead>
                            <tbody>
                              {attributes.map((a, i) => (
                                <tr key={i}>
                                  {(
                                    [
                                      "name",
                                      "value",
                                      "unit",
                                      "condition",
                                      "evidence",
                                    ] as const
                                  ).map((k) => (
                                    <td key={k}>
                                      <input
                                        aria-label={`属性${i + 1}-${k}`}
                                        maxLength={
                                          k === "name"
                                            ? 100
                                            : k === "unit"
                                              ? 40
                                              : k === "evidence"
                                                ? 500
                                                : 1000
                                        }
                                        value={a[k] || ""}
                                        onChange={(e) =>
                                          update({
                                            ...content,
                                            attributes: attributes.map(
                                              (r, j) =>
                                                j === i
                                                  ? {
                                                      ...r,
                                                      [k]: e.target.value,
                                                    }
                                                  : r,
                                            ),
                                          })
                                        }
                                      />
                                    </td>
                                  ))}
                                  <td>
                                    <button
                                      className="text-button"
                                      aria-label={`删除属性${i + 1}`}
                                      onClick={() =>
                                        update({
                                          ...content,
                                          attributes: attributes.filter(
                                            (_, j) => j !== i,
                                          ),
                                        })
                                      }
                                    >
                                      <Trash2 size={15} />
                                    </button>
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                        {!attributes.length && (
                          <p className="pk-muted">
                            暂无属性，可手动新增，也可从原文生成。
                          </p>
                        )}
                      </section>
                      <section className="pk-card">
                        <div className="pk-section-title">
                          <h2>说明与 QA 文档</h2>
                          <div className="pk-actions">
                            {(
                              Object.entries(articleLabels) as [
                                Article["kind"],
                                string,
                              ][]
                            ).map(([k, v]) => (
                              <button
                                key={k}
                                className="secondary"
                                disabled={documents.length >= 50}
                                onClick={() => addArticle(k)}
                              >
                                <Plus size={14} />
                                {v}
                              </button>
                            ))}
                          </div>
                        </div>
                        <div className="pk-articles">
                          <nav aria-label="规范文档目录">
                            {documents.map((d) => (
                              <button
                                key={d.id}
                                className={d.id === article?.id ? "active" : ""}
                                onClick={() => setArticleId(d.id)}
                              >
                                <FileText size={14} />
                                <div>
                                  {d.title || "未命名文档"}
                                  <small>
                                    {articleLabels[d.kind || "guide"]}
                                  </small>
                                </div>
                              </button>
                            ))}
                          </nav>
                          <div>
                            {article ? (
                              <>
                                <div className="pk-article-title">
                                  <label>
                                    文档标题
                                    <input
                                      value={article.title}
                                      maxLength={160}
                                      onChange={(e) =>
                                        update({
                                          ...content,
                                          documents: documents.map((d) =>
                                            d.id === article.id
                                              ? { ...d, title: e.target.value }
                                              : d,
                                          ),
                                        })
                                      }
                                    />
                                  </label>
                                  <button
                                    className="text-button"
                                    aria-label="删除当前规范文档"
                                    onClick={() =>
                                      update({
                                        ...content,
                                        documents: documents.filter(
                                          (d) => d.id !== article.id,
                                        ),
                                      })
                                    }
                                  >
                                    <Trash2 size={16} />
                                  </button>
                                </div>
                                <label>
                                  文档正文
                                  <textarea
                                    rows={14}
                                    maxLength={40000}
                                    value={article.body}
                                    onChange={(e) =>
                                      update({
                                        ...content,
                                        documents: documents.map((d) =>
                                          d.id === article.id
                                            ? { ...d, body: e.target.value }
                                            : d,
                                        ),
                                      })
                                    }
                                    placeholder="使用标题、步骤或 Q/A 编写说明。支持 Markdown 格式。"
                                  />
                                </label>
                                <details>
                                  <summary>预览本文档</summary>
                                  <KnowledgeText text={article.body} />
                                </details>
                              </>
                            ) : (
                              <div className="pk-empty-small">
                                新增使用说明、QA
                                或备注文档。每篇文档可以独立编辑。
                              </div>
                            )}
                          </div>
                        </div>
                      </section>
                      <p className="pk-muted">
                        AI
                        整理将保存的草稿交给已配置的火山模型，生成结果仍为待审核草稿。来源链接与历史正式版本保留。
                      </p>
                    </div>
                  )}
                </>
              )}
              {tab === "original" && canManage && (
                <div className="pk-sources">
                  <section className="pk-card">
                    <div className="pk-section-title">
                      <h2>飞书原文</h2>
                      <button
                        className="text-button"
                        onClick={() => setArea("sources")}
                      >
                        管理全部飞书文档 →
                      </button>
                    </div>
                    <p className="pk-muted">
                      原文在飞书编辑；本系统预览已同步的文字。图片与视频请打开飞书查看，编辑后点击重新同步。
                    </p>
                    <form
                      className="pk-source-add"
                      onSubmit={(e) => {
                        e.preventDefault();
                        void action(async () => {
                          await api("/knowledge/documents", {
                            method: "POST",
                            body: JSON.stringify({
                              source_url: sourceUrl,
                              product_key: productKey,
                            }),
                          });
                          setSourceUrl("");
                        });
                      }}
                    >
                      <label>
                        新增飞书来源
                        <input
                          type="url"
                          required
                          value={sourceUrl}
                          onChange={(e) => setSourceUrl(e.target.value)}
                          placeholder="粘贴飞书 Wiki 或云文档链接"
                        />
                      </label>
                      <button
                        className="primary"
                        disabled={busy || !productKey}
                      >
                        登记并同步
                      </button>
                    </form>
                    {!productKey && (
                      <p className="pk-notice">
                        请先保存产品标识，再添加来源。
                      </p>
                    )}
                    {bound.map((doc) => (
                      <article className="pk-source-card" key={doc.id}>
                        <div className="pk-section-title">
                          <div>
                            <h3>{doc.title}</h3>
                            <small>
                              {doc.last_synced_at
                                ? `最近同步 ${dateTime(doc.last_synced_at)}`
                                : "等待同步"}
                              {doc.last_error && ` · ${doc.last_error}`}
                            </small>
                          </div>
                          <a
                            href={doc.source_url}
                            target="_blank"
                            rel="noreferrer"
                          >
                            打开飞书原文 / 编辑 <ExternalLink size={14} />
                          </a>
                        </div>
                        <div className="pk-actions">
                          <button
                            className="secondary"
                            disabled={
                              busy ||
                              !doc.enabled ||
                              ["queued", "running"].includes(
                                doc.latest_job?.state || "",
                              )
                            }
                            onClick={() =>
                              void action(async () => {
                                await api(
                                  `/knowledge/documents/${doc.id}/sync`,
                                  { method: "POST" },
                                );
                              })
                            }
                          >
                            <RefreshCw size={14} />
                            重新同步
                          </button>
                          <span>
                            {!doc.enabled
                              ? "已停用"
                              : doc.latest_job?.state === "running"
                                ? "正在同步"
                                : doc.latest_job?.state === "queued"
                                  ? "等待同步"
                                  : ""}
                          </span>
                        </div>
                        {doc.versions
                          .filter((v) =>
                            ["pending", "approved"].includes(v.state),
                          )
                          .map((v) => (
                            <div className="pk-source-version" key={v.id}>
                              <label>
                                <input
                                  type="checkbox"
                                  checked={sourceIds.includes(v.id)}
                                  disabled={!doc.enabled || !!doc.last_error}
                                  onChange={(e) =>
                                    setSourceIds((ids) =>
                                      e.target.checked
                                        ? [...ids, v.id]
                                        : ids.filter((id) => id !== v.id),
                                    )
                                  }
                                />
                                修订 {v.source_revision} ·{" "}
                                {v.state === "approved" ? "可引用" : "待确认"} ·{" "}
                                {v.characters} 字符
                              </label>
                              <button
                                className="text-button"
                                onClick={() =>
                                  void action(async () => {
                                    setPreview(
                                      await api<Preview>(
                                        `/knowledge/versions/${v.id}`,
                                      ),
                                    );
                                  })
                                }
                              >
                                预览原文
                              </button>
                            </div>
                          ))}
                      </article>
                    ))}
                    {!bound.length && (
                      <p className="pk-muted">
                        此产品还没有来源文档。可以粘贴链接登记。
                      </p>
                    )}
                    {!!bound.length && (
                      <div className="pk-source-rebuild">
                        <p>
                          勾选来源后重建原文草稿，再使用 AI
                          整理。重建会替换当前已保存草稿，正式版本保留。
                        </p>
                        <button
                          className="secondary"
                          disabled={
                            locked ||
                            dirty ||
                            !sourceIds.length ||
                            sourceIds.length > 10
                          }
                          onClick={() =>
                            void action(() =>
                              post("assemble", {
                                source_version_ids: sourceIds,
                              }),
                            )
                          }
                        >
                          用所选来源重建草稿（{sourceIds.length}/10）
                        </button>
                      </div>
                    )}
                  </section>
                  {preview && (
                    <section className="pk-card">
                      <div className="pk-section-title">
                        <h2>{preview.title}</h2>
                        <button
                          className="text-button"
                          onClick={() => setPreview(null)}
                        >
                          收起原文
                        </button>
                      </div>
                      <p className="pk-muted">
                        同步快照 · 修订 {preview.version.source_revision} ·{" "}
                        {preview.version.state === "approved"
                          ? "已确认可引用"
                          : "待确认或已废弃"}
                      </p>
                      {!!preview.unsupported.length && (
                        <div className="pk-notice">
                          有 {preview.unsupported.length}{" "}
                          个图片、视频或特殊组件未解析，请结合飞书原文核对。
                        </div>
                      )}
                      <div className="pk-original-preview">
                        <KnowledgeText text={preview.text} />
                      </div>
                      {preview.version.state === "pending" && (
                        <button
                          className="primary"
                          disabled={busy}
                          onClick={() =>
                            void action(async () => {
                              const version = await api<Preview["version"]>(
                                `/knowledge/versions/${preview.version.id}/review`,
                                {
                                  method: "POST",
                                  body: JSON.stringify({
                                    expected_state: "pending",
                                    state: "approved",
                                  }),
                                },
                              );
                              setPreview({ ...preview, version });
                            })
                          }
                        >
                          <Check size={15} />
                          确认此来源可供引用
                        </button>
                      )}
                    </section>
                  )}
                </div>
              )}
              {tab === "publish" && canManage && (
                <div className="pk-publish">
                  <section className="pk-card">
                    <h2>发布规范版本</h2>
                    <p className="pk-muted">
                      正式版保存属性表、说明文档与来源引用。后续修改草稿不会自动改变正式版。
                    </p>
                    <ul className="pk-checks">
                      <li>
                        {selected.draft_text?.trim()
                          ? "✓ 已保存知识内容"
                          : "○ 尚未保存知识内容"}
                      </li>
                      <li>
                        {dirty
                          ? "○ 有未保存修改，请先保存"
                          : "✓ 当前没有未保存修改"}
                      </li>
                      {checks.map((c, i) => (
                        <li key={i} className={c.ready ? "" : "pk-warning"}>
                          {c.ready ? "✓" : "○"} {c.title} ·{" "}
                          {c.ready ? "来源已确认" : "来源需要检查或确认"}
                        </li>
                      ))}
                      {!checks.length && (
                        <li>当前为手动编写知识，未绑定飞书来源。</li>
                      )}
                    </ul>
                    {checks.some((c) => !c.ready) && (
                      <button
                        className="secondary"
                        onClick={() => setTab("original")}
                      >
                        检查原文与来源
                      </button>
                    )}
                    <fieldset className="pk-departments">
                      <legend>允许查询的部门</legend>
                      {(
                        Object.entries(departments) as [Department, string][]
                      ).map(([d, label]) => (
                        <label key={d}>
                          <input
                            type="checkbox"
                            checked={audience.includes(d)}
                            onChange={(e) =>
                              setAudience((a) =>
                                e.target.checked
                                  ? [...a, d]
                                  : a.filter((x) => x !== d),
                              )
                            }
                          />
                          {label}
                        </label>
                      ))}
                    </fieldset>
                    <div className="pk-actions">
                      <button
                        className="primary"
                        disabled={
                          locked || dirty || !publishReady || !audience.length
                        }
                        onClick={() =>
                          void action(() =>
                            post("publish", { departments: audience }),
                          )
                        }
                      >
                        发布规范版本
                      </button>
                      {published && (
                        <button
                          className="secondary"
                          disabled={locked || dirty}
                          onClick={() => void action(() => post("unpublish"))}
                        >
                          撤回发布
                        </button>
                      )}
                    </div>
                    <details>
                      <summary>预览本次将发布的内容</summary>
                      <StandardRead
                        content={selected.draft_content}
                        text={selected.draft_text || undefined}
                      />
                    </details>
                  </section>
                  {published && (
                    <section className="pk-card">
                      <h2>当前正式版 v{published.version}</h2>
                      <p>
                        发布于 {dateTime(published.created_at)} ·{" "}
                        {published.departments
                          .map((d) => departments[d])
                          .join("、")}
                      </p>
                      {!selected.publication_available && (
                        <p className="pk-notice">
                          来源已变化或不可用，此版本暂不提供查询。
                        </p>
                      )}
                      <StandardRead
                        content={published.content}
                        text={published.text}
                      />
                    </section>
                  )}
                </div>
              )}
            </>
          ))}
      </main>
    </div>
  );
}
