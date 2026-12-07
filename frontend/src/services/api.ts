import type { Report } from "../types/report";
import type { EndReason, Profile, SessionStatus } from "../types/session";

export class ApiError extends Error {
  constructor(public code: string, message: string) {
    super(message);
  }
}

async function request<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`/api/v1${path}`, body === undefined ? undefined : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    throw new ApiError(data?.error?.code ?? "request_failed", data?.error?.message ?? "The server could not be reached.");
  }
  return data as T;
}

export const api = {
  profiles: () => request<Profile[]>("/profiles"),
  createSession: (profileId: string, candidateRef: string) =>
    request<{ id: string }>("/sessions", { profile_id: profileId, candidate_ref: candidateRef }),
  join: (id: string) =>
    request<{ livekit_url: string; token: string }>(`/sessions/${id}/join`, { consent_ai_processing: true }),
  getSession: (id: string) => request<{ status: SessionStatus; end_reason: string | null }>(`/sessions/${id}`),
  report: (id: string) => request<Report>(`/sessions/${encodeURIComponent(id)}/report`),
  end: async (id: string, reason: EndReason) => {
    await request(`/sessions/${id}/end`, { reason });
  },
};
