import { useState } from 'react';
import type { Config, Device, Fence, Position } from './types';
import { request } from './api';
import Dialog from './Dialog';
import TrackerMap from './Map';

export function AddTracker({ close, added }: { close: () => void; added: (d: Device) => void }) {
  const [id, setId] = useState(''), [code, setCode] = useState(''), [name, setName] = useState('');
  const [step, setStep] = useState(1), [busy, setBusy] = useState(false), [error, setError] = useState('');
  return <Dialog title={step === 1 ? 'Add your tracker' : 'Give it a name'} close={() => { if (!busy) close(); }}>
    <p>Step {step} of 2 · {step === 1 ? 'Use the tag ID and setup code from the packaging.' : 'Choose a name you’ll recognize on the map.'}</p>
    <form onSubmit={e => { e.preventDefault(); if (step === 1) { setStep(2); return; } setBusy(true); setError(''); void request<Device>('claim', { method: 'POST', body: JSON.stringify({ device_id: id.trim(), claim_code: code.trim(), name: name.trim() }) }).then(added).catch(e => { setError(e.message); setBusy(false); }); }}>
      {step === 1 ? <><label>Tag ID<input autoFocus required pattern="[A-Za-z0-9_-]{1,64}" value={id} onChange={e => setId(e.target.value)} autoComplete="off"/></label><label>Setup code<input required minLength={32} maxLength={128} type="password" value={code} onChange={e => setCode(e.target.value)} autoComplete="off"/></label></> : <label>Tracker name<input autoFocus required maxLength={60} placeholder="My bike, Travel bag, Car…" value={name} onChange={e => setName(e.target.value)}/></label>}
      {error && <p className="form-error" role="alert">{error}</p>}
      <div className="modal-actions"><button disabled={busy} type="button" className="secondary" onClick={() => step === 1 ? close() : setStep(1)}>{step === 1 ? 'Cancel' : 'Back'}</button><button disabled={busy} className="primary">{busy ? 'Adding…' : step === 1 ? 'Continue' : 'Add tracker'}</button></div>
    </form>
  </Dialog>;
}

export function Rename({ name, close, save }: { name: string; close: () => void; save: (name: string) => Promise<void> }) {
  const [value, setValue] = useState(name), [busy, setBusy] = useState(false), [error, setError] = useState('');
  return <Dialog title="Rename tracker" close={() => { if (!busy) close(); }}><form onSubmit={e => { e.preventDefault(); setBusy(true); void save(value.trim()).catch(e => { setError(e.message); setBusy(false); }); }}><label>Name<input autoFocus required maxLength={60} value={value} onChange={e => setValue(e.target.value)}/></label>{error && <p role="alert" className="form-error">{error}</p>}<div className="modal-actions"><button type="button" disabled={busy} onClick={close}>Cancel</button><button className="primary" disabled={busy}>{busy ? 'Saving…' : 'Save name'}</button></div></form></Dialog>;
}

export function ModeEditor({ config, close, save }: { config: Config; close: () => void; save: (c: Partial<Config>) => Promise<void> }) {
  const [mode, setMode] = useState(config.tracking_mode), [minutes, setMinutes] = useState(15);
  const [busy, setBusy] = useState(false), [error, setError] = useState('');
  const submit = (c: Partial<Config>) => { setBusy(true); setError(''); void save(c).catch(e => { setError(e.message); setBusy(false); }); };
  return <Dialog title="Tracking mode" close={() => { if (!busy) close(); }}><p>Choose how often your tracker sends a location.</p><fieldset disabled={busy} className="mode-options"><legend>Regular tracking</legend><label><input type="radio" name="mode" checked={mode === 'everyday'} onChange={() => setMode('everyday')}/><span><strong>Everyday · recommended</strong><small>About 10 seconds while moving, 5 minutes stationary.</small></span></label><label><input type="radio" name="mode" checked={mode === 'saver'} onChange={() => setMode('saver')}/><span><strong>Battery saver</strong><small>About every 15 minutes. Longer gaps between locations; protection events can trigger faster updates.</small></span></label></fieldset><p>Less frequent updates can delay departure detection. Battery life depends on signal and movement.</p><button disabled={busy} className="primary" onClick={() => submit({ tracking_mode: mode, live_minutes: 0 })}>Save regular mode</button><hr/><label>Temporary live session<select disabled={busy} value={minutes} onChange={e => setMinutes(Number(e.target.value))}><option value={15}>15 minutes</option><option value={30}>30 minutes</option><option value={60}>60 minutes</option></select></label><p>Targets a location every 10 seconds after the tracker connects. Returns automatically to your saved regular mode.</p><button className="secondary" disabled={busy} onClick={() => submit({ live_minutes: minutes })}>Start live session</button>{error && <p className="form-error" role="alert">{error}</p>}</Dialog>;
}

export function ZoneEditor({ fence, latest, close, save }: { fence: Fence | null; latest: Position | null; close: () => void; save: (f: Fence | null) => Promise<void> }) {
  const [center, setCenter] = useState<{ lat: number; lon: number } | null>(fence || latest);
  const [name, setName] = useState(fence?.name || 'Home'), [radius, setRadius] = useState(fence?.radius_m || 200);
  const [focus, setFocus] = useState(0), [busy, setBusy] = useState(false), [error, setError] = useState('');
  const draft = center ? { lat: center.lat, lon: center.lon, name, radius_m: radius } : null;
  const submit = (value: Fence | null) => { setBusy(true); setError(''); void save(value).catch(e => { setError(e.message); setBusy(false); }); };
  return <Dialog title="Create a safe place" close={() => { if (!busy) close(); }}><p>Tap the map to place the center, then adjust the circle. Departures are recorded while protection is on.</p><form onSubmit={e => { e.preventDefault(); if (draft) submit(draft); }}><label>Zone name<input required maxLength={60} value={name} onChange={e => setName(e.target.value)}/></label><div className="zone-map"><TrackerMap position={latest} route={[]} fence={draft} focus={focus} onPick={(lat, lon) => setCenter({ lat, lon })}/></div>{latest && <button type="button" className="text-button" onClick={() => { setCenter(latest); setFocus(v => v + 1); }}>Use tracker location · recorded {new Date(latest.timestamp * 1000).toLocaleString()}</button>}<label>Radius: {radius.toLocaleString()} m<input type="range" min={50} max={Math.max(2000, fence?.radius_m || 0)} step={50} value={radius} onChange={e => setRadius(Number(e.target.value))}/></label><details><summary>Set exact coordinates</summary><label>Latitude<input type="number" min={-90} max={90} step="any" value={center?.lat ?? ''} onChange={e => { if (e.target.value) setCenter({ lat: Number(e.target.value), lon: center?.lon || 0 }); }}/></label><label>Longitude<input type="number" min={-180} max={180} step="any" value={center?.lon ?? ''} onChange={e => { if (e.target.value) setCenter({ lon: Number(e.target.value), lat: center?.lat || 0 }); }}/></label><button type="button" className="text-button" onClick={() => setFocus(v => v + 1)}>Show on map</button></details><p className="field-note">GPS accuracy is considered at the boundary. Infrequent updates or poor coverage can delay activity.</p>{!center && <p role="status">Select a point on the map to continue.</p>}{error && <p className="form-error" role="alert">{error}</p>}<div className="modal-actions"><button type="button" disabled={busy} onClick={close}>Cancel</button><button className="primary" disabled={!center || busy}>{busy ? 'Saving…' : 'Save safe zone'}</button></div>{fence && <button type="button" className="danger-link" disabled={busy} onClick={() => submit(null)}>Remove safe zone</button>}</form></Dialog>;
}
