import type { Point, Profile, QualityReport, Report, Task, TaskId } from "./types";

export class ApiError extends Error {}

// Session tokens (JWT from POST /v1/sessions). Kept in memory only, like the session itself: a token opens
// just its own session and expires after 24 h.
const tokens = new Map<string, string>();
const auth = (sessionId: string) => ({ Authorization: `Bearer ${tokens.get(sessionId) ?? ""}` });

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
  createSession: async (base: string, profile: Profile) => {
    const res = await request<{ session_id: string; token: string }>(base, "/v1/sessions", {
      method: "POST",
      body: JSON.stringify({ consent: true, age_band: profile.age_band, sex: profile.sex, dominant_hand: profile.dominant_hand }),
    });
    tokens.set(res.session_id, res.token);
    return res;
  },
  uploadTask: (base: string, sessionId: string, taskId: TaskId,
    body: { points: Point[]; device: object; t_task_start_ms: number; events: { type: string; value: unknown }[] }) =>
    request<QualityReport>(base, `/v1/sessions/${sessionId}/tasks/${taskId}`, { method: "POST", body: JSON.stringify(body), headers: auth(sessionId) }, 30000),
  analyze: (base: string, sessionId: string) =>
    request<Report>(base, `/v1/sessions/${sessionId}/analyze`, { method: "POST", headers: auth(sessionId) }, 60000),
};
