export type Position = { id: string; timestamp: number; lat: number; lon: number; speed_kph: number; battery_pct: number; accuracy_m: number };
export type Device = { device_id: string; name: string | null; battery_pct?: number | null; last_seen?: number | null };
export type Fence = { name?: string; lat: number; lon: number; radius_m: number };
export type Config = { tracking_mode: 'everyday' | 'saver'; live_until: number; live_minutes?: number; armed: boolean; version: number; geofence: Fence | null; armed_since: number };
export type Status = { tracking_policy_version: number; device_id: string; name: string; latest_position: Position | null; last_seen: number | null; battery_pct: number | null; gps_status: string; online: boolean; server_time: number; config: Config; reported_config_version: number };
export type Alert = { id: string; timestamp: number; types: string[]; position: Position; received_at: number };
export type Page<T> = { items: T[]; cursor: string | null; start: number; end: number };
