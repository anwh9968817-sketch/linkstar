import { useEffect, useId, useRef, useState } from "react";
import {
  ArrowDownToLine,
  ArrowDownRight,
  ArrowUpRight,
  BarChart3,
  Check,
  ChevronRight,
  CircleHelp,
  ClipboardList,
  Expand,
  Info,
  Loader2,
  RefreshCw,
  ShieldCheck,
  Store,
  X,
} from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../../lib/api";
import type { components } from "../../lib/schema";
import "./overview.css";

type Overview = components["schemas"]["BusinessOverview"];
type Mix = components["schemas"]["BusinessMix"];
type Trend = components["schemas"]["BusinessTrend"];
const modeNames = { demo: "合成演示", imported: "文件导入", live: "平台数据" };
const colors = ["#b57d9f", "#7d9fca", "#89ad9a", "#c9ae78"];
const count = (value: number | null | undefined) =>
  value == null ? "—" : new Intl.NumberFormat("zh-CN").format(value);
const percent = (value: string | null | undefined) =>
  value == null ? "—" : `${(Number(value) * 100).toFixed(1)}%`;
const shortDate = (date: string) => date.slice(5).replace("-", "/");
const money = (
  value: string | number | null | undefined,
  currency = "USD",
  compact = false,
) =>
  value == null
    ? "—"
    : new Intl.NumberFormat("en-US", {
        style: "currency",
        currency,
        maximumFractionDigits: 2,
        notation: compact ? "compact" : "standard",
      }).format(Number(value));

function SourceTag({ mode }: { mode: Overview["data_mode"] }) {
  return (
    <span className="bo-source">
      <i />
      {modeNames[mode]} · 非实时
    </span>
  );
}

