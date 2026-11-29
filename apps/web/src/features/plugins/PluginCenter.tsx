import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ArrowRight, Database, Loader2, Puzzle, RefreshCw } from "lucide-react";
import { api, departmentLabel, type Auth } from "../../lib/api";
import type { components } from "../../lib/schema";
import "./plugins.css";

export type Plugin = components["schemas"]["PluginView"];
export type PluginPage = components["schemas"]["PluginPage"];

export default function PluginCenter({
  auth,
  generation,
  refresh,
}: {
  auth: Auth;
  generation: number;
  refresh: () => void;
}) {
  const [params] = useSearchParams();
  const [kind, setKind] = useState(
    params.get("kind") === "connector" ? "connector" : "strategy",
  );
  const [department, setDepartment] = useState("");
  const [data, setData] = useState<PluginPage | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  useEffect(() => {
    let active = true;
    api<PluginPage>("/plugins")
      .then((value) => {
        if (active) {
          setData(value);
          setError("");
        }
      })
      .catch((err) => {
        if (active) setError((err as Error).message);
      });
    return () => {
      active = false;
    };
  }, [generation]);
  useEffect(() => {
    setKind(params.get("kind") === "connector" ? "connector" : "strategy");
  }, [params]);
  async function toggle(plugin: Plugin) {
    setBusy(plugin.manifest.id);
    setError("");
    try {
      const updated = await api<Plugin>(`/plugins/${plugin.manifest.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          enabled: !plugin.enabled,
          expected_revision: plugin.revision,
        }),
      });
      setData((old) =>
        old
          ? {
              ...old,
              items: old.items.map((p) =>
                p.manifest.id === updated.manifest.id ? updated : p,
              ),
            }
          : old,
      );
      refresh();
    } catch (err) {
      setError((err as Error).message);
      refresh();
    } finally {
      setBusy("");
    }
  }
  const items =
    data?.items.filter(
      (p) =>
        p.manifest.kind === kind &&
        (!department ||
          p.manifest.departments.includes(
            department as "content" | "bd" | "selection" | "ads",
          )),
    ) ?? [];
  return (
    <div className="plugins-page">
      <div className="plugins-heading">
        <div>
          <small>YOUR METHODS, YOUR WORKFLOW</small>
          <h1>为团队选择合适的方法</h1>
          <p>方法决定如何分析，数据连接决定从哪里取得资料。</p>
        </div>
        <button className="secondary" onClick={refresh}>
          <RefreshCw size={16} />
          刷新
        </button>
      </div>
      <div className="plugins-explainer panel">
        <Puzzle size={22} />
        <div>
          <strong>同一份资料，可以使用不同策略</strong>
          <p>
            例如，在选品任务中对比贡献利润与目标利润策略。每个任务会保留当次使用的方法、参数和版本。
          </p>
          <small>
            当前内置插件仅处理合成资料。FastMoss、Kalodata
            等真实平台适配器尚未安装；启用演示连接不代表已连接店铺。
          </small>
        </div>
      </div>
      {error && (
        <div role="alert" className="error-box">
          {error}
        </div>
      )}
      <div className="plugins-toolbar">
        <div role="group" aria-label="插件类型">
          <button
            className={kind === "strategy" ? "primary" : "secondary"}
            onClick={() => setKind("strategy")}
          >
            <Puzzle size={16} />
            业务策略
          </button>
          <button
            className={kind === "connector" ? "primary" : "secondary"}
            onClick={() => setKind("connector")}
          >
            <Database size={16} />
            数据连接
          </button>
        </div>
        <label>
          适用部门
          <select
            value={department}
            onChange={(e) => setDepartment(e.target.value)}
          >
            <option value="">全部授权部门</option>
            {Object.entries(departmentLabel)
              .filter(
                ([key]) =>
                  auth.membership.role === "owner" ||
                  (auth.membership.department_scopes as string[]).includes(key),
              )
              .map(([key, name]) => (
                <option key={key} value={key}>
                  {name}
                </option>
              ))}
          </select>
        </label>
      </div>
      {!data && !error ? (
        <p>
          <Loader2 className="spin" size={18} />
          正在读取插件…
        </p>
      ) : (
        <div className="plugins-grid">
          {items.map((p) => (
            <article key={p.manifest.id} className="panel plugin-card">
              <div className="plugin-card-top">
                <span className="plugin-icon">
                  {kind === "strategy" ? (
                    <Puzzle size={21} />
                  ) : (
                    <Database size={21} />
                  )}
                </span>
                <span className={`plugin-state ${p.enabled ? "on" : "off"}`}>
                  {p.enabled ? "已启用 · 演示" : "已停用"}
                </span>
              </div>
              <h2>{p.manifest.name}</h2>
              <p>{p.manifest.description}</p>
              <div className="plugin-tags">
                {p.manifest.departments
                  .filter(
                    (d) =>
                      auth.membership.role === "owner" ||
                      (auth.membership.department_scopes as string[]).includes(
                        d,
                      ),
                  )
                  .map((d) => (
                    <span key={d}>{departmentLabel[d]}</span>
                  ))}
                <span>v{p.manifest.version}</span>
              </div>
              <div className="plugin-card-bottom">
                {p.manifest.kind === "strategy" && p.enabled ? (
                  <Link
                    className="plugin-use"
                    to={`/new-task?template=${p.template_key}&strategy=${p.manifest.id}`}
                  >
                    使用此方法
                    <ArrowRight size={14} />
                  </Link>
                ) : (
                  <small>
                    {kind === "connector"
                      ? "仅提供本地合成资料"
                      : "启用后可用于新任务"}
                  </small>
                )}
                {data?.can_manage && (
                  <button
                    className="secondary"
                    disabled={!!busy}
                    onClick={() => toggle(p)}
                    aria-label={`${p.enabled ? "停用" : "启用"}${p.manifest.name}`}
                  >
                    {busy === p.manifest.id && (
                      <Loader2 size={14} className="spin" />
                    )}
                    {p.enabled ? "停用" : "启用"}
                  </button>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
      {data && !items.length && (
        <div className="panel plugins-empty">当前范围没有可用插件。</div>
      )}
      <div className="plugins-footnote">
        <strong>启停会影响后续执行</strong>
        <p>
          停用策略或数据连接后，新任务无法使用它，进行中的任务会在下一次检查时停止并显示原因；已生成的成果继续保留。重新启用后，可在任务详情重试。当前由企业负责人管理启停。
        </p>
        <p>
          新增插件通过项目内注册与版本发布交付，暂不提供在线下载、上传代码或任意第三方插件安装。
        </p>
      </div>
    </div>
  );
}
