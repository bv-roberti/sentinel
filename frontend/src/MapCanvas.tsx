import { useEffect, useRef, useState } from 'react';
import maplibregl from 'maplibre-gl';
import type { FeatureCollection, Geometry } from 'geojson';
import type { Fence, Position } from './types';
import 'maplibre-gl/dist/maplibre-gl.css';

const empty: FeatureCollection = { type: 'FeatureCollection', features: [] };
export default function MapCanvas({ position, route, fence, focus, onPick }: { position: Position | null; route: Position[]; fence: Fence | null; focus: number; onPick?: (lat: number, lon: number) => void }) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<maplibregl.Map | null>(null);
  const marker = useRef<maplibregl.Marker | null>(null);
  const pick = useRef(onPick); pick.current = onPick;
  const [ready, setReady] = useState(false);
  const [error, setError] = useState('');
  useEffect(() => {
    if (!container.current) return;
    let m: maplibregl.Map;
    try {
      m = new maplibregl.Map({ container: container.current, center: [-122.4862, 37.7694], zoom: 14,
        style: import.meta.env.VITE_MAP_STYLE_URL || { version: 8, sources: { osm: { type: 'raster', tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'], tileSize: 256,
          attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' } },
          layers: [{ id: 'basemap', type: 'raster', source: 'osm', paint: { 'raster-saturation': -0.75, 'raster-opacity': 0.85 } }] },
      });
    } catch { setError('Map unavailable. Your browser may not support WebGL. Coordinates remain available below.'); return; }
    map.current = m;
    m.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'bottom-right');
    m.on('click', e => pick.current?.(e.lngLat.lat, e.lngLat.wrap().lng));
    m.on('error', () => setError('Some map tiles could not load. Check your connection or map provider.'));
    m.on('load', () => {
      m.addSource('fence', { type: 'geojson', data: empty });
      m.addLayer({ id: 'fence-fill', type: 'fill', source: 'fence', paint: { 'fill-color': '#148c77', 'fill-opacity': 0.1 } });
      m.addLayer({ id: 'fence-line', type: 'line', source: 'fence', paint: { 'line-color': '#148c77', 'line-width': 2, 'line-dasharray': [3, 3] } });
      m.addSource('route', { type: 'geojson', data: empty });
      m.addLayer({ id: 'route-shadow', type: 'line', source: 'route', paint: { 'line-color': '#fff', 'line-width': 8 } });
      m.addLayer({ id: 'route-line', type: 'line', source: 'route', paint: { 'line-color': '#147d73', 'line-width': 4 } });
      setReady(true);
    });
    return () => { marker.current?.remove(); marker.current = null; m.remove(); map.current = null; };
  }, []);
  useEffect(() => {
    const m = map.current;
    if (!ready || !m) return;
    if (position) {
      if (!marker.current) {
        const el = document.createElement('div'); el.className = 'bike-marker'; el.textContent = 'Tag';
        marker.current = new maplibregl.Marker({ element: el }).setLngLat([position.lon, position.lat]).addTo(m);
        m.jumpTo({ center: [position.lon, position.lat] });
      } else marker.current.setLngLat([position.lon, position.lat]);
    }
    const segments: number[][][] = [];
    route.forEach((p, i) => {
      if (!i || p.timestamp - route[i - 1].timestamp > 300) segments.push([]);
      segments[segments.length - 1].push([p.lon, p.lat]);
    });
    const data: FeatureCollection<Geometry> = { type: 'FeatureCollection', features: segments.filter(s => s.length > 1).map(s => ({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: s } })) };
    (m.getSource('route') as maplibregl.GeoJSONSource).setData(data);
    const coordinates: number[][] = [];
    if (fence) {
      const lat = fence.lat * Math.PI / 180, lon = fence.lon * Math.PI / 180, radius = fence.radius_m / 6371000;
      for (let i = 0; i <= 64; i++) {
        const bearing = i / 64 * 2 * Math.PI;
        const y = Math.asin(Math.sin(lat) * Math.cos(radius) + Math.cos(lat) * Math.sin(radius) * Math.cos(bearing));
        const x = lon + Math.atan2(Math.sin(bearing) * Math.sin(radius) * Math.cos(lat), Math.cos(radius) - Math.sin(lat) * Math.sin(y));
        coordinates.push([x * 180 / Math.PI, y * 180 / Math.PI]);
      }
    }
    (m.getSource('fence') as maplibregl.GeoJSONSource).setData(fence ? { type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [coordinates] } } : empty);
  }, [ready, position, route, fence]);
  useEffect(() => {
    if (!ready || !map.current) return;
    if (route.length > 1) {
      const bounds = new maplibregl.LngLatBounds(); route.forEach(p => bounds.extend([p.lon, p.lat]));
      map.current.fitBounds(bounds, { padding: 70, maxZoom: 16 });
    } else if (fence && onPick) map.current.flyTo({ center: [fence.lon, fence.lat], zoom: 14 });
    else if (position) map.current.flyTo({ center: [position.lon, position.lat], zoom: 16 });
  // Focus only when explicitly requested, preserving manual map navigation during polling.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [focus, ready]);
  return <><div className="map" ref={container} aria-label="Interactive tracker location and route map" />{error && <div className="map-error" role="status">{error}</div>}</>;
}