function TrendChart({ rows, currency }: { rows: Trend[]; currency: string }) {
  const id = useId().replaceAll(":", "");
  const [active, setActive] = useState<number | null>(null);
  const width = 820,
    height = 258,
    left = 62,
    right = 48,
    top = 26,
    bottom = 38;
  const plotWidth = width - left - right,
    plotHeight = height - top - bottom;
  const maxMoney = Math.max(
    100,
    Math.ceil(Math.max(...rows.map((r) => Number(r.gmv || 0)), 1) / 100) * 100,
  );
  const maxOrders = Math.max(
    4,
    Math.ceil(Math.max(...rows.map((r) => r.orders || 0), 1) / 4) * 4,
  );
  const x = (i: number) =>
    left +
    (rows.length === 1 ? plotWidth / 2 : (i / (rows.length - 1)) * plotWidth);
  const y = (value: number, max: number) =>
    top + plotHeight - (value / max) * plotHeight;
  function line(key: "gmv" | "orders", max: number) {
    let connected = false;
    return rows
      .map((r, i) => {
        if (r[key] == null) {
          connected = false;
          return "";
        }
        const point = `${connected ? "L" : "M"}${x(i)},${y(Number(r[key]), max)}`;
        connected = true;
        return point;
      })
      .join(" ");
  }
  const gmvLine = line("gmv", maxMoney),
    ordersLine = line("orders", maxOrders);
  const selected = active == null ? null : rows[active];
  const tickStep = Math.max(1, Math.ceil((rows.length - 1) / 5));
  return (
    <div className="bo-trend-wrap">
      <div className="bo-chart-legend">
        <span>
          <i style={{ background: colors[0] }} />
          成交 GMV（左轴）
        </span>
        <span>
          <i style={{ background: colors[1] }} />
          支付订单（右轴）
        </span>
      </div>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="成交 GMV 与支付订单每日趋势，金额使用左轴，订单数使用右轴；下方可查看完整数据表。"
        className="bo-trend"
      >
        <defs>
          <linearGradient id={`area-${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={colors[0]} stopOpacity=".18" />
            <stop offset="100%" stopColor={colors[0]} stopOpacity=".015" />
          </linearGradient>
        </defs>
        {[0, 1, 2, 3, 4].map((t) => (
          <g key={t}>
            <line
              x1={left}
              x2={width - right}
              y1={top + (plotHeight * t) / 4}
              y2={top + (plotHeight * t) / 4}
              stroke="var(--bo-line)"
              strokeDasharray="3 5"
            />
            <text
              x={left - 12}
              y={top + (plotHeight * t) / 4 + 4}
              textAnchor="end"
            >
              {money((maxMoney * (4 - t)) / 4, currency, true)}
            </text>
            <text x={width - right + 13} y={top + (plotHeight * t) / 4 + 4}>
              {Math.round((maxOrders * (4 - t)) / 4)}
            </text>
          </g>
        ))}
        {rows.every((r) => r.observed) && (
          <path
            d={`${gmvLine} L${x(rows.length - 1)},${top + plotHeight} L${x(0)},${top + plotHeight} Z`}
            fill={`url(#area-${id})`}
          />
        )}
        <path
          d={gmvLine}
          fill="none"
          stroke={colors[0]}
          strokeWidth="2.6"
          strokeLinejoin="round"
        />
        <path
          d={ordersLine}
          fill="none"
          stroke={colors[1]}
          strokeWidth="2"
          strokeDasharray="5 5"
          strokeLinejoin="round"
        />
        {rows.map((row, i) => (
          <g key={row.date}>
            {(i % tickStep === 0 || i === rows.length - 1) && (
              <text x={x(i)} y={height - 12} textAnchor="middle">
                {shortDate(row.date)}
              </text>
            )}
            {row.observed && (
              <g
                tabIndex={0}
                role="button"
                aria-label={`${row.date}，GMV ${money(row.gmv, currency)}，支付订单 ${row.orders}`}
                onFocus={() => setActive(i)}
                onBlur={() => setActive(null)}
                onMouseEnter={() => setActive(i)}
                onMouseLeave={() => setActive(null)}
                onClick={() => setActive(i)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") setActive(i);
                }}
              >
                <circle
                  cx={x(i)}
                  cy={y(Number(row.gmv), maxMoney)}
                  r="12"
                  fill="transparent"
                />
                <circle
                  cx={x(i)}
                  cy={y(Number(row.gmv), maxMoney)}
                  r={active === i ? 5 : rows.length <= 31 ? 3 : 0}
                  fill="var(--bo-panel)"
                  stroke={colors[0]}
                  strokeWidth="2"
                />
              </g>
            )}
          </g>
        ))}
        {selected && (
          <line
            x1={x(active!)}
            x2={x(active!)}
            y1={top}
            y2={top + plotHeight}
            stroke={colors[0]}
            strokeDasharray="2 4"
            opacity=".45"
            pointerEvents="none"
          />
        )}
      </svg>
      <div className="bo-chart-readout" aria-live="polite">
        {selected ? (
          <>
            <strong>{selected.date}</strong>
            <span>GMV {money(selected.gmv, currency)}</span>
            <span>支付订单 {count(selected.orders)}</span>
          </>
        ) : (
          <span>指向或用键盘选中数据点查看详情 · 缺失日期留空，不补零</span>
        )}
      </div>
    </div>
  );
}

