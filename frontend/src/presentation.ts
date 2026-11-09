import type { Fence, Position, Status } from './types';
export function age(timestamp: number, now: number): string {
  const elapsed = Math.max(0, now - timestamp);
  return elapsed < 60 ? `${elapsed}s ago` : elapsed < 3600 ? `${Math.floor(elapsed / 60)}m ago` : elapsed < 86400 ? `${Math.floor(elapsed / 3600)}h ago` : `${Math.floor(elapsed / 86400)}d ago`;
}
export function trackerState(status: Status | null, connected: boolean, now: number): string {
  if (!status) return 'Connecting to portal…';
  if (!connected) return 'Portal connection interrupted';
  if (!status.last_seen) return 'Waiting for first connection';
  const pending = status.reported_config_version < status.config.version;
  const threshold = pending || status.config.tracking_mode === 'saver' ? 1020 : 420;
  return now - status.last_seen > threshold ? `Update overdue · last contact ${age(status.last_seen, now)}` : `Connected · last contact ${age(status.last_seen, now)}`;
}
export function zoneState(p: Position | null, f: Fence | null): string {
  if (!f) return 'Not set up';
  if (!p) return 'Waiting for location';
  const r = Math.PI / 180, a = Math.sin((p.lat - f.lat) * r / 2) ** 2 + Math.cos(p.lat * r) * Math.cos(f.lat * r) * Math.sin((p.lon - f.lon) * r / 2) ** 2;
  const distance = 12742000 * Math.asin(Math.sqrt(Math.min(1, a)));
  if (p.accuracy_m > 100 || Math.abs(distance - f.radius_m) <= p.accuracy_m) return 'Boundary uncertain · last location';
  return distance < f.radius_m ? 'Inside · last location' : 'Outside · last location';
}
