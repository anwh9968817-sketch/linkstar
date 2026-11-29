import type { components } from "./schema";

export type Auth = components["schemas"]["AuthView"];
export type Snapshot = components["schemas"]["OfficeSnapshot"];
export type Agent = components["schemas"]["AgentView"];
export type Task = components["schemas"]["TaskView"];
export type TaskPage = components["schemas"]["TaskPage"];
export type TaskDetail = components["schemas"]["TaskDetail"];
export type Approval = components["schemas"]["ApprovalView"];
export type ApprovalPage = components["schemas"]["ApprovalPage"];
export type Artifact = components["schemas"]["ArtifactView"];
export type TaskCreate = components["schemas"]["TaskCreate"];

let csrf = "";
export const setCsrf = (token: string) => {
  csrf = token;
};
export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData))
    headers.set("Content-Type", "application/json");
  if (options.method && options.method !== "GET")
    headers.set("X-CSRF-Token", csrf);
  const response = await fetch(`/api/v1${path}`, {
    ...options,
    headers,
    credentials: "same-origin",
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    if (response.status === 401 && path !== "/auth/login")
      window.dispatchEvent(new Event("session-expired"));
    throw new ApiError(
      response.status,
      body?.error?.message || `请求失败 (${response.status})`,
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

export const statusLabel: Record<string, string> = {
  queued: "排队中",
  running: "工作中",
  waiting_input: "待补充资料",
  waiting_dependencies: "等待前置任务",
  waiting_approval: "等待审批",
  in_review: "等待验收",
  succeeded: "已完成",
  failed: "需处理",
  cancelling: "正在取消",
  cancelled: "已取消",
  needs_reconciliation: "待核对",
  idle: "待命",
  working: "工作中",
  waiting: "等待中",
  offline: "离线",
  needs_attention: "需处理",
  needs_approval: "待审批",
  review: "待验收",
};
export const departmentLabel: Record<string, string> = {
  content: "短视频内容",
  bd: "达人 BD",
  selection: "选品研究",
  ads: "广告增长",
};
export const departmentColor: Record<string, string> = {
  content: "#9476d2",
  bd: "#638fc8",
  selection: "#5a9e85",
  ads: "#cf985c",
};
export const templateLabel: Record<TaskCreate["template_key"], string> = {
  content_package: "准备西语脚本包",
  bd_shortlist: "筛选适配达人",
  selection_analysis: "测算产品利润",
  ads_analysis: "分析广告报表",
};
export const dateTime = (date: string) =>
  new Intl.DateTimeFormat("zh-CN", {
    timeZone: "Asia/Shanghai",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(date));