function MixCard({
  title,
  subtitle,
  rows,
  currency,
  onInfo,
}: {
  title: string;
  subtitle: string;
  rows: Mix[];
  currency: string;
  onInfo: () => void;
}) {
  const total = rows.reduce((sum, row) => sum + Number(row.amount), 0);
  const circumference = 2 * Math.PI * 39;
  let offset = 0;
  return (
    <section className="bo-card bo-mix-card">
      <div className="bo-section-title">
        <div>
          <h2>{title}</h2>
          <p>{subtitle}</p>
        </div>
        <button onClick={onInfo} aria-label={`查看${title}口径`}>
          <CircleHelp size={15} />
        </button>
      </div>
      <div className="bo-mix-content">
        <svg
          viewBox="0 0 108 108"
          role="img"
          aria-label={`${title}：${rows.map((row) => `${row.label} ${percent(row.share)}`).join("，")}`}
        >
          <circle
            cx="54"
            cy="54"
            r="39"
            fill="none"
            stroke="var(--bo-line)"
            strokeWidth="13"
          />
          {rows.map((row, i) => {
            const share = Number(row.share || 0);
            const start = offset;
            offset += share;
            return (
              <circle
                key={row.key}
                cx="54"
                cy="54"
                r="39"
                fill="none"
                stroke={colors[i % colors.length]}
                strokeWidth="13"
                strokeDasharray={`${share * circumference} ${circumference}`}
                strokeDashoffset={-start * circumference}
                transform="rotate(-90 54 54)"
              />
            );
          })}
          <text x="54" y="52" textAnchor="middle" className="bo-donut-value">
            {total > 0 ? "100%" : "—"}
          </text>
          <text x="54" y="69" textAnchor="middle" className="bo-donut-caption">
            {total > 0 ? "成交构成" : "暂无成交"}
          </text>
        </svg>
        <div className="bo-mix-legend">
          {rows.map((row, i) => (
            <div key={row.key}>
              <span>
                <i style={{ background: colors[i % colors.length] }} />
                {row.label}
              </span>
              <strong>{money(row.amount, currency)}</strong>
              <small>{percent(row.share)}</small>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export default function BusinessOverview({
  generation,
}: {
  generation: number;
}) {
  const [mode, setMode] = useState<Overview["data_mode"]>("demo");
  const [shop, setShop] = useState("all");
  const [currency, setCurrency] = useState("USD");
  const [period, setPeriod] = useState("7");
  const [draftStart, setDraftStart] = useState("");
  const [draftEnd, setDraftEnd] = useState("");
  const [range, setRange] = useState<{ start: string; end: string } | null>(
    null,
  );
  const [reload, setReload] = useState(0);
  const [screen, setScreen] = useState(false);
  const [definitions, setDefinitions] = useState(false);
  const [rangeError, setRangeError] = useState("");
  const [result, setResult] = useState<{
    query: string;
    data: Overview | null;
    error: string;
  } | null>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const modalRef = useRef<HTMLDivElement>(null);
  const returnFocus = useRef<HTMLElement | null>(null);
  const query = new URLSearchParams({
    data_mode: mode,
    shop,
    currency,
    ...(period === "custom" && range
      ? { start_date: range.start, end_date: range.end }
      : { days: period === "custom" ? "7" : period }),
  }).toString();
  const data = result?.query === query ? result.data : null;
  const error = result?.query === query ? result.error : "";
  useEffect(() => {
    let active = true;
    api<Overview>(`/business/overview?${query}`)
      .then((data) => {
        if (active) setResult({ query, data, error: "" });
      })
      .catch((error) => {
        if (active) setResult({ query, data: null, error: error.message });
      });
    return () => {
      active = false;
    };
  }, [query, reload, generation]);
  useEffect(() => {
    if (data && !draftStart) {
      setDraftStart(data.start_date);
      setDraftEnd(data.end_date);
    }
  }, [data, draftStart]);
  useEffect(() => {
    const previous = document.body.style.overflow;
    if (screen || definitions) document.body.style.overflow = "hidden";
    const escape = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setScreen(false);
        setDefinitions(false);
      }
    };
    window.addEventListener("keydown", escape);
    return () => {
      document.body.style.overflow = previous;
      window.removeEventListener("keydown", escape);
    };
  }, [screen, definitions]);
  useEffect(() => {
    if (definitions) {
      returnFocus.current = document.activeElement as HTMLElement;
      closeRef.current?.focus();
    } else {
      returnFocus.current?.focus();
    }
  }, [definitions]);
  function applyRange() {
    if (!draftStart || !draftEnd || draftStart > draftEnd) {
      setRangeError("请选择有效的开始和结束日期。");
      return;
    }
    if (
      (new Date(draftEnd).getTime() - new Date(draftStart).getTime()) /
        86400000 >=
      366
    ) {
      setRangeError("一次最多查看 366 天。");
      return;
    }
    setRangeError("");
    setRange({ start: draftStart, end: draftEnd });
    setPeriod("custom");
  }
  const totals = data?.totals;
  const delta = data?.gmv_change;
  const filterLabel = data
    ? `${data.start_date} — ${data.end_date}`
    : "正在读取…";
  const fmt = (value: string | number | null | undefined, compact = false) =>
    money(value, currency, compact);
  const cards =
    data && totals
      ? [
          {
            title: "总成交 GMV",
            value: fmt(totals.gmv),
            detail: `支付订单 ${count(totals.orders)} · 去重买家 ${count(totals.unique_buyers)}`,
            kind: "gmv",
            badge:
              delta != null ? (
                <span
                  className={
                    Number(delta) >= 0 ? "bo-delta-up" : "bo-delta-down"
                  }
                >
                  {Number(delta) >= 0 ? (
                    <ArrowUpRight size={13} />
                  ) : (
                    <ArrowDownRight size={13} />
                  )}{" "}
                  {percent(delta)} 环比
                </span>
              ) : (
                <span className="bo-neutral">环比 —</span>
              ),
          },
          {
            title: "广告花费",
            value: fmt(totals.ad_spend),
            detail: `广告归因收入 ${fmt(totals.ad_attributed_revenue)}`,
            kind: "roas",
            badge: (
              <span className="bo-neutral">
                ROAS{" "}
                {totals.roas == null
                  ? "—"
                  : `${Number(totals.roas).toFixed(2)}×`}
              </span>
            ),
          },
          {
            title: "经营贡献利润",
            value: fmt(totals.operating_profit),
            detail: `贡献利润率 ${percent(totals.operating_margin)} · 未含固定费用与税费`,
            kind: "profit",
            badge: <span className="bo-neutral">已知可变费用后</span>,
          },
          {
            title: "在售产品 / SKU",
            value: `${count(data.inventory_products)} / ${count(data.inventory_skus)}`,
            detail: `库存偏低 ${count(data.inventory_low)} · 缺货 ${count(data.inventory_out)}`,
            kind: "inventory",
            badge: <span className="bo-neutral">10/31 库存快照</span>,
          },
          {
            title: "点击转化率",
            value: percent(totals.conversion_rate),
            detail: `GPM ${fmt(totals.gpm)} · 商品点击 ${count(totals.clicks)}`,
            kind: "conversion",
            badge: <span className="bo-neutral">次数口径</span>,
          },
          {
            title: `${data.target_month.slice(5)} 月 GMV 目标`,
            value: percent(data.monthly_progress),
            detail: `月累计 ${fmt(data.monthly_gmv)} / 目标 ${fmt(data.monthly_target)}`,
            kind: "target",
            badge: (
              <span className="bo-neutral">
                截至 {shortDate(data.target_as_of)}
              </span>
            ),
          },
        ]
      : [];
  return (
    <div className={`business-overview ${screen ? "bo-screen" : ""}`}>
      <header className="bo-header">
        <div>
          <span className="eyebrow">BUSINESS OVERVIEW</span>
          <h1>{screen ? "经营战情大屏" : "经营总览"}</h1>
          <p>把成交、投入与经营结果，放在同一张视图里。</p>
        </div>
        <div className="bo-actions">
          <button className="secondary" onClick={() => setReload((n) => n + 1)}>
            <RefreshCw size={15} />
            刷新
          </button>
          <button className="secondary" onClick={() => setScreen((s) => !s)}>
            <Expand size={15} />
            {screen ? "返回常规视图" : "战情大屏"}
          </button>
          {data?.has_data ? (
            <a
              className="primary"
              href={`/api/v1/business/overview/export?${query}`}
            >
              <ArrowDownToLine size={15} />
              导出每日数据
            </a>
          ) : (
            <button className="primary" disabled>
              <ArrowDownToLine size={15} />
              导出每日数据
            </button>
          )}
        </div>
      </header>
      <section className="bo-filters" aria-label="经营数据筛选">
        <div className="bo-filter-selects">
          <label>
            <Store size={14} />
            <span className="sr-only">店铺范围</span>
            <select
              aria-label="店铺范围"
              value={shop}
              onChange={(e) => setShop(e.target.value)}
            >
              <option value="all">全部店铺</option>
              {data?.shops.map((s) => (
                <option key={s.key} value={s.key}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span className="sr-only">数据来源</span>
            <select
              aria-label="数据来源"
              value={mode}
              onChange={(e) => {
                setMode(e.target.value as Overview["data_mode"]);
                setShop("all");
              }}
            >
              <option value="demo">合成演示数据</option>
              <option value="imported">文件导入 · 未接入</option>
              <option value="live">平台数据 · 未接入</option>
            </select>
          </label>
          <label>
            <span className="sr-only">统计币种</span>
            <select
              aria-label="统计币种"
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
            >
              {Array.from(new Set([currency, ...(data?.currencies || [])])).map(
                (c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ),
              )}
            </select>
          </label>
        </div>
        <div className="bo-periods" aria-label="统计周期">
          {[
            ["7", "最近可用 7 天"],
            ["14", "14 天"],
            ["30", "30 天"],
          ].map(([key, label]) => (
            <button
              key={key}
              className={period === key ? "active" : ""}
              onClick={() => {
                setPeriod(key);
                setRangeError("");
              }}
            >
              {label}
            </button>
          ))}
          <details className="bo-custom-range">
            <summary className={period === "custom" ? "active" : ""}>
              自定义
            </summary>
            <div>
              <label>
                开始日期
                <input
                  aria-label="开始日期"
                  type="date"
                  value={draftStart}
                  onChange={(e) => setDraftStart(e.target.value)}
                />
              </label>
              <label>
                结束日期
                <input
                  aria-label="结束日期"
                  type="date"
                  value={draftEnd}
                  onChange={(e) => setDraftEnd(e.target.value)}
                />
              </label>
              {rangeError && <p role="alert">{rangeError}</p>}
              <button className="primary" onClick={applyRange}>
                应用日期
              </button>
            </div>
          </details>
        </div>
      </section>
      <div className="bo-scope-line">
        <span>
          <SourceTag mode={mode} />
          {filterLabel}
          <i />
          报表时区：{data?.source_timezone || "America/Los_Angeles"}
        </span>
        <button onClick={() => setDefinitions(true)}>
          <CircleHelp size={14} />
          指标口径与来源
        </button>
      </div>
      {error ? (
        <div className="error-box" role="alert">
          {error}
          <button
            className="text-button"
            onClick={() => setReload((n) => n + 1)}
          >
            重试
          </button>
        </div>
      ) : !data ? (
        <div className="loading">
          <Loader2 className="spin" size={22} />
          正在汇总经营数据…
        </div>
      ) : !data.has_data ? (
        <section className="bo-card bo-empty">
          <BarChart3 size={35} />
          <h2>当前范围暂无经营数据</h2>
          <p>
            {mode === "demo"
              ? `演示资料覆盖 ${data.available_start || "—"} 至 ${data.available_end || "—"}，请调整店铺、日期或币种。`
              : "该来源尚未接入，不会以演示数据替代。"}
          </p>
          <button
            className="secondary"
            onClick={() => {
              setMode("demo");
              setShop("all");
              setCurrency("USD");
              setPeriod("7");
            }}
          >
            查看演示经营总览
          </button>
        </section>
      ) : (
        <>
          <div className="bo-demo-notice">
            <ShieldCheck size={17} />
            <span>
              合成经营资料 · 数据截至 {data.available_end} ·
              未接入真实订单或平台同步
            </span>
            <span className="bo-record-count">
              {count(data.source_counts.paid_orders)} 条支付订单 ·{" "}
              {data.coverage_days}/{data.trend.length} 天完整覆盖
            </span>
          </div>
          <div className="bo-kpis">
            {cards.map((card, index) => (
              <article
                key={card.kind}
                className={`bo-card bo-kpi bo-kpi-${index}`}
              >
                <div className="bo-kpi-heading">
                  <span>{card.title}</span>
                  <button
                    onClick={() => setDefinitions(true)}
                    aria-label={`查看${card.title}定义`}
                    title={data.definitions[card.kind]}
                  >
                    <Info size={13} />
                  </button>
                </div>
                <div className="bo-kpi-main">
                  <strong>{card.value}</strong>
                  {card.badge}
                </div>
                {card.kind === "target" && (
                  <div className="bo-progress">
                    <i
                      style={{
                        width: `${Math.min(100, Math.max(0, Number(data.monthly_progress || 0) * 100))}%`,
                      }}
                    />
                  </div>
                )}
                <p>{card.detail}</p>
              </article>
            ))}
          </div>
          <div className="bo-main-grid">
            <section className="bo-card bo-trend-card">
              <div className="bo-section-title">
                <div>
                  <h2>成交与订单趋势</h2>
                  <p>
                    {data.start_date} — {data.end_date} · 各用独立坐标轴
                  </p>
                </div>
                <span className="bo-chip">{currency} / 每日</span>
              </div>
              <TrendChart rows={data.trend} currency={currency} />
              <details className="bo-daily-table">
                <summary>查看每日数据与费用</summary>
                <div className="bo-table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>日期</th>
                        <th>GMV</th>
                        <th>支付订单</th>
                        <th>广告花费</th>
                        <th>经营贡献利润</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.trend.map((r) => (
                        <tr key={r.date}>
                          <td>
                            {r.date}
                            {!r.observed && " · 无记录"}
                          </td>
                          <td>{fmt(r.gmv)}</td>
                          <td>{count(r.orders)}</td>
                          <td>{fmt(r.ad_spend)}</td>
                          <td>{fmt(r.operating_profit)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            </section>
            <section className="bo-card bo-shops">
              <div className="bo-section-title">
                <div>
                  <h2>店铺表现</h2>
                  <p>同期间、同币种对比 · 点击店铺切换范围</p>
                </div>
                <Store size={17} />
              </div>
              <div className="bo-shop-list">
                {data.shop_results.map((s, i) => (
                  <button
                    key={s.key}
                    className={shop === s.key ? "selected" : ""}
                    onClick={() => setShop(s.key)}
                  >
                    <div>
                      <span>
                        <b>{String(i + 1).padStart(2, "0")}</b>
                        {s.name}
                        {shop === s.key && <Check size={13} />}
                      </span>
                      <strong>{fmt(s.gmv)}</strong>
                    </div>
                    <div className="bo-shop-bar">
                      <i
                        style={{
                          width: `${Number(data.shop_results[0]?.gmv) > 0 ? Math.max(0, (Number(s.gmv) / Number(data.shop_results[0].gmv)) * 100) : 0}%`,
                          background: colors[i % colors.length],
                        }}
                      />
                    </div>
                    <small>
                      支付订单 {count(s.orders)} · 贡献利润{" "}
                      {fmt(s.operating_profit)}
                    </small>
                  </button>
                ))}
              </div>
              <div className="bo-shop-totals">
                <span>
                  客单价<strong>{fmt(data.totals.average_order_value)}</strong>
                </span>
                <span>
                  每单件数
                  <strong>
                    {data.totals.units_per_order == null
                      ? "—"
                      : Number(data.totals.units_per_order).toFixed(2)}
                  </strong>
                </span>
              </div>
              <button
                className="bo-all-shops"
                disabled={shop === "all"}
                onClick={() => setShop("all")}
              >
                查看全部店铺
                <ChevronRight size={14} />
              </button>
            </section>
          </div>
          <div className="bo-two-cols">
            <MixCard
              title="内容载体构成"
              subtitle="短视频 / 直播 / 商品卡，按订单互斥归因"
              rows={data.content_mix}
              currency={currency}
              onInfo={() => setDefinitions(true)}
            />
            <MixCard
              title="流量与合作来源"
              subtitle="自然流量 / 付费广告 / 达人联盟，独立归因"
              rows={data.traffic_mix}
              currency={currency}
              onInfo={() => setDefinitions(true)}
            />
          </div>
          <div className="bo-two-cols">
            <section className="bo-card">
              <div className="bo-section-title">
                <div>
                  <h2>利润拆解</h2>
                  <p>实际合成费用逐项相减 · {currency}</p>
                </div>
                <button
                  onClick={() => setDefinitions(true)}
                  aria-label="查看利润计算口径"
                >
                  <CircleHelp size={15} />
                </button>
              </div>
              <div className="bo-cost-list">
                {[
                  ["成交 GMV", data.totals.gmv],
                  ["退款", data.totals.refunds],
                  ["货品成本", data.totals.cogs],
                  ["履约费用", data.totals.fulfillment],
                  ["平台费用", data.totals.platform_fees],
                  ["达人佣金", data.totals.affiliate_commission],
                  ["广告花费", data.totals.ad_spend],
                ].map(([label, value], i) => (
                  <div key={label}>
                    <span>{label}</span>
                    <div>
                      <i
                        style={{
                          width: `${data.totals.gmv && Number(data.totals.gmv) > 0 ? Math.min(100, (Number(value || 0) / Number(data.totals.gmv)) * 100) : 0}%`,
                          background: i === 0 ? colors[2] : "#d8c3ce",
                        }}
                      />
                    </div>
                    <strong>
                      {value == null
                        ? "缺失"
                        : `${i > 0 ? "− " : ""}${fmt(value)}`}
                    </strong>
                  </div>
                ))}
                <footer>
                  <span>
                    经营贡献利润 <small>未含固定费用与税费</small>
                  </span>
                  <strong>{fmt(data.totals.operating_profit)}</strong>
                </footer>
              </div>
            </section>
            <section className="bo-card">
              <div className="bo-section-title">
                <div>
                  <h2>流量到成交</h2>
                  <p>次数口径，不等同于用户级转化漏斗</p>
                </div>
                <button
                  onClick={() => setDefinitions(true)}
                  aria-label="查看流量口径"
                >
                  <CircleHelp size={15} />
                </button>
              </div>
              <div className="bo-funnel">
                {[
                  ["商品曝光", data.totals.impressions],
                  ["商品点击", data.totals.clicks],
                  ["加购次数", data.totals.add_to_cart],
                  ["支付订单", data.totals.orders],
                ].map(([label, value], i) => (
                  <div key={String(label)}>
                    <span className="bo-funnel-number">0{i + 1}</span>
                    <div>
                      <span>{label}</span>
                      <div>
                        <i
                          style={{
                            width: `${data.totals.impressions ? Math.min(100, (Number(value || 0) / data.totals.impressions) * 100) : 0}%`,
                            background: colors[i],
                          }}
                        />
                      </div>
                    </div>
                    <strong>{count(value as number | null)}</strong>
                  </div>
                ))}
              </div>
              <p className="bo-footnote">
                曝光至点击：
                {percent(
                  data.totals.impressions && data.totals.clicks != null
                    ? String(data.totals.clicks / data.totals.impressions)
                    : null,
                )}{" "}
                · 点击至支付订单：{percent(data.totals.conversion_rate)}
              </p>
            </section>
          </div>
          <div className="bo-main-grid bo-bottom-grid">
            <section className="bo-card bo-orders">
              <div className="bo-section-title">
                <div>
                  <h2>近期演示订单</h2>
                  <p>仅显示所选范围内的已支付记录 · 非实时播报</p>
                </div>
                <ClipboardList size={17} />
              </div>
              <div className="bo-table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>订单 / 店铺</th>
                      <th>产品与来源</th>
                      <th>支付金额</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.recent_orders.map((order) => (
                      <tr key={order.order_number}>
                        <td>
                          <strong>{order.order_number}</strong>
                          <small>
                            {order.shop_name} ·{" "}
                            {new Intl.DateTimeFormat("zh-CN", {
                              timeZone: data.source_timezone,
                              month: "2-digit",
                              day: "2-digit",
                              hour: "2-digit",
                              minute: "2-digit",
                            }).format(new Date(order.ordered_at))}
                          </small>
                        </td>
                        <td>
                          <strong>{order.product_name}</strong>
                          <small>
                            {order.content_type} · {order.traffic_source}
                          </small>
                        </td>
                        <td>{fmt(order.amount)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
            <section className="bo-card bo-notices">
              <div className="bo-section-title">
                <div>
                  <h2>经营提示</h2>
                  <p>确定性规则检查，不冒充 AI 诊断</p>
                </div>
                <ShieldCheck size={17} />
              </div>
              {data.notices.map((notice, i) => (
                <div
                  key={notice.title}
                  className={notice.level === "warning" ? "warning" : ""}
                >
                  <span>0{i + 1}</span>
                  <div>
                    <strong>{notice.title}</strong>
                    <p>{notice.detail}</p>
                  </div>
                </div>
              ))}
              <Link to="/workbench/ads">
                进入广告工作台
                <ChevronRight size={14} />
              </Link>
            </section>
          </div>
          <div className="bo-provenance">
            <span>
              <ShieldCheck size={13} />
              来源：本地合成经营资料 v1 · {data.source_counts.shop_days}{" "}
              条店铺日记录
            </span>
            <span>
              本次计算：
              {new Intl.DateTimeFormat("zh-CN", {
                timeZone: "Asia/Shanghai",
                hour: "2-digit",
                minute: "2-digit",
                second: "2-digit",
              }).format(new Date(data.generated_at))}
              （北京时间）
            </span>
          </div>
        </>
      )}
      {definitions && (
        <div
          className="bo-modal-backdrop"
          onClick={(e) => {
            if (e.target === e.currentTarget) setDefinitions(false);
          }}
        >
          <div
            ref={modalRef}
            role="dialog"
            aria-modal="true"
            aria-labelledby="bo-def-title"
            className="bo-definition-dialog"
            onKeyDown={(e) => {
              if (e.key === "Tab") {
                e.preventDefault();
                closeRef.current?.focus();
              }
            }}
          >
            <header>
              <div>
                <span className="eyebrow">MEASUREMENT NOTES</span>
                <h2 id="bo-def-title">指标口径与数据来源</h2>
              </div>
              <button
                ref={closeRef}
                onClick={() => setDefinitions(false)}
                aria-label="关闭指标口径"
              >
                <X size={19} />
              </button>
            </header>
            <p>
              当前页面用合成数据验证模块，不代表企业真实经营、平台授权或财务结算结果。
            </p>
            <dl>
              {Object.entries(data?.definitions || {}).map(([key, value]) => (
                <div key={key}>
                  <dt>
                    {{
                      gmv: "成交金额",
                      profit: "利润核算",
                      roas: "广告归因",
                      conversion: "流量转化",
                      buyers: "去重买家",
                      attribution: "独立归因",
                      comparison: "环比",
                      target: "月度目标",
                      inventory: "库存快照",
                      source: "来源",
                    }[key] || key}
                  </dt>
                  <dd>{value}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>
      )}
    </div>
  );
}
