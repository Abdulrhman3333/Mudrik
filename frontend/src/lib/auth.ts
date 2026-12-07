'use client';
// Platform accounts. Clients sign up; studio accounts (admin, reviewer) are made by the Mudrik team.
// The API returns a signed bearer token (7 days); it is kept in this browser's localStorage and sent
// with every API call (lib/api.ts, lib/studio.ts). The API checks every request: this is convenience.
import {useEffect, useState} from 'react';

const base = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';
const KEY = 'mudrik.auth';

export type Role = 'client' | 'reviewer' | 'admin';
export interface User { id: string; email: string; name: string; role: Role; company_id: string | null; studio?: string }
interface Stored { token: string; user: User }

function read(): Stored | null {
  try { return JSON.parse(window.localStorage.getItem(KEY) ?? 'null'); } catch { return null; }
}
export const authToken = (): string | null => read()?.token ?? null;
export const currentUser = (): User | null => read()?.user ?? null;
export const isStudio = (u: User | null | undefined) => !!u && (u.role === 'admin' || u.role === 'reviewer');
export function signOut() {
  window.localStorage.removeItem(KEY);
  window.localStorage.removeItem('mudrik.currentProject');
}
export const loginUrl = (next?: string) => `/login${next ? `?next=${encodeURIComponent(next)}` : ''}`;
export const homeFor = (u: User) => (isStudio(u) ? '/company' : '/projects');

export class AuthFailure extends Error {
  constructor(public status: number, message: string) { super(message); }
}

async function post(path: string, body: unknown): Promise<User> {
  const r = await fetch(base + path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new AuthFailure(r.status, typeof data?.detail === 'string' ? data.detail : r.statusText);
  window.localStorage.setItem(KEY, JSON.stringify({token: data.token, user: data.user}));
  return data.user as User;
}
export const signIn = (email: string, password: string) => post('/auth/login', {email, password});
export const signUp = (email: string, password: string, name: string) => post('/auth/signup', {email, password, name});

/** The signed-in user, read after mount (localStorage is not available during server rendering). */
export function useUser() {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  useEffect(() => { setUser(currentUser()); setReady(true); }, []);
  return {user, ready, setUser};
}

/** Where to send someone back after signing in: only paths inside this site. */
export function safeNext(raw: string | null): string | null {
  return raw && raw.startsWith('/') && !raw.startsWith('//') ? raw : null;
}
