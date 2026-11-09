import { token } from './auth';
import type { Page } from './types';
const base = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');

export async function request<T>(path: string, options: RequestInit = {}, device?: string): Promise<T> {
  if (!base) throw new Error('Set VITE_API_URL to connect your tracker.');
  const access = await token();
  if (!access) throw new Error('Your session has expired. Sign in again.');
  const response = await fetch(`${base}/v1/devices${device ? `/${encodeURIComponent(device)}` : ''}${path ? `/${path}` : ''}`, {
    ...options, headers: { Authorization: `Bearer ${access}`, 'Content-Type': 'application/json', ...options.headers },
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || `Request failed (${response.status})`);
  return result as T;
}
export async function allPages<T>(path: string, start: number, end: number, signal: AbortSignal, device: string): Promise<T[]> {
  let cursor: string | null = null;
  const items: T[] = [];
  do {
    const query = new URLSearchParams({ start: String(start), end: String(end), limit: '1000' });
    if (cursor) query.set('cursor', cursor);
    const page: Page<T> = await request(`${path}?${query}`, { signal }, device);
    items.push(...page.items);
    cursor = page.cursor;
    // Refuse silently truncated routes if a request would exceed a reasonable browser budget.
    if (items.length > 300000) throw new Error('Too many points. Choose a shorter history window.');
  } while (cursor);
  return items;
}
