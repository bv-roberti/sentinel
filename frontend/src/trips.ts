import type { Position } from './types';
export function distance(a: Position, b: Position): number {
  const r = Math.PI / 180;
  const h = Math.sin((b.lat - a.lat) * r / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lon - a.lon) * r / 2) ** 2;
  return 6371 * 2 * Math.asin(Math.sqrt(Math.min(1, h)));
}
export function trips(points: Position[]): Position[][] {
  const sorted = [...points].sort((a, b) => a.timestamp - b.timestamp);
  const result: Position[][] = [];
  let current: Position[] = [];
  for (const p of sorted) {
    if (p.speed_kph < 3) continue;
    if (current.length && p.timestamp - current[current.length - 1].timestamp > 300) {
      result.push(current); current = [];
    }
    current.push(p);
  }
  if (current.length) result.push(current);
  return result.reverse();
}
export function tripDistance(points: Position[]): number {
  return points.reduce((sum, p, i) => sum + (i ? distance(points[i - 1], p) : 0), 0);
}
