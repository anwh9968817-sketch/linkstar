import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ExternalLink, RefreshCw, BookOpen, Search } from "lucide-react";
import { api, dateTime } from "../../lib/api";
import type { components } from "../../lib/schema";
import "./knowledge.css";

type Library = components["schemas"]["LibraryView"];
type Preview = components["schemas"]["PreviewView"];
type Results = components["schemas"]["SearchView"];

const states: Record<string, string> = {
  queued: "等待 worker 同步",
  running: "正在读取飞书",
  succeeded: "同步成功",
  failed: "同步失败",
  cancelled: "已取消",
  pending: "待人工确认",
  approved: "已批准引用",
  retired: "已废弃",
};

export default function FeishuKnowledge() {
  const [library, setLibrary] = useState<Library | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [results, setResults] = useState<Results | null>(null);
  const [query, setQuery] = useState("");
  const [url, setUrl] = useState("");
  const [product, setProduct] = useState("");
  const load = useCallback(async () => {
    try {
      setLibrary(await api<Library>("/knowledge"));
    } catch (e) {
      setError((e as Error).message);
    }
  }, []);
  useEffect(() => {
    void load();
    const timer = setInterval(() => void load(), 5000);
    return () => clearInterval(timer);
  }, [load]);
  async function action(fn: () => Promise<unknown>) {
    setBusy(true);
    setError("");
    try {
      await fn();
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function register(e: FormEvent) {
    e.preventDefault();
    await action(async () => {
      await api("/knowledge/documents", {
        method: "POST",
        body: JSON.stringify({ source_url: url, product_key: product }),
      });
      setUrl("");
      setProduct("");
    });
  }
  return (
    <section className="panel feishu-library">
      <div className="section-heading">
        <h2>
          <BookOpen size={19} /> 资料来源
        </h2>
        <span>真实文档 · 只读同步</span>
      </div>
      <p>
        在这里添加、同步和确认飞书原文。选择左侧产品后，在「规范知识」整理内容，在「发布与权限」设置部门范围。
      </p>
      {error && (
        <div className="error-box" role="alert">
          {error}
        </div>
      )}
      {!library ? (
        <p>正在读取连接状态…</p>
      ) : (
        <>
          <div className={library.configured ? "upload-success" : "error-box"}>
            {library.configured
              ? "服务端凭据已配置。每份文档的实际权限和同步结果见下方。"
              : "尚未为本企业配置飞书凭据，请按项目运行说明配置服务端。"}
          </div>
          <form className="knowledge-form" onSubmit={register}>
            <label>
              飞书文档链接
              <input
                type="url"
                required
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://企业.feishu.cn/wiki/…"
              />
            </label>
            <label>
              商品标识
              <input
                required
                pattern="[a-zA-Z0-9_-]{1,80}"
                value={product}
                onChange={(e) => setProduct(e.target.value)}
                placeholder="例如 c316"
              />
            </label>
            <button className="primary" disabled={busy || !library.configured}>
              登记并同步
            </button>
          </form>
          <div className="knowledge-documents">
            {library.items.map((doc) => (
              <article key={doc.id}>
                <div className="knowledge-doc-heading">
                  <div>
                    <h3>{doc.title}</h3>
                    <small>
                      商品 {doc.product_key} ·{" "}
                      {doc.enabled ? "使用中" : "已停用"} · 最近成功同步{" "}
                      {doc.last_synced_at
                        ? dateTime(doc.last_synced_at)
                        : "尚无"}
                    </small>
                  </div>
                  <a href={doc.source_url} target="_blank" rel="noreferrer">
                    飞书原文 <ExternalLink size={14} />
                  </a>
                </div>
                {doc.latest_job && (
                  <p>
                    {states[doc.latest_job.state] || doc.latest_job.state}
                    {doc.latest_job.error_code &&
                      ` · ${doc.latest_job.error_code}`}
                  </p>
                )}
                {doc.last_error && (
                  <div className="error-box">
                    读取未完成：{doc.last_error}
                    。请检查应用的文档权限或重新同步。
                  </div>
                )}
                <div className="knowledge-actions">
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
                      void action(() =>
                        api(`/knowledge/documents/${doc.id}/sync`, {
                          method: "POST",
                        }),
                      )
                    }
                  >
                    <RefreshCw size={14} />
                    重新同步
                  </button>
                  <button
                    className="text-button"
                    disabled={busy}
                    onClick={() =>
                      void action(async () => {
                        await api(`/knowledge/documents/${doc.id}/toggle`, {
                          method: "POST",
                        });
                        setPreview(null);
                        setResults(null);
                      })
                    }
                  >
                    {doc.enabled ? "停用资料" : "恢复资料"}
                  </button>
                </div>
                {doc.versions.length === 0 && (
                  <p>同步完成后将在这里显示资料版本。</p>
                )}
                {doc.versions.map((v) => (
                  <div className="knowledge-version" key={v.id}>
                    <div>
                      <strong>
                        来源修订 {v.source_revision} · {states[v.state]}
                      </strong>
                      <small>
                        {v.characters.toLocaleString()} 字符 ·{" "}
                        {v.unsupported_count} 个组件未解析 ·{" "}
                        {dateTime(v.created_at)}
                      </small>
                    </div>
                    <button
                      className="secondary"
                      disabled={busy}
                      onClick={() =>
                        void action(async () =>
                          setPreview(
                            await api<Preview>(`/knowledge/versions/${v.id}`),
                          ),
                        )
                      }
                    >
                      预览版本
                    </button>
                  </div>
                ))}
              </article>
            ))}
          </div>
          {!library.items.length && (
            <p>尚未登记文档。粘贴产品资料链接即可开始。</p>
          )}
        </>
      )}
      {preview && (
        <div className="knowledge-preview">
          <div className="section-heading">
            <h3>{preview.title}</h3>
            <button className="text-button" onClick={() => setPreview(null)}>
              收起预览
            </button>
          </div>
          <p>
            修订 {preview.version.source_revision} ·{" "}
            {states[preview.version.state]} · SHA256{" "}
            <code>{preview.version.sha256}</code>
          </p>
          {preview.unsupported.length > 0 && (
            <p className="knowledge-warning">
              有 {preview.unsupported.length}{" "}
              个图片、视频或其他组件未解析。下方只展示提取到的文字；请结合飞书原文核对。
            </p>
          )}
          <div className="knowledge-text">{preview.text}</div>
          <div className="knowledge-actions">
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
                          expected_state: preview.version.state,
                          state: "approved",
                        }),
                      },
                    );
                    setPreview({ ...preview, version });
                    setResults(null);
                  })
                }
              >
                确认此版本可供引用
              </button>
            )}
            {preview.version.state !== "retired" && (
              <button
                className="secondary"
                disabled={busy}
                onClick={() =>
                  void action(async () => {
                    const version = await api<Preview["version"]>(
                      `/knowledge/versions/${preview.version.id}/review`,
                      {
                        method: "POST",
                        body: JSON.stringify({
                          expected_state: preview.version.state,
                          state: "retired",
                        }),
                      },
                    );
                    setPreview({ ...preview, version });
                    setResults(null);
                  })
                }
              >
                废弃此版本
              </button>
            )}
          </div>
        </div>
      )}
      <form
        className="knowledge-search"
        onSubmit={(e) => {
          e.preventDefault();
          void action(async () =>
            setResults(
              await api<Results>(
                `/knowledge/search?q=${encodeURIComponent(query)}`,
              ),
            ),
          );
        }}
      >
        <label>
          检索已批准资料
          <input
            minLength={2}
            maxLength={120}
            required
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="输入关键词，例如 供电、夜视"
          />
        </label>
        <button className="secondary" disabled={busy}>
          <Search size={15} />
          检索
        </button>
      </form>
      {results && (
        <div aria-live="polite">
          <p>
            找到 {results.items.length} 段资料。此处为关键词检索，不是 AI 回答。
          </p>
          {results.items.map((hit, i) => (
            <div className="knowledge-hit" key={`${hit.version_id}-${i}`}>
              <strong>
                {hit.title} · {hit.product_key}
              </strong>
              <p>{hit.text}</p>
              <a href={hit.source_url} target="_blank" rel="noreferrer">
                查看来源
              </a>
              <small>版本 {hit.version_id}</small>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
