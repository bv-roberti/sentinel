import { useCallback, useEffect, useMemo, useState } from 'react';
import { Activity, ArrowDownLeft, ArrowUpRight, Battery, Bike, ChevronRight, CircleHelp, Crosshair, History, LocateFixed, LogOut, MapPin, Radio, Route, Settings2, Shield, ShieldCheck, WifiOff } from 'lucide-react';
import { allPages, request } from './api';
import { auth, localAuth, login, logout, token } from './auth';
import type { Alert, Config, Position, Status } from './types';
import TrackerMap from './Map';
import { tripDistance, trips } from './trips';

function age(timestamp: number | null | undefined, now: number): string {
  if (!timestamp) return 'Never';
  const elapsed = Math.max(0, now - timestamp);
  return elapsed < 60 ? `${elapsed}s ago` : elapsed < 3600 ? `${Math.floor(elapsed / 60)}m ago` : `${Math.floor(elapsed / 3600)}h ago`;
}
const date = (timestamp: number) => new Date(timestamp * 1000).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });

export default function App() {
  const [signedIn, setSignedIn] = useState(false);
  const [authReady, setAuthReady] = useState(false);
  const [status, setStatus] = useState<Status | null>(null);
  const [points, setPoints] = useState<Position[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [hours, setHours] = useState(24);
  const [selected, setSelected] = useState<number | null>(null);
  const [error, setError] = useState('');
  const [connected, setConnected] = useState(false);
  const [busy, setBusy] = useState(false);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState('');
  const [focus, setFocus] = useState(0);
  const [revision, setRevision] = useState(0);
  const [tab, setTab] = useState('Overview');
  const [now, setNow] = useState(Math.floor(Date.now() / 1000));
  const [fenceOpen, setFenceOpen] = useState(false);
  const [radius, setRadius] = useState(200);
  const [latitude, setLatitude] = useState('');
  const [longitude, setLongitude] = useState('');

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        if (new URLSearchParams(location.search).has('code') && auth) {
          await auth.signinRedirectCallback(); history.replaceState({}, '', '/');
        }
        if (!cancelled) setSignedIn(Boolean(await token()));
      } catch (e) { if (!cancelled) setError((e as Error).message); }
      finally { if (!cancelled) setAuthReady(true); }
    })();
    const timer = setInterval(() => setNow(Math.floor(Date.now() / 1000)), 1000);
    return () => { cancelled = true; clearInterval(timer); };
  }, []);
  useEffect(() => {
    if (!signedIn) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout>;
    const controller = new AbortController();
    let count = 0;
    const poll = async () => {
      setBusy(true);
      const timeout = setTimeout(() => controller.abort(), 25000);
      try {
        const next = await request<Status>('status', { signal: controller.signal });
        if (cancelled) return;
        setStatus(next); setConnected(true); setError('');
        if (count % 4 === 0) {
          const end = next.server_time, start = end - hours * 3600;
          const [route, events] = await Promise.all([
            allPages<Position>('positions', start, end, controller.signal),
            allPages<Alert>('alerts', end - 30 * 86400, end, controller.signal),
          ]);
          if (!cancelled) { setPoints(route); setAlerts(events); }
        }
        count++;
      } catch (e) {
        if (!cancelled) { setConnected(false); setError(controller.signal.aborted ? 'Request timed out. Use Refresh to retry.' : (e as Error).message); }
      } finally {
        clearTimeout(timeout);
        if (!cancelled) { setBusy(false); if (!controller.signal.aborted) timer = setTimeout(poll, 15000); }
      }
    };
    void poll();
    return () => { cancelled = true; controller.abort(); clearTimeout(timer); };
  }, [signedIn, hours, revision]);

  const allTrips = useMemo(() => trips(points), [points]);
  const route = selected === null ? points : allTrips[selected] || [];
  const latest = status?.latest_position || null;
  const online = connected && status?.online && now - (status.last_seen || 0) <= 420;
  const config = status?.config;
  const save = useCallback(async (update: Partial<Config>) => {
    if (!config) return;
    setSaving(true); setNotice('');
    try {
      const saved = await request<Config>('config', { method: 'PUT', body: JSON.stringify({ ...config, ...update }) });
      setStatus(s => s ? { ...s, config: saved } : s);
      setNotice('Saved to cloud. The tracker receives this setting at its next sync.'); setFenceOpen(false); setRevision(r => r + 1);
    } catch (e) { setError((e as Error).message); }
    finally { setSaving(false); }
  }, [config]);
  const openFence = () => {
    setLatitude(String(config?.geofence?.lat ?? latest?.lat ?? ''));
    setLongitude(String(config?.geofence?.lon ?? latest?.lon ?? ''));
    setRadius(config?.geofence?.radius_m ?? 200); setFenceOpen(true);
  };

  if (!authReady) return <div className="auth-screen"><Shield size={40}/><p>Opening Sentinel…</p></div>;
  if (!signedIn) return <div className="auth-screen"><div className="auth-card"><span className="brand-icon"><Shield size={27}/></span><p className="eyebrow">SENTINEL / H6</p><h1>Your bike.<br/>Within reach.</h1><p>Location, ride history, and theft protection for your HiKNiGHT H6.</p><button className="primary" onClick={() => login().catch(e => setError(e.message))}>Sign in securely <ArrowUpRight size={18}/></button>{error && <p className="error" role="alert">{error}</p>}<small>Private access · Device credentials stay on your tracker</small></div></div>;

  return <div className="shell">
    <aside className="sidebar"><a className="brand" href="/"><span className="brand-icon"><Shield size={23}/></span>sentinel<span className="brand-dot">.</span></a><p className="nav-caption">YOUR WORKSPACE</p>
      <nav>{[{ name: 'Overview', icon: LocateFixed }, { name: 'Ride history', icon: Route }, { name: 'Protection', icon: ShieldCheck }, { name: 'Alerts', icon: Activity }].map(({ name, icon: Icon }) => <button key={name} className={tab === name ? 'nav-item active' : 'nav-item'} onClick={() => { setTab(name); document.getElementById(name === 'Overview' ? 'overview' : name === 'Ride history' ? 'rides' : name === 'Protection' ? 'protection' : 'alerts')?.scrollIntoView({ behavior: 'smooth' }); }}><Icon size={19}/>{name}{name === 'Alerts' && alerts.length > 0 && <span className="count">{alerts.length}</span>}</button>)}</nav>
      <div className="sidebar-bottom"><div className="device-card"><div className="device-icon"><Bike size={25}/></div><div><strong>HiKNiGHT H6</strong><small>Personal tracker</small></div><span className={`dot ${online ? 'green' : ''}`}/></div><a className="help-link" href="https://github.com/bv-roberti/sentinel#readme" target="_blank" rel="noreferrer"><CircleHelp size={17}/> Setup & documentation <ArrowUpRight size={15}/></a><button className="signout" onClick={() => void logout()}><LogOut size={16}/> Sign out</button><p className="sidebar-foot">A little more peace of mind.</p></div>
    </aside>
    <main id="overview"><header><div><div className="breadcrumb">WORKSPACE <ChevronRight size={12}/> H6 TRACKER</div><h1>Your bike, at a glance<span>.</span></h1><p>Every ride. Every stop. All in one place.</p></div><div className="header-status"><span className={`dot ${online ? 'green' : ''}`}/>{!connected ? 'Connection unknown' : online ? 'Tracker online' : 'Tracker offline'}<small>{localAuth ? 'LOCAL DEVELOPMENT' : 'LIVE TRACKING'}</small></div></header>
      {error && <div className="banner error" role="alert"><WifiOff size={18}/><span>{error} {status ? 'Showing last loaded data.' : ''}</span><button onClick={() => setRevision(r => r + 1)}>Refresh</button><button onClick={() => login().catch(e => setError(e.message))}>Sign in</button></div>}
      {notice && <div className="banner notice" role="status">{notice}<button onClick={() => setNotice('')}>Dismiss</button></div>}
      {config && status && status.reported_config_version < config.version && <div className="banner notice" role="status">Protection settings are saved in the cloud. Waiting for the tracker to acknowledge version {config.version}.</div>}
      <section className="metrics" aria-label="Tracker telemetry">
        <article className="metric"><span className="metric-icon"><Activity size={19}/></span><p>Current speed</p><strong>{latest && now - latest.timestamp < 90 && online ? Math.round(latest.speed_kph) : '—'}<small>km/h</small></strong><span>{latest && now - latest.timestamp < 90 ? latest.speed_kph >= 3 ? 'Bike is moving' : 'Currently stationary' : 'Waiting for a fresh fix'}</span></article>
        <article className="metric"><span className="metric-icon"><Battery size={20}/></span><p>Tracker battery</p><strong>{status?.battery_pct != null ? Math.round(status.battery_pct) : '—'}<small>%</small></strong><span>Estimated · tracker cell</span></article>
        <article className="metric"><span className="metric-icon"><Radio size={19}/></span><p>GPS signal</p><strong className="text-value">{status?.gps_status === 'fix' && latest && now - latest.timestamp <= 420 ? 'Acquired' : status?.gps_status === 'searching' ? 'Searching' : 'No recent fix'}</strong><span>{latest ? `Reported accuracy ±${Math.round(latest.accuracy_m)} m` : 'Waiting for first position'}</span></article>
        <article className="metric"><span className="metric-icon"><History size={19}/></span><p>Last contact</p><strong className="text-value">{age(status?.last_seen, now)}</strong><span>{status?.last_seen ? date(status.last_seen) : 'No device contact yet'}</span></article>
      </section>
      <div className="workspace-grid"><section className="map-card"><div className="section-header"><div><span className="live-dot"/> <h2>Live location</h2><span className="tag">H6</span></div><button className="text-button" disabled={busy} onClick={() => setRevision(r => r + 1)}>{busy ? 'Syncing…' : 'Refresh'} <History size={14}/></button></div><div className="map-wrap"><TrackerMap position={latest} route={route} fence={config?.geofence || null} focus={focus}/><div className="map-chip"><span className={`dot ${online ? 'green' : ''}`}/>{latest ? `Location updated ${age(latest.timestamp, now)}` : 'Waiting for your first GPS position'}</div><button className="locate-button" onClick={() => setFocus(v => v + 1)}><Crosshair size={16}/> {selected === null ? 'Locate bike' : 'Fit ride'}</button></div><div className="map-footer"><MapPin size={18}/><div><strong>{latest ? `${latest.lat.toFixed(5)}, ${latest.lon.toFixed(5)}` : 'No location yet'}</strong><span>{latest ? 'Last known GPS coordinates' : 'Connect your tracker or run the GPS simulator'}</span></div><span className="map-legend"><i/> {selected === null ? 'Recorded route' : 'Selected ride'}</span></div></section>
        <div className="right-column"><section className="protection-card" id="protection"><div className="section-header"><h2>Theft protection</h2><Shield size={18}/></div><div className={`shield-orbit ${config?.armed ? 'armed' : ''}`}><ShieldCheck size={34}/></div><h3>{config?.armed ? 'Protection is armed' : 'Ready when you are'}</h3><p>{config?.armed ? 'Monitoring motion and your safe zone.' : 'Arm your tracker when you park your bike.'}</p><button disabled={!config || saving || !connected} className={config?.armed ? 'secondary full' : 'primary full'} onClick={() => void save({ armed: !config?.armed })}><Shield size={17}/>{saving ? 'Saving…' : config?.armed ? 'Disarm protection' : 'Arm protection'}</button><div className="protection-note"><span className="dot green"/> Cloud configuration · syncs with tracker</div></section>
        <section className="fence-card"><div className="section-header"><h2>Safe zone</h2><button className="icon-button" aria-label="Configure geofence" disabled={!config} onClick={openFence}><Settings2 size={18}/></button></div><div className="fence-summary"><div className="fence-icon"><LocateFixed size={24}/></div><div><strong>{config?.geofence ? 'Geofence configured' : 'Create a safe zone'}</strong><span>{config?.geofence ? `${config.geofence.radius_m} m radius` : 'Know when your bike leaves'}</span></div></div><button className="text-button" disabled={!config} onClick={openFence}>{config?.geofence ? 'Edit boundary' : 'Set up geofence'} <ArrowUpRight size={15}/></button></section></div></div>
      <div className="lower-grid"><section className="history-card" id="rides"><div className="section-header"><div><h2>Ride history</h2><span className="subtle">{allTrips.length} rides</span></div><select aria-label="History time window" value={hours} onChange={e => { setHours(Number(e.target.value)); setSelected(null); }}><option value={24}>Last 24 hours</option><option value={168}>Last 7 days</option><option value={720}>Last 30 days</option></select></div>{selected !== null && <button className="text-button reset-route" onClick={() => setSelected(null)}>Show all routes</button>}{!allTrips.length ? <div className="empty-state"><Route size={28}/><strong>No rides in this window</strong><p>Your routes will appear as your tracker records movement.</p></div> : <div className="ride-list">{allTrips.map((trip, i) => <button className={`ride ${selected === i ? 'selected' : ''}`} key={trip[0].id} onClick={() => { setSelected(i); setFocus(v => v + 1); }}><span className="ride-icon"><Bike size={21}/></span><span><strong>{date(trip[0].timestamp)}</strong><small><ArrowUpRight size={12}/>{new Date(trip[0].timestamp * 1000).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'})} <ArrowDownLeft size={12}/>{new Date(trip[trip.length - 1].timestamp * 1000).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit'})}</small></span><span className="ride-distance"><strong>{tripDistance(trip).toFixed(2)} km</strong><small>{Math.max(1, Math.round((trip[trip.length - 1].timestamp - trip[0].timestamp) / 60))} min · {trip.length} fixes</small></span><ChevronRight size={17}/></button>)}</div>}<div className="card-foot">History is available for 30 days. Routes are estimated from GPS fixes.</div></section>
      <section className="alerts-card" id="alerts"><div className="section-header"><h2>Protection activity</h2><span className="tag">30 DAYS</span></div>{!alerts.length ? <div className="empty-state"><ShieldCheck size={28}/><strong>All quiet here</strong><p>Motion and geofence alerts will appear here when protection is armed.</p></div> : <div className="alert-list">{alerts.map(a => <article className="alert" key={a.id}><span className="alert-icon"><Activity size={18}/></span><div><strong>{a.types.includes('geofence') ? 'Outside safe zone' : 'Motion detected'}</strong><span>{date(a.timestamp)}</span><small>{a.position.lat.toFixed(4)}, {a.position.lon.toFixed(4)}{a.received_at - a.timestamp > 300 ? ' · delayed upload' : ''}</small></div></article>)}</div>}<div className="card-foot">Dashboard alerts · updates every 60 seconds</div></section></div>
      <footer><span><Shield size={13}/> SENTINEL / H6 GPS TRACKER</span><span>Built for the ride. Ready for the stop.</span></footer>
    </main>
    {fenceOpen && <div className="modal-backdrop" onClick={() => setFenceOpen(false)}><section className="modal" role="dialog" aria-modal="true" aria-labelledby="fence-title" onClick={e => e.stopPropagation()}><h2 id="fence-title">Your bike’s safe zone</h2><p>Alerts trigger beyond the radius plus reported GPS uncertainty, while armed.</p><form onSubmit={e => { e.preventDefault(); void save({ geofence: { lat: Number(latitude), lon: Number(longitude), radius_m: radius } }); }}><label>Latitude<input autoFocus required type="number" min="-90" max="90" step="any" value={latitude} onChange={e => setLatitude(e.target.value)}/></label><label>Longitude<input required type="number" min="-180" max="180" step="any" value={longitude} onChange={e => setLongitude(e.target.value)}/></label><label>Radius (meters)<input required type="number" min="50" max="50000" value={radius} onChange={e => setRadius(Number(e.target.value))}/></label>{latest && <button type="button" className="text-button" onClick={() => { setLatitude(String(latest.lat)); setLongitude(String(latest.lon)); }}>Use last known location</button>}<div className="modal-actions"><button type="button" className="secondary" onClick={() => setFenceOpen(false)}>Cancel</button><button disabled={saving} className="primary">{saving ? 'Saving…' : 'Save safe zone'}</button></div>{config?.geofence && <button type="button" disabled={saving} className="danger-link" onClick={() => void save({ geofence: null })}>Remove geofence</button>}</form></section></div>}
  </div>;
}
