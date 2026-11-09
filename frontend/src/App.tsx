import { useEffect, useMemo, useState } from 'react';
import { Shield, Plus, LogOut, Crosshair, Battery, MapPin } from 'lucide-react';
import { allPages, request } from './api';
import { auth, localAuth, login, logout, token } from './auth';
import type { Alert, Config, Device, Position, Status } from './types';
import TrackerMap from './Map';
import { AddTracker, ModeEditor, Rename, ZoneEditor } from './Editors';
import { tripDistance, trips } from './trips';
import { age, trackerState, zoneState } from './presentation';
const date = (t: number) => new Date(t * 1000).toLocaleString();

export default function App() {
  const [ready, setReady] = useState(false), [signedIn, setSignedIn] = useState(false);
  const [devices, setDevices] = useState<Device[]>([]), [selected, setSelected] = useState('');
  const [loaded, setLoaded] = useState(false), [error, setError] = useState('');
  const [adding, setAdding] = useState(false), [revision, setRevision] = useState(0);
  useEffect(() => {
    let cancelled = false;
    void (async () => {
      try {
        if (new URLSearchParams(location.search).has('code') && auth) {
          await auth.signinRedirectCallback(); history.replaceState({}, '', '/');
        }
        if (!cancelled) setSignedIn(Boolean(await token()));
      } catch (e) { if (!cancelled) setError((e as Error).message); }
      finally { if (!cancelled) setReady(true); }
    })();
    return () => { cancelled = true; };
  }, []);
  useEffect(() => {
    if (!signedIn) return;
    const controller = new AbortController();
    void request<{ items: Device[] }>('', { signal: controller.signal }).then(data => {
      setDevices(data.items); setLoaded(true); setError('');
      setSelected(current => data.items.some(d => d.device_id === current) ? current : data.items[0]?.device_id || '');
    }).catch(e => { if (!controller.signal.aborted) setError(e.message); });
    return () => controller.abort();
  }, [signedIn, revision]);
  if (!ready) return <div className="auth-screen">Opening Sentinel…</div>;
  if (!signedIn) return <div className="auth-screen"><div className="auth-card"><Shield size={40}/><p className="eyebrow">SENTINEL</p><h1>Your things.<br/>Within reach.</h1><p>Add your tracker, find it on the map, and set up a safe zone. One account for all your tags.</p><button className="primary" onClick={() => void login().catch(e => setError(e.message))}>Sign in or create an account</button>{error && <p className="error" role="alert">{error}</p>}<small>Have your tag’s setup code ready.</small></div></div>;
  const current = devices.find(d => d.device_id === selected);
  return <div className="portal">
    <header className="portal-header"><a className="brand" href="/"><Shield/>sentinel.</a><div className="account-actions"><button className="secondary" onClick={() => setAdding(true)}><Plus size={16}/> Add tracker</button><button className="icon-button" aria-label="Sign out" onClick={() => void logout().catch(e => setError(e.message))}><LogOut size={18}/></button></div></header>
    <main className="portal-main">
      {localAuth && <p className="dev-label">LOCAL DEVELOPMENT</p>}
      {error && <div className="banner error" role="alert">{error}<button onClick={() => setRevision(v => v + 1)}>Retry</button></div>}
      {!loaded && !error && <div className="empty-state" role="status">Loading your trackers…</div>}
      {loaded && !devices.length && <section className="welcome"><Shield size={44}/><p className="eyebrow">LET’S GET STARTED</p><h1>A little peace of mind starts here.</h1><p>Add your tag, give it a name, and check its first location. You can add more trackers whenever you need.</p><button className="primary" onClick={() => setAdding(true)}><Plus size={18}/> Add your first tracker</button><ol><li>Enter the setup code</li><li>Name your tracker</li><li>Connect and create a safe zone</li></ol></section>}
      {current && <><div className="tracker-toolbar"><label>Your trackers<select aria-label="Your trackers" value={selected} onChange={e => setSelected(e.target.value)}>{devices.map(d => <option key={d.device_id} value={d.device_id}>{d.name || d.device_id}</option>)}</select></label><span>{devices.length} {devices.length === 1 ? 'tracker' : 'trackers'}</span></div><Tracker key={selected} device={current} renamed={name => setDevices(ds => ds.map(d => d.device_id === selected ? { ...d, name } : d))}/></>}
    </main>
    {adding && <AddTracker close={() => setAdding(false)} added={device => { setDevices(ds => [...ds.filter(d => d.device_id !== device.device_id), device]); setSelected(device.device_id); setLoaded(true); setAdding(false); }}/>}
  </div>;
}

