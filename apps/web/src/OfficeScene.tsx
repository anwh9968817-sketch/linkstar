import type { Agent, Snapshot } from "./lib/api";
import { departmentColor, statusLabel } from "./lib/api";

const project = (u: number, v: number) => [
  550 + (u - v) * 0.7,
  40 + (u + v) * 0.38,
];
const points = (u: number, v: number, w: number, h: number) =>
  [
    [u, v],
    [u + w, v],
    [u + w, v + h],
    [u, v + h],
  ]
    .map((p) => project(p[0], p[1]).join(","))
    .join(" ");
const stateColor = (state: string) =>
  ["working", "idle"].includes(state)
    ? "#64a88d"
    : ["needs_attention", "offline"].includes(state)
      ? "#b9817b"
      : "#d0a05d";

function Desk({
  agent,
  u,
  v,
  selected,
  onSelect,
}: {
  agent: Agent;
  u: number;
  v: number;
  selected: boolean;
  onSelect: (agent: Agent) => void;
}) {
  const [x, y] = project(u, v);
  const color = departmentColor[agent.department_key];
  return (
    <g
      transform={`translate(${x},${y})`}
      role="button"
      tabIndex={0}
      aria-label={`${agent.name}，${statusLabel[agent.status]}`}
      aria-pressed={selected}
      className={`scene-agent ${agent.status === "working" ? "is-working" : ""}`}
      onClick={(e) => {
        e.stopPropagation();
        onSelect(agent);
      }}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onSelect(agent);
        }
      }}
    >
      <ellipse
        cx="0"
        cy="31"
        rx="72"
        ry="26"
        fill={selected ? color : "#aaa196"}
        opacity={selected ? ".2" : ".08"}
      />
      <path
        d="M-58 -8L-58 23M57 -8L57 23M0 14L0 44"
        stroke="#c3b8ac"
        strokeWidth="5"
        strokeLinecap="round"
      />
      <path
        d="M-65 -18L-3 -49L65 -15L0 18Z"
        fill={selected ? "#f2eaff" : "#fffdf8"}
        stroke={selected ? color : "#d8d2c8"}
        strokeWidth={selected ? 2.5 : 1.5}
      />
      <path d="M-65 -18V-12L0 24L65 -9V-15L0 18Z" fill="#e3d7c8" />
      <path
        d="M-13 -42L20 -26L20 -4L-13 -20Z"
        fill="#636970"
        stroke="#535b63"
        strokeWidth="2"
      />
      <path d="M-9 -36L16 -24V-10L-9 -22Z" fill={color} opacity=".7" />
      <path d="M2 -10V-2L-7 3L5 8L17 2L9 -3V-7" fill="#74777a" />
      <path d="M-32 -16L-12 -6L0 -12L-21 -22Z" fill="#e0dfdf" />
      <path d="M37 -16L46 -12V-21L37 -25Z" fill={color} opacity=".55" />
      <g transform="translate(-25,4)">
        <ellipse cy="25" rx="22" ry="10" fill="#dcd5cf" />
        <path d="M-17 20Q-22 0 0 -2Q23 0 18 20Z" fill={color} />
        <rect
          x="-18"
          y="-29"
          width="36"
          height="34"
          rx="14"
          fill="#f7e9db"
          stroke="#d0b9a4"
          strokeWidth="1"
        />
        <path
          d="M-17 -16Q-20 -36 0 -34Q20 -36 18 -16Q6 -24 -6 -20Z"
          fill={agent.role_key.includes("supervisor") ? "#5d5654" : "#776b67"}
        />
        <circle cx="-6" cy="-12" r="1.8" fill="#544b49" />
        <circle cx="7" cy="-12" r="1.8" fill="#544b49" />
        <path
          d="M-3 -5Q1 -2 5 -5"
          fill="none"
          stroke="#b4887e"
          strokeLinecap="round"
        />
        {agent.role_key.includes("supervisor") && (
          <path
            d="M-10 -13H-2V-7H-10ZM4 -13H12V-7H4ZM-2 -11H4"
            fill="none"
            stroke="#79676d"
            strokeWidth="1.4"
          />
        )}
      </g>
    </g>
  );
}

