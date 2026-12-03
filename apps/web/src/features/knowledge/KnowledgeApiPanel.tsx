import { useEffect, useState, type FormEvent } from "react";
import { api, dateTime } from "../../lib/api";
import type { components } from "../../lib/schema";

type Key = components["schemas"]["KeyView"];
type Created = components["schemas"]["CreatedKey"];
const departments = {
  content: "内容",
  bd: "达人 BD",
  selection: "选品",
  ads: "广告",
};
type Department = keyof typeof departments;

export default function KnowledgeApiPanel({
  canManage,
  provider = "local",
}: {
  canManage: boolean;
  provider?: "local" | "weknora";
}) {
  const [keys, setKeys] = useState<Key[]>([]),
    [name, setName] = useState("");
  const [scopes, setScopes] = useState<Department[]>(["content"]),
    [days, setDays] = useState(90);
  const [token, setToken] = useState(""),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function load() {
    try {
      setKeys(await api<Key[]>("/knowledge/api-keys"));
    } catch (e) {
      setError((e as Error).message);
    }
  }
  useEffect(() => {
    if (canManage) void load();
  }, [canManage]);
  async function create(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setToken("");
    try {
      const r = await api<Created>("/knowledge/api-keys", {
        method: "POST",
        body: JSON.stringify({ name, departments: scopes, expires_days: days }),
      });
      setToken(r.token);
      setName("");
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="pk-api">
      <div className="pk-section-title">
        <h2>API 接入</h2>
        <span>仅查询正式版本</span>
      </div>
      <p className="pk-muted">
        LinkStar 工作台使用登录身份查询。其他系统使用下方的只读 API
        密钥，查询范围取密钥部门与知识发布部门的交集。
      </p>
      <section className="pk-card">
        <h3>接口示例</h3>
        <p>
          {provider === "weknora"
            ? "按问题检索部门正式知识，返回文档片段、来源标识和检索分。"
            : "按产品获取规范版本，返回属性表、说明文档、QA、发布版本号与来源。"}
        </p>
        <pre>
          {provider === "weknora"
            ? `POST /api/v1/knowledge/external/weknora/search\nAuthorization: Bearer YOUR_KNOWLEDGE_API_KEY\nContent-Type: application/json\n\n{"query":"C316 的供电方式","department":"content"}`
            : `GET /api/v1/knowledge/external/products/c316\nAuthorization: Bearer YOUR_KNOWLEDGE_API_KEY\n\nGET /api/v1/knowledge/external/search?q=供电&department=content\nAuthorization: Bearer YOUR_KNOWLEDGE_API_KEY`}
        </pre>
        <p className="pk-muted">
          {provider === "weknora"
            ? "密钥只支持读取，无法管理 WeKnora。仅查询服务端配置的正式部门知识库；移出或停用正式文档后，后续查询不再返回。飞书原文的变更须同步并重新审核正式内容。"
            : "密钥只支持读取，无法新增、编辑或发布知识。停用来源或撤回发布后，该内容不再返回。"}
        </p>
      </section>
      {canManage && (
        <section className="pk-card">
          <h3>只读 API 密钥</h3>
          {error && (
            <div className="error-box" role="alert">
              {error}
            </div>
          )}
          <form onSubmit={create} className="pk-key-form">
            <label>
              用途名称
              <input
                required
                maxLength={80}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="例如：业务系统查询"
              />
            </label>
            <label>
              有效天数
              <input
                type="number"
                min={1}
                max={365}
                value={days}
                onChange={(e) => setDays(Number(e.target.value))}
              />
            </label>
            <fieldset>
              <legend>允许查询的部门</legend>
              {(Object.entries(departments) as [Department, string][]).map(
                ([k, v]) => (
                  <label key={k}>
                    <input
                      type="checkbox"
                      checked={scopes.includes(k)}
                      onChange={(e) =>
                        setScopes((s) =>
                          e.target.checked
                            ? [...s, k]
                            : s.filter((d) => d !== k),
                        )
                      }
                    />
                    {v}
                  </label>
                ),
              )}
            </fieldset>
            <button className="primary" disabled={busy || !scopes.length}>
              创建只读密钥
            </button>
          </form>
          {token && (
            <div className="pk-token">
              <strong>密钥仅本次显示，请保存到调用系统的服务端配置</strong>
              <code>{token}</code>
              <button className="secondary" onClick={() => setToken("")}>
                已保存，隐藏密钥
              </button>
            </div>
          )}
          <div className="pk-table-scroll">
            <table>
              <thead>
                <tr>
                  <th>名称 / 标识</th>
                  <th>部门</th>
                  <th>到期时间</th>
                  <th>状态</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                {keys.map((k) => (
                  <tr key={k.id}>
                    <td>
                      {k.name}
                      <small>{k.prefix}…</small>
                    </td>
                    <td>
                      {k.department_scopes
                        .map((d) => departments[d])
                        .join("、")}
                    </td>
                    <td>{dateTime(k.expires_at)}</td>
                    <td>
                      {k.revoked
                        ? "已撤销"
                        : new Date(k.expires_at) <= new Date()
                          ? "已过期"
                          : "使用中"}
                    </td>
                    <td>
                      <button
                        className="text-button"
                        disabled={busy || k.revoked}
                        onClick={async () => {
                          setBusy(true);
                          setError("");
                          try {
                            await api(`/knowledge/api-keys/${k.id}/revoke`, {
                              method: "POST",
                            });
                            await load();
                          } catch (e) {
                            setError((e as Error).message);
                          } finally {
                            setBusy(false);
                          }
                        }}
                      >
                        撤销
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!keys.length && <p className="pk-muted">尚未创建密钥。</p>}
        </section>
      )}
    </div>
  );
}
