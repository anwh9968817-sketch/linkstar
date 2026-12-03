import { useCallback, useEffect, useState, type FormEvent } from "react";
import { BookOpen, Plus, RefreshCw, Search, Sparkles } from "lucide-react";
import type { components } from "../../lib/schema";
import { api } from "../../lib/api";
import "./knowledge.css";

type Page = components["schemas"]["CollectionsView"];
type Collection = components["schemas"]["CollectionView"];
type Library = components["schemas"]["LibraryView"];
type Results = components["schemas"]["CollectionResults"];
const departments = {
  content: "内容制作",
  bd: "达人合作",
  selection: "选品研究",
  ads: "广告增长",
};
type Department = keyof typeof departments;
const jobLabels: Record<string, string> = {
  queued: "等待整理",
  running: "模型整理中",
  succeeded: "草稿已生成",
  failed: "整理失败",
};

export default function KnowledgeCollections({
  canManage,
  mode,
  onOpenSources,
  onOpenEdit,
}: {
  canManage: boolean;
  mode: "edit" | "publish" | "search";
  onOpenSources: () => void;
  onOpenEdit: () => void;
}) {
  const [page, setPage] = useState<Page | null>(null);
  const [library, setLibrary] = useState<Library | null>(null);
  const [selected, setSelected] = useState<Collection | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [text, setText] = useState("");
  const [dirty, setDirty] = useState(false);
  const [sourceIds, setSourceIds] = useState<string[]>([]);
  const [audience, setAudience] = useState<Department[]>(["content"]);
  const [newName, setNewName] = useState("");
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Results | null>(null);
  const reload = useCallback(async () => {
    try {
      setPage(await api<Page>("/knowledge/collections"));
      if (canManage) setLibrary(await api<Library>("/knowledge"));
    } catch (e) {
      setError((e as Error).message);
    }
  }, [canManage]);
  useEffect(() => {
    void reload();
    const timer = setInterval(() => void reload(), 5000);
    return () => clearInterval(timer);
  }, [reload]);
  useEffect(() => {
    if (!selected && page?.items[0]) choose(page.items[0]);
  }, [page, selected]);
  function choose(item: Collection) {
    setSelected(item);
    setName(item.name);
    setDescription(item.description);
    setText(item.draft_text || "");
    setDirty(false);
    setSourceIds([]);
    setAudience(item.publication?.departments || ["content"]);
  }
  async function action(fn: () => Promise<Collection | void>) {
    setBusy(true);
    setError("");
    setResults(null);
    try {
      const item = await fn();
      if (item) choose(item);
      await reload();
      return true;
    } catch (e) {
      setError((e as Error).message);
      return false;
    } finally {
      setBusy(false);
    }
  }
  async function create(e: FormEvent) {
    e.preventDefault();
    const created = await action(() =>
      api<Collection>("/knowledge/collections", {
        method: "POST",
        body: JSON.stringify({ name: newName }),
      }),
    );
    if (created) {
      setNewName("");
      setCreating(false);
    }
  }
  const fresh = page?.items.find((i) => i.id === selected?.id);
  const newer = !!(fresh && selected && fresh.revision !== selected.revision);
  const activeJob =
    fresh?.latest_summary &&
    ["queued", "running"].includes(fresh.latest_summary.state);
  const unavailable = busy || newer || !!activeJob;
  const versioned = (extra: object = {}) =>
    JSON.stringify({ expected_revision: selected?.revision, ...extra });
  function post(suffix: string, extra: object = {}) {
    return api<Collection>(`/knowledge/collections/${selected!.id}/${suffix}`, {
      method: "POST",
      body: versioned(extra),
    });
  }
  const sourceChecks = (fresh?.source_refs || []).map((ref) => {
    const doc = library?.items.find((d) =>
      d.versions.some((v) => v.id === ref.version_id),
    );
    const version = doc?.versions.find((v) => v.id === ref.version_id);
    return {
      title: String(ref.title || "来源文档"),
      ready: !!(
        doc?.enabled &&
        !doc.last_error &&
        version?.state === "approved"
      ),
    };
  });
  const sourcesReady = !!library && sourceChecks.every((s) => s.ready);
  return (
    <section className="panel feishu-library collection-library">
      <div className="section-heading">
        <h2>
          <BookOpen size={19} />
          {mode === "edit"
            ? "知识整理"
            : mode === "publish"
              ? "发布与权限"
              : "知识查询"}
        </h2>
        {canManage && mode === "edit" && (
          <button className="secondary" onClick={() => setCreating((v) => !v)}>
            <Plus size={15} /> {creating ? "收起新建" : "新建知识合集"}
          </button>
        )}
      </div>
      <p>
        {mode === "edit"
          ? "选择一个知识合集，集中整理内容。来源同步与发布权限在各自入口管理。"
          : mode === "publish"
            ? "检查保存的草稿和来源状态，选择允许查询的部门后发布。"
            : "这里仅查询已发布且来源有效的内容，草稿不会参与查询。"}
      </p>
      {error && (
        <div className="error-box" role="alert">
          {error}
        </div>
      )}
      {canManage && mode === "edit" && creating && (
        <>
          <form className="knowledge-search" onSubmit={create}>
            <label>
              新建知识合集
              <input
                required
                maxLength={120}
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="例如 C316 产品知识合集"
              />
            </label>
            <button className="primary" disabled={busy}>
              <Plus size={15} />
              新建
            </button>
          </form>
        </>
      )}
      {mode !== "search" &&
        (!page ? (
          <p>正在加载知识合集…</p>
        ) : (
          <div className="collection-cards">
            {page.items.map((item) => (
              <button
                key={item.id}
                className={`collection-card ${selected?.id === item.id ? "is-selected" : ""}`}
                onClick={() => {
                  if (!dirty) choose(item);
                  else
                    setError(
                      "当前草稿有未保存的修改，请先保存，或点击重新加载放弃修改。",
                    );
                }}
              >
                <strong>{item.name}</strong>
                <small>
                  {item.publication
                    ? item.publication_available
                      ? `已发布第 ${item.publication.version} 版`
                      : "来源变化，查询暂不可用"
                    : "未发布"}
                </small>
                {canManage && <small>草稿修订 {item.revision}</small>}
              </button>
            ))}
            {!page.items.length && <p>暂无可查看的知识合集。</p>}
          </div>
        ))}
      {selected && mode !== "search" && (
        <div className="collection-editor">
          <div className="collection-context">
            <div>
              <small>当前知识合集</small>
              <h3>{selected.name}</h3>
            </div>
            <span>
              {selected.publication
                ? `正式版 v${selected.publication.version}`
                : "尚未发布"}
            </span>
          </div>
          {canManage && mode === "edit" && (
            <>
              <div className="section-heading">
                <h3>编辑合集草稿</h3>
                <button
                  className="text-button"
                  disabled={busy}
                  onClick={() =>
                    void action(() =>
                      api<Collection>(`/knowledge/collections/${selected.id}`),
                    )
                  }
                >
                  <RefreshCw size={14} />
                  重新加载
                </button>
              </div>
              {newer && (
                <p className="knowledge-warning">
                  服务端有更新版本。请先保留未保存的文字，再重新加载最新草稿。
                </p>
              )}
              {fresh?.latest_summary && (
                <p>
                  {jobLabels[fresh.latest_summary.state] ||
                    fresh.latest_summary.state}
                  {fresh.latest_summary.error_code &&
                    ` · ${fresh.latest_summary.error_code}`}
                  {fresh.latest_summary.state === "succeeded" &&
                    newer &&
                    "，请重新加载查看。"}
                </p>
              )}
              <div className="collection-fields">
                <label>
                  合集名称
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
                  说明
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
              <details>
                <summary>从飞书资料汇编</summary>
                <p>
                  勾选来源后汇编为原文草稿，来源版本会随合集保存。待确认来源可用于草稿，正式发布前必须确认。汇编会替换已保存的草稿正文。
                </p>
                <div className="collection-sources">
                  {library?.items.flatMap((doc) =>
                    doc.enabled && !doc.last_error
                      ? doc.versions
                          .filter((v) =>
                            ["pending", "approved"].includes(v.state),
                          )
                          .map((v) => (
                            <label key={v.id}>
                              <input
                                type="checkbox"
                                checked={sourceIds.includes(v.id)}
                                onChange={(e) =>
                                  setSourceIds((ids) =>
                                    e.target.checked
                                      ? [...ids, v.id]
                                      : ids.filter((id) => id !== v.id),
                                  )
                                }
                              />
                              {doc.title} · 修订 {v.source_revision}
                            </label>
                          ))
                      : [],
                  )}
                  {!library?.items.some(
                    (d) =>
                      d.enabled &&
                      !d.last_error &&
                      d.versions.some((v) =>
                        ["pending", "approved"].includes(v.state),
                      ),
                  ) && (
                    <p>
                      还没有可用来源。请前往「资料来源」添加并同步飞书文档。
                    </p>
                  )}
                </div>
                <button
                  className="secondary"
                  disabled={
                    unavailable ||
                    dirty ||
                    sourceIds.length === 0 ||
                    sourceIds.length > 10
                  }
                  onClick={() =>
                    void action(() =>
                      post("assemble", { source_version_ids: sourceIds }),
                    )
                  }
                >
                  汇编所选原文
                </button>
                <button className="text-button" onClick={onOpenSources}>
                  管理资料来源 →
                </button>
              </details>
              <label className="collection-body-label">
                草稿正文
                <textarea
                  rows={16}
                  maxLength={80000}
                  value={text}
                  onChange={(e) => {
                    setText(e.target.value);
                    setDirty(true);
                  }}
                  placeholder="可直接编写知识正文，也可先汇编来源，再用火山模型整理。"
                />
              </label>
              <div className="knowledge-actions">
                <button
                  className="primary"
                  disabled={unavailable || !dirty || !name.trim()}
                  onClick={() =>
                    void action(() =>
                      api<Collection>(`/knowledge/collections/${selected.id}`, {
                        method: "PATCH",
                        body: versioned({
                          name,
                          description,
                          draft_text: text,
                        }),
                      }),
                    )
                  }
                >
                  保存草稿
                </button>
                <button
                  className="secondary"
                  disabled={
                    unavailable || dirty || !text.trim() || !page?.model_ready
                  }
                  onClick={() => void action(() => post("summarize"))}
                >
                  <Sparkles size={15} />
                  火山模型整理草稿
                </button>
                <span>
                  {dirty
                    ? "有未保存修改，请先保存。"
                    : "模型整理仅更新草稿，发布内容保持不变。"}
                </span>
              </div>
              <p>
                点击模型整理，会将当前草稿发送到你配置的火山引擎模型；不启用联网搜索。结果需人工核对。
              </p>
              <details className="knowledge-model-info">
                <summary>整理模型与处理方式</summary>
                <p>
                  {page?.model_ready
                    ? `火山引擎 ${page.model_name}`
                    : "尚未配置模型"}
                  。仅整理草稿，需人工审核。
                </p>
              </details>
            </>
          )}
          {canManage && mode === "publish" && (
            <>
              <div className="collection-review">
                <h3>发布前检查</h3>
                <p>
                  {dirty
                    ? "有未保存的修改，请回到知识整理保存后再发布。"
                    : newer
                      ? "草稿已更新，请回到知识整理重新加载并核对。"
                      : "将发布以下已保存的草稿。发布后，编辑草稿不会改变正式版。"}
                </p>
                <button className="text-button" onClick={onOpenEdit}>
                  返回知识整理 →
                </button>
                <ul className="collection-checks">
                  <li>{text.trim() ? "✓ 已有草稿内容" : "○ 尚未填写草稿"}</li>
                  <li>
                    {sourceChecks.length
                      ? `已关联 ${sourceChecks.length} 份来源`
                      : "当前为手动编写内容，未关联飞书来源"}
                  </li>
                  {sourceChecks.map((s, i) => (
                    <li key={i} className={s.ready ? "" : "knowledge-warning"}>
                      {s.ready ? "✓" : "○"} {s.title} ·{" "}
                      {s.ready ? "已确认可引用" : "需要检查或确认"}
                    </li>
                  ))}
                </ul>
                {!sourcesReady && (
                  <button className="secondary" onClick={onOpenSources}>
                    前往资料来源检查
                  </button>
                )}
                <details>
                  <summary>
                    查看本次待发布内容 · {text.length.toLocaleString()} 字符
                  </summary>
                  <div className="knowledge-text">{text || "暂无草稿内容"}</div>
                </details>
              </div>
              <div className="collection-audience">
                <strong>允许查询的部门</strong>
                {(Object.entries(departments) as [Department, string][]).map(
                  ([key, label]) => (
                    <label key={key}>
                      <input
                        type="checkbox"
                        checked={audience.includes(key)}
                        onChange={(e) =>
                          setAudience((a) =>
                            e.target.checked
                              ? [...a, key]
                              : a.filter((d) => d !== key),
                          )
                        }
                      />
                      {label}
                    </label>
                  ),
                )}
              </div>
              <div className="knowledge-actions">
                <button
                  className="primary"
                  disabled={
                    unavailable ||
                    dirty ||
                    !text.trim() ||
                    !audience.length ||
                    !sourcesReady
                  }
                  onClick={() =>
                    void action(() =>
                      post("publish", { departments: audience }),
                    )
                  }
                >
                  发布当前草稿
                </button>
                {selected.publication && (
                  <button
                    className="secondary"
                    disabled={unavailable || dirty}
                    onClick={() => void action(() => post("unpublish"))}
                  >
                    撤回发布
                  </button>
                )}
              </div>
            </>
          )}
          {mode === "publish" && selected.publication && (
            <div className="collection-publication">
              <h3>已发布第 {selected.publication.version} 版</h3>
              {!selected.publication_available && (
                <p className="knowledge-warning">
                  来源已变化或不可用，当前版本已停止参与应用查询，请检查后重新整理发布。
                </p>
              )}
              <p>
                查询范围：
                {selected.publication.departments
                  .map((d) => departments[d])
                  .join("、")}
              </p>
              <div className="knowledge-text">{selected.publication.text}</div>
              {selected.publication.source_refs.map((ref, i) => (
                <p key={i}>
                  <a
                    href={String(ref.source_url)}
                    target="_blank"
                    rel="noreferrer"
                  >
                    来源 {i + 1}：{String(ref.title)}
                  </a>{" "}
                  · 修订 {String(ref.source_revision)}
                </p>
              ))}
            </div>
          )}
        </div>
      )}
      {mode === "search" && (
        <>
          <form
            className="knowledge-search"
            onSubmit={(e) => {
              e.preventDefault();
              void action(async () => {
                setResults(
                  await api<Results>(
                    `/knowledge/collections/search?q=${encodeURIComponent(query)}`,
                  ),
                );
              });
            }}
          >
            <label>
              查询已发布知识
              <input
                required
                minLength={2}
                maxLength={120}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="输入关键词"
              />
            </label>
            <button className="secondary" disabled={busy}>
              <Search size={15} />
              查询
            </button>
          </form>
          {results && (
            <div aria-live="polite">
              <p>找到 {results.items.length} 个有权访问的知识合集。</p>
              {results.items.map((hit) => (
                <div className="knowledge-hit" key={hit.publication_id}>
                  <strong>
                    {hit.title} · 第 {hit.version} 版
                  </strong>
                  <p>{hit.text}</p>
                  <small>发布版本 {hit.publication_id}</small>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </section>
  );
}