export default function OfficeScene({
  snapshot,
  selected,
  onSelect,
  filter,
  zoom,
  onDepartment,
}: {
  snapshot: Snapshot;
  selected: Agent | null;
  onSelect: (agent: Agent | null) => void;
  filter: string;
  zoom: number;
  onDepartment: (key: string) => void;
}) {
  const origins = [
    [30, 30],
    [390, 30],
    [30, 390],
    [390, 390],
  ];
  return (
    <div className="scene-scroll">
      <svg
        viewBox="0 0 1100 690"
        className="office-scene"
        style={{ width: `${zoom}%`, minWidth: (760 * zoom) / 100 }}
        aria-label="四部门十二岗位虚拟办公室。也可切换列表视图操作。"
        onClick={() => onSelect(null)}
      >
        <defs>
          <pattern
            id="floor-grid"
            width="36"
            height="22"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M0 11L18 0L36 11L18 22Z"
              fill="none"
              stroke="#e6e1da"
              strokeWidth=".5"
            />
          </pattern>
          <filter id="floor-shadow">
            <feDropShadow
              dx="0"
              dy="16"
              stdDeviation="14"
              floodColor="#5c4e44"
              floodOpacity=".09"
            />
          </filter>
        </defs>
        <ellipse
          cx="550"
          cy="382"
          rx="500"
          ry="235"
          fill="#e4ded6"
          opacity=".22"
        />
        <polygon
          points={points(0, 0, 760, 760)}
          fill="#eee8df"
          transform="translate(0,9)"
        />
        <polygon
          points={points(0, 0, 760, 760)}
          fill="#f9f5ee"
          stroke="#e2dbd1"
          filter="url(#floor-shadow)"
        />
        <polygon points={points(0, 0, 760, 760)} fill="url(#floor-grid)" />
        {snapshot.departments.map((department, index) => {
          const [u, v] = origins[index];
          const active =
            filter === "all" || filter === department.department_key;
          const roomAgents = snapshot.agents.filter(
            (a) => a.department_key === department.department_key,
          );
          const label = project(u + 150, v + 15);
          return (
            <g key={department.id} opacity={active ? 1 : 0.22}>
              <polygon
                points={points(u, v, 320, 320)}
                fill={department.color}
                opacity=".08"
                stroke={department.color}
                strokeWidth="1.5"
              />
              <path
                d={`M${project(u, v + 320).join(",")}L${project(u, v).join(",")}L${project(u + 320, v).join(",")}`}
                stroke="#e2dbd1"
                strokeWidth="6"
                fill="none"
                transform="translate(0,-17)"
              />
              <g
                transform={`translate(${label[0]},${label[1] - 25})`}
                role="button"
                tabIndex={0}
                aria-label={`筛选${department.name}`}
                onClick={(e) => {
                  e.stopPropagation();
                  onDepartment(department.department_key);
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter")
                    onDepartment(department.department_key);
                }}
                className="room-label"
              >
                <rect
                  x="-66"
                  y="-17"
                  width="132"
                  height="30"
                  rx="8"
                  fill="white"
                  stroke="#ebe5dd"
                />
                <circle cx="-47" cy="-2" r="4" fill={department.color} />
                <text
                  x="8"
                  y="2"
                  textAnchor="middle"
                  fontSize="12"
                  fill="#685d63"
                >
                  {department.name}
                </text>
              </g>
              {roomAgents.map((agent, i) => (
                <Desk
                  key={agent.id}
                  agent={agent}
                  u={u + [90, 240, 160][i]}
                  v={v + [95, 100, 245][i]}
                  selected={selected?.id === agent.id}
                  onSelect={onSelect}
                />
              ))}
            </g>
          );
        })}
        {snapshot.departments.flatMap((department, index) => {
          const [u, v] = origins[index];
          return snapshot.agents
            .filter((a) => a.department_key === department.department_key)
            .map((agent, i) => {
              const [x, y] = project(
                u + [90, 240, 160][i],
                v + [95, 100, 245][i],
              );
              return (
                <g
                  key={`label-${agent.id}`}
                  transform={`translate(${x},${y + 59})`}
                  aria-hidden="true"
                  opacity={
                    filter === "all" || filter === department.department_key
                      ? 1
                      : 0.22
                  }
                  onClick={(e) => {
                    e.stopPropagation();
                    onSelect(agent);
                  }}
                  style={{ cursor: "pointer" }}
                >
                  <rect
                    x="-65"
                    y="-10"
                    width="130"
                    height="24"
                    rx="12"
                    fill="white"
                    stroke={
                      selected?.id === agent.id ? department.color : "#e7e1d9"
                    }
                  />
                  <circle
                    cx="-49"
                    cy="2"
                    r="3.5"
                    fill={stateColor(agent.status)}
                  />
                  <text
                    x="5"
                    y="6"
                    textAnchor="middle"
                    fontSize="11"
                    fill="#655d62"
                  >
                    {agent.name}
                  </text>
                </g>
              );
            });
        })}
        <g transform="translate(550,329)">
          <ellipse rx="58" ry="25" fill="#d2c2ac" opacity=".3" />
          <path d="M-50 -8L0 -33L50 -8L0 18Z" fill="#d9c9b5" stroke="#c4b49f" />
          <path d="M-50 -8V2L0 28L50 2V-8L0 18Z" fill="#cbbbA5" />
          <path d="M-12 -29L8 -39L28 -29L8 -19Z" fill="#fff9ef" />
          <text
            y="53"
            textAnchor="middle"
            fill="#a89a8c"
            fontSize="10"
            letterSpacing="4"
          >
            LINKSTAR OFFICE
          </text>
        </g>
        {[project(10, 370), project(740, 370), project(370, 730)].map(
          ([x, y], i) => (
            <g key={i} transform={`translate(${x},${y})`}>
              <path d="M-11 0L-7 24H8L12 0Z" fill="#d8c9b6" />
              <ellipse cy="0" rx="12" ry="5" fill="#cbbca9" />
              <path
                d="M0 2Q-29 -19 -14 -32Q0 -26 0 2M0 0Q-7 -44 8 -41Q24 -22 0 0M0 0Q30 -32 31 -15Q29 0 0 0"
                fill="#8daa85"
              />
              <path d="M0 3V-27" stroke="#648164" strokeWidth="1.5" />
            </g>
          ),
        )}
      </svg>
    </div>
  );
}
