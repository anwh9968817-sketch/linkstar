import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { BookOpen, Search } from "lucide-react";
import { api } from "../../lib/api";
import type { components } from "../../lib/schema";
import { StandardRead } from "./ProductContent";
import "./knowledge-center.css";

type Results = components["schemas"]["CollectionResults"];
type Collection = components["schemas"]["CollectionView"];

export default function PublishedKnowledge({
  department,
}: {
  department: string;
}) {
  const [query, setQuery] = useState(""),
    [results, setResults] = useState<Results | null>(null),
    [selected, setSelected] = useState<Collection | null>(null),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  useEffect(() => {
    setResults(null);
    setSelected(null);
    setError("");
    setQuery("");
  }, [department]);
  async function search(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setSelected(null);
    try {
      setResults(
        await api<Results>(
          `/knowledge/collections/search?q=${encodeURIComponent(query)}&department=${encodeURIComponent(department)}`,
        ),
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
          <BookOpen size={18} /> 产品知识查询
        </h2>
        <Link to="/knowledge-center">打开独立知识库 →</Link>
      </div>
      <p>查询本部门获授权的正式产品知识，草稿不会参与查询。</p>
      {error && (
        <div className="error-box" role="alert">
          {error}
        </div>
      )}
      <form onSubmit={search}>
        <input
          aria-label="查询部门产品知识"
          required
          minLength={2}
          maxLength={120}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="输入产品名称、标识或参数关键词"
        />
        <button className="secondary" disabled={busy}>
          <Search size={15} />
          查询知识
        </button>
      </form>
      {results && (
        <>
          <small>找到 {results.items.length} 份正式知识</small>
          {results.items.map((hit) => (
            <article className="knowledge-hit" key={hit.publication_id}>
              <strong>
                {hit.title} · {hit.product_key} · v{hit.version}
              </strong>
              <p>{hit.text}</p>
              <button
                className="text-button"
                disabled={busy}
                onClick={async () => {
                  setBusy(true);
                  setError("");
                  try {
                    const result = await api<Collection>(
                      `/knowledge/collections/${hit.collection_id}`,
                    );
                    if (
                      !result.publication_available ||
                      !result.publication?.departments.includes(
                        department as "content",
                      )
                    ) {
                      setError("该版本已不可用于当前部门，请重新查询。");
                      return;
                    }
                    setSelected(result);
                  } catch (e) {
                    setError((e as Error).message);
                  } finally {
                    setBusy(false);
                  }
                }}
              >
                查看规范版
              </button>
            </article>
          ))}
        </>
      )}
      {selected?.publication && (
        <div className="pk-shell pk-card">
          <div className="section-heading">
            <h3>
              {selected.publication.title} · 正式版 v
              {selected.publication.version}
            </h3>
            <button className="text-button" onClick={() => setSelected(null)}>
              收起
            </button>
          </div>
          <StandardRead
            content={selected.publication.content}
            text={selected.publication.text}
          />
        </div>
      )}
    </section>
  );
}