function Tracker({ device, renamed }: { device: Device; renamed: (name: string) => void }) {
  const [status, setStatus] = useState<Status | null>(null);
  const [points, setPoints] = useState<Position[]>([]), [alerts, setAlerts] = useState<Alert[]>([]);
  const [hours, setHours] = useState(24), [selectedTrip, setSelectedTrip] = useState<number | null>(null);
  const [error, setError] = useState(''), [notice, setNotice] = useState('');
  const [connected, setConnected] = useState(false), [busy, setBusy] = useState(false), [saving, setSaving] = useState(false);
  const [revision, setRevision] = useState(0), [focus, setFocus] = useState(0);
  const [now, setNow] = useState(Math.floor(Date.now() / 1000));
  const [dialog, setDialog] = useState<'zone' | 'mode' | 'rename' | null>(null);
  useEffect(() => { const timer = setInterval(() => setNow(Math.floor(Date.now() / 1000)), 1000); return () => clearInterval(timer); }, []);
  useEffect(() => {
    let cancelled = false; let timer: ReturnType<typeof setTimeout>; let count = 0; let controller: AbortController;
    const poll = async () => {
      controller = new AbortController(); const timeout = setTimeout(() => controller.abort(), 25000); setBusy(true);
      try {
        const next = await request<Status>('status', { signal: controller.signal }, device.device_id);
        if (cancelled) return;
        setStatus(next); setConnected(true); setError('');
        if (count % 4 === 0) {
          const [route, events] = await Promise.all([
            allPages<Position>('positions', next.server_time - hours * 3600, next.server_time, controller.signal, device.device_id),
            allPages<Alert>('alerts', next.server_time - 30 * 86400, next.server_time, controller.signal, device.device_id),
          ]);
          if (!cancelled) { setPoints(route); setAlerts(events); }
        }
        count++;
      } catch (e) { if (!cancelled) { setConnected(false); setError(controller.signal.aborted ? 'Connection timed out. Retrying shortly.' : (e as Error).message); } }
      finally { clearTimeout(timeout); if (!cancelled) { setBusy(false); timer = setTimeout(poll, 15000); } }
    };
    void poll(); return () => { cancelled = true; controller?.abort(); clearTimeout(timer); };
  }, [device.device_id, hours, revision]);
  const config = status?.config, latest = status?.latest_position || null;
  const pending = Boolean(config && status && status.reported_config_version < config.version);
  const live = Boolean(config && config.live_until > now), supported = (status?.tracking_policy_version || 0) >= 1;
  const allTrips = useMemo(() => trips(points), [points]);
  const route = selectedTrip === null ? [] : allTrips[selectedTrip] || [];
  const save = async (update: Partial<Config>) => {
    if (!config) return;
    setSaving(true); setNotice('');
    try {
      const next = await request<Config>('config', { method: 'PUT', body: JSON.stringify({ ...config, ...update }) }, device.device_id);
      setStatus(s => s ? { ...s, config: next } : s); setDialog(null); setRevision(v => v + 1);
      setNotice('Saved. The tracker will receive your changes at its next connection.');
    } finally { setSaving(false); }
  };
  const act = (update: Partial<Config>) => void save(update).catch(e => setError(e.message));
  return <>
    <div className="tracker-heading"><div><h1>{device.name || device.device_id}</h1><button className="text-button" onClick={() => setDialog('rename')}>Rename tracker</button></div><span className="status-pill">{trackerState(status, connected, now)}</span></div>
    {error && <div className="banner error" role="alert">{error}<button onClick={() => setRevision(v => v + 1)}>Retry now</button></div>}
    {notice && <div className="banner notice" role="status">{pending ? notice : 'Changes confirmed by the tracker.'}<button onClick={() => setNotice('')}>Dismiss</button></div>}
    {pending && <div className="banner pending" role="status">Changes pending · waiting for tracker confirmation. Allow up to 15 minutes in battery saver, or longer without coverage.</div>}
    {status && !latest && <section className="setup-card"><h2>Let’s get {device.name || 'your tracker'} connected</h2><ol><li className="done">Tracker registered</li><li className={status.last_seen ? 'done' : ''}>{status.last_seen ? 'Connected to Sentinel' : 'Turn on your tracker and check its charge'}</li><li>Take it outside for its first GPS location</li></ol><p>This page checks automatically. You can leave and return to continue setup.</p></section>}
    <div className="summary-strip"><div><MapPin size={18}/><span>Location<strong>{latest ? age(latest.timestamp, now) : 'Waiting for first location'}</strong></span></div><div><Battery size={18}/><span>Battery<strong>{status?.battery_pct == null ? 'Unknown' : `${Math.round(status.battery_pct)}% estimated`}</strong></span></div><div><Shield size={18}/><span>Safe zone<strong>{zoneState(latest, config?.geofence || null)}</strong></span></div></div>
    <div className="workspace-grid"><section className="map-card"><div className="section-header"><h2>{selectedTrip === null ? 'Last known location' : 'Selected trip'}</h2><button className="text-button" disabled={busy} onClick={() => setRevision(v => v + 1)}>{busy ? 'Refreshing…' : 'Refresh saved data'}</button></div><div className="map-wrap"><TrackerMap position={latest} route={route} fence={config?.geofence || null} focus={focus}/><div className="map-chip">{latest ? `Recorded ${age(latest.timestamp, now)}` : 'Waiting for a GPS location'}</div><button className="locate-button" disabled={!latest && !route.length} onClick={() => setFocus(v => v + 1)}><Crosshair size={16}/>{selectedTrip === null ? 'Center on tracker' : 'Fit trip'}</button></div><div className="map-footer"><MapPin size={18}/><div><strong>{latest ? `${latest.lat.toFixed(5)}, ${latest.lon.toFixed(5)}` : 'No location yet'}</strong><span>{latest ? `Recorded ${date(latest.timestamp)} · accuracy ±${Math.round(latest.accuracy_m)} m` : 'Turn on your tracker and take it outside.'}</span></div></div></section>
    <div className="right-column"><section className="control-card"><h2>Tracking</h2><h3>{live ? pending ? 'Live tracking requested' : 'Live tracking active' : config?.tracking_mode === 'saver' ? 'Battery saver' : 'Everyday'}</h3><p>{live ? `Session ends ${new Date(config!.live_until * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}. Then returns to ${config?.tracking_mode === 'saver' ? 'battery saver' : 'everyday'}.` : config?.tracking_mode === 'saver' ? 'Updates about every 15 minutes. Protection events can increase frequency.' : 'Updates about every 10 seconds while moving and 5 minutes when stationary.'}</p><button className="primary" disabled={!supported || saving || !connected} onClick={() => act({ live_minutes: live ? 0 : 15 })}>{live ? 'End live session' : 'Find now · 15 min live'}</button><button className="text-button" disabled={!config || !supported} onClick={() => setDialog('mode')}>Change tracking mode</button>{!supported && <small>{status?.last_seen ? 'This tracker needs a software update to change tracking modes.' : 'Connect your tracker to unlock tracking options.'}</small>}<small>Requests reach the tracker at its next connection. Update times are targets.</small></section>
    <section className="control-card"><h2>Protection</h2><h3>{pending ? 'Protection changes pending' : config?.armed ? 'Protection on' : 'Protection off'}</h3><p>Detect movement and safe-zone departures while protection is on.</p><button className="secondary" disabled={!config || saving || !connected} onClick={() => act({ armed: !config?.armed })}>{saving ? 'Saving…' : config?.armed ? 'Turn protection off' : 'Turn protection on'}</button><small>Activity appears in this portal. Email, SMS and push delivery are not enabled.</small></section>
    <section className="control-card"><h2>Safe zone</h2><h3>{config?.geofence?.name || (config?.geofence ? 'Safe zone' : 'Choose a safe place')}</h3><p>{config?.geofence ? `${config.geofence.radius_m} m radius · ${config.armed ? 'departure detection enabled' : 'turn protection on to detect departures'}` : 'Place a circle around home, work, or wherever your tracker should stay.'}</p><button className="secondary" disabled={!config} onClick={() => setDialog('zone')}>{config?.geofence ? 'Edit safe zone' : 'Create safe zone'}</button></section></div></div>
    <div className="lower-grid"><section className="history-card"><div className="section-header"><h2>Trip history</h2><select aria-label="History time window" value={hours} onChange={e => { setHours(Number(e.target.value)); setSelectedTrip(null); }}><option value={24}>Last 24 hours</option><option value={168}>Last 7 days</option><option value={720}>Last 30 days</option></select></div>{selectedTrip !== null && <button className="text-button reset-route" onClick={() => { setSelectedTrip(null); setFocus(v => v + 1); }}>Back to tracker location</button>}{!allTrips.length ? <div className="empty-state"><strong>No trips yet</strong><p>Trips appear as your tracker records movement.</p></div> : <div className="ride-list">{allTrips.map((trip, i) => <button key={trip[0].id} className={`ride ${selectedTrip === i ? 'selected' : ''}`} onClick={() => { setSelectedTrip(i); setFocus(v => v + 1); }}><span><strong>{date(trip[0].timestamp)}</strong><small>{trip.length} recorded locations</small></span><span className="ride-distance">{tripDistance(trip).toFixed(2)} km</span></button>)}</div>}<p className="card-foot">30-day history. Distances are estimates; infrequent updates may not form a continuous trip.</p></section><section className="alerts-card"><div className="section-header"><h2>Protection activity</h2></div>{!alerts.length ? <div className="empty-state"><strong>No activity recorded</strong><p>Movement and departures appear here when protection is on.</p></div> : <div className="alert-list">{alerts.map(a => <article className="alert" key={a.id}><Shield size={18}/><div><strong>{a.types.includes('geofence') ? 'Outside safe zone' : 'Movement detected'}</strong><span>{date(a.timestamp)}</span>{a.received_at - a.timestamp > 300 && <small>Received later after reconnection</small>}</div></article>)}</div>}<p className="card-foot">Checks every minute while this portal is open.</p></section></div>
    <footer>Sentinel · Your trackers, within reach.</footer>
    {dialog === 'zone' && config && <ZoneEditor fence={config.geofence} latest={latest} close={() => setDialog(null)} save={fence => save({ geofence: fence })}/>}
    {dialog === 'mode' && config && <ModeEditor config={config} close={() => setDialog(null)} save={save}/>}
    {dialog === 'rename' && <Rename name={device.name || ''} close={() => setDialog(null)} save={async name => { await request('profile', { method: 'PUT', body: JSON.stringify({ name }) }, device.device_id); renamed(name); setDialog(null); }}/>}
  </>;
}
