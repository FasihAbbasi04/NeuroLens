import type { Point, Profile, QualityReport, Report, Task, TaskId } from "./types";

export class ApiError extends Error {}

async function request<T>(base: string, path: string, init?: RequestInit, timeoutMs = 20000): Promise<T> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(base.replace(/\/+$/, "") + path, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
      signal: ctrl.signal,
    });
    const body = await res.json().catch(() => ({}));
    if (!res.ok) throw new ApiError((body as { detail?: string }).detail ?? `Server error ${res.status}`);
    return body as T;
  } catch (e) {
    if (e instanceof ApiError) throw e;
    throw new ApiError("Can't reach the NeuroLens server. Check the server address in Settings and that the phone is on the same Wi-Fi.");
  } finally {
    clearTimeout(timer);
  }
}

export const api = {
  health: (base: string) => request<{ status: string }>(base, "/health", undefined, 5000),
  tasks: (base: string) => request<{ tasks: Task[] }>(base, "/v1/tasks", undefined, 5000),
  createSession: (base: string, profile: Profile) =>
    request<{ session_id: string }>(base, "/v1/sessions", {
      method: "POST",
      body: JSON.stringify({ consent: true, age_band: profile.age_band, sex: profile.sex, dominant_hand: profile.dominant_hand }),
    }),
  uploadTask: (base: string, sessionId: string, taskId: TaskId,
    body: { points: Point[]; device: object; t_task_start_ms: number; events: { type: string; value: unknown }[] }) =>
    request<QualityReport>(base, `/v1/sessions/${sessionId}/tasks/${taskId}`, { method: "POST", body: JSON.stringify(body) }, 30000),
  analyze: (base: string, sessionId: string) =>
    request<Report>(base, `/v1/sessions/${sessionId}/analyze`, { method: "POST" }, 60000),
};
