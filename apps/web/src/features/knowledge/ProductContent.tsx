import { Fragment } from "react";
import type { components } from "../../lib/schema";

export type StandardContent = components["schemas"]["ProductContent"];
export type Attribute = components["schemas"]["ProductAttribute"];
export type Article = components["schemas"]["ProductArticle"];

export const emptyContent = (): StandardContent => ({
  schema_version: "product.v1",
  overview: "",
  attributes: [],
  documents: [],
});

function inline(text: string) {
  return text
    .split(/(\*\*[^*]+\*\*|`[^`]+`)/g)
    .map((part, i) =>
      part.startsWith("**") ? (
        <strong key={i}>{part.slice(2, -2)}</strong>
      ) : part.startsWith("`") ? (
        <code key={i}>{part.slice(1, -1)}</code>
      ) : (
        <Fragment key={i}>{part}</Fragment>
      ),
    );
}

export function KnowledgeText({ text }: { text: string }) {
  const lines = text.split("\n");
  const blocks = [];
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line.trim() || /^---+$/.test(line.trim())) continue;
    if (line.startsWith("```")) {
      const code = [];
      while (++i < lines.length && !lines[i].startsWith("```"))
        code.push(lines[i]);
      blocks.push(<pre key={i}>{code.join("\n")}</pre>);
      continue;
    }
    if (
      line.trim().startsWith("|") &&
      lines[i + 1]?.match(/^\s*\|[- :|]+\|\s*$/)
    ) {
      const cells = (s: string) =>
        s
          .trim()
          .replace(/^\||\|$/g, "")
          .split("|")
          .map((t) => t.trim());
      const head = cells(line),
        rows = [];
      i += 2;
      while (i < lines.length && lines[i].trim().startsWith("|"))
        rows.push(cells(lines[i++]));
      i--;
      blocks.push(
        <div className="pk-table-scroll" key={i}>
          <table>
            <thead>
              <tr>
                {head.map((t, j) => (
                  <th key={j}>{inline(t)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, k) => (
                <tr key={k}>
                  {r.map((t, j) => (
                    <td key={j}>{inline(t)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>,
      );
      continue;
    }
    const heading = line.match(/^(#{1,6})\s+(.+)$/);
    if (heading) {
      blocks.push(
        heading[1].length <= 2 ? (
          <h3 key={i}>{inline(heading[2])}</h3>
        ) : (
          <h4 key={i}>{inline(heading[2])}</h4>
        ),
      );
      continue;
    }
    if (line.startsWith("> ")) {
      blocks.push(<blockquote key={i}>{inline(line.slice(2))}</blockquote>);
      continue;
    }
    if (/^\s*[-*]\s/.test(line)) {
      blocks.push(
        <p className="pk-list-line" key={i}>
          • {inline(line.replace(/^\s*[-*]\s/, ""))}
        </p>,
      );
      continue;
    }
    blocks.push(<p key={i}>{inline(line)}</p>);
  }
  return <div className="pk-prose">{blocks}</div>;
}

export function StandardRead({
  content,
  text,
}: {
  content: StandardContent | null;
  text?: string;
}) {
  if (!content) return <KnowledgeText text={text || "尚未整理规范知识。"} />;
  return (
    <div className="pk-standard-read">
      {content.overview && (
        <section>
          <h3>产品概述</h3>
          <KnowledgeText text={content.overview} />
        </section>
      )}
      {!!content.attributes?.length && (
        <section>
          <h3>产品属性</h3>
          <div className="pk-table-scroll">
            <table>
              <thead>
                <tr>
                  <th>属性</th>
                  <th>值</th>
                  <th>单位</th>
                  <th>适用条件</th>
                  <th>依据</th>
                </tr>
              </thead>
              <tbody>
                {content.attributes.map((a, i) => (
                  <tr key={i}>
                    <th>{a.name}</th>
                    <td>{a.value}</td>
                    <td>{a.unit || "—"}</td>
                    <td>{a.condition || "—"}</td>
                    <td>{a.evidence || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
      {content.documents?.map((d) => (
        <section key={d.id} id={`article-${d.id}`}>
          <h3>{d.title}</h3>
          <KnowledgeText text={d.body} />
        </section>
      ))}
      {!content.overview &&
        !content.attributes?.length &&
        !content.documents?.length && (
          <p className="pk-muted">尚未填写规范知识。</p>
        )}
    </div>
  );
}
