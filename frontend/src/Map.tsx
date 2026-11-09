import { lazy, Suspense } from 'react';
import type { Fence, Position } from './types';
const MapCanvas = lazy(() => import('./MapCanvas'));
export default function TrackerMap(props: { position: Position | null; route: Position[]; fence: Fence | null; focus: number; onPick?: (lat: number, lon: number) => void }) {
  return <Suspense fallback={<div className="empty-state" role="status">Loading map…</div>}><MapCanvas {...props}/></Suspense>;
}
