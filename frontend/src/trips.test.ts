import { expect, it } from 'vitest';
import { distance, trips } from './trips';
import type { Position } from './types';
const p = (timestamp: number, speed_kph = 10): Position => ({ id: String(timestamp), timestamp, speed_kph, lat: 0, lon: 0, battery_pct: 50, accuracy_m: 5 });
it('splits gaps and excludes stationary fixes without mutating input', () => {
  const input = [p(1000), p(1), p(11), p(30, 0)];
  expect(trips(input).map(t => t.length)).toEqual([1, 2]);
  expect(input[0].timestamp).toBe(1000);
});
it('computes great circle distance', () => {
  expect(distance(p(1), { ...p(2), lon: 1 })).toBeCloseTo(111.195, 2);
});
