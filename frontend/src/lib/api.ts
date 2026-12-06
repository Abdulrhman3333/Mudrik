// 3.4: all backend calls live here. Endpoints: backend/main.py (see docs/INTEGRATION.md).
import type {AppSpec, MessageResult, Session} from './contracts';

const base = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';

export class ApiError extends Error {
  constructor(public status: number, public detail: string) {
    super(`API ${status}: ${detail}`);
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const r = await fetch(base + path, {...options, headers: {'Content-Type': 'application/json', ...options?.headers}});
  if (!r.ok) {
    let detail = r.statusText;
    try {
      const body = await r.json();
      detail = typeof body?.detail === 'string' ? body.detail : JSON.stringify(body?.detail ?? body);
    } catch { /* keep statusText */ }
    throw new ApiError(r.status, detail);
  }
  return r.json() as Promise<T>;
}

/** Session summary from the versioned endpoints; spec is null only before the first prototype. */
export interface SessionView { id: string; state: string; spec: AppSpec | null; version: number | null; mode: 'fixture' | 'live' }
export interface MessageView extends SessionView { reply: string; route: string }
export interface VersionInfo {
  version: number; parent_version: number | null; change_summary: string; change_type: string;
  created_by: string; restored_from: number | null; created_at: string;
}
export interface VersionList { session_id: string; latest: number | null; versions: VersionInfo[] }
export type PatchOp = {op: 'add' | 'replace' | 'remove' | 'test'; path: string; value?: unknown};

const post = (body: unknown): RequestInit => ({method: 'POST', body: JSON.stringify(body)});

export const createSession = () => request<Session>('/sessions', {method: 'POST'});
export const createIntakeSession = () => request<SessionView>('/sessions/intake', {method: 'POST'});
export const getSession = (id: string) => request<SessionView>(`/sessions/${id}`);
export const getSpec = (id: string, version?: number) =>
  request<AppSpec>(`/sessions/${id}/spec${version ? `?version=${version}` : ''}`);
export const sendMessage = (id: string, text: string, selected_component_id?: string | null) =>
  request<MessageResult & MessageView>(`/sessions/${id}/messages`, post({text, selected_component_id: selected_component_id ?? null}));
export const listVersions = (id: string) => request<VersionList>(`/sessions/${id}/versions`);
export const undo = (id: string, expected_version: number) =>
  request<SessionView>(`/sessions/${id}/undo`, post({expected_version}));
export const restoreVersion = (id: string, version: number, expected_version: number) =>
  request<SessionView>(`/sessions/${id}/versions/${version}/restore`, post({expected_version}));
export const applyPatch = (id: string, selected_component_id: string, patch: PatchOp[], expected_version: number, summary?: string) =>
  request<SessionView>(`/sessions/${id}/patch`, post({selected_component_id, patch, expected_version, ...(summary ? {summary} : {})}));
// TODO(6.1+): impact confirm/cancel, reference uploads, submit/withdraw, company review.
