import { describe, expect, it } from 'vitest';
import { age, trackerState, zoneState } from './presentation';
import type { Position, Status } from './types';
describe('honest tracker state', () => {
  const status = { last_seen: 1000, config: { version: 1, tracking_mode: 'saver' }, reported_config_version: 1 } as Status;
  it('does not mark a battery-saving tracker overdue at the old seven-minute threshold', () => {
    expect(trackerState(status, true, 1900)).toContain('Connected');
    expect(trackerState(status, true, 2100)).toContain('overdue');
    expect(trackerState(status, false, 1900)).toContain('Portal connection');
  });
  it('does not guess the cadence of pending settings', () => {
    expect(trackerState({ ...status, config: { ...status.config, tracking_mode: 'everyday' }, reported_config_version: 0 }, true, 1900)).toContain('Connected');
  });
  it('labels stale and uncertain zone positions honestly', () => {
    const p = { lat: 0, lon: 0, accuracy_m: 10 } as Position;
    const fence = { lat: 0, lon: 0, radius_m: 200 };
    expect(zoneState(p, fence)).toBe('Inside · last location');
    expect(zoneState({ ...p, lon: 1 }, fence)).toBe('Outside · last location');
    expect(zoneState({ ...p, accuracy_m: 500 }, fence)).toContain('uncertain');
    expect(zoneState(null, fence)).toBe('Waiting for location');
    expect(age(100, 172900)).toBe('2d ago');
  });
});
