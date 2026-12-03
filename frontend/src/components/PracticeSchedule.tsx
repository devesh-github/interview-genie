import { useEffect, useState } from "react";
import { api, getErrorMessage, type ScheduleInput, type ScheduleStatus } from "../services/api";

export default function PracticeSchedule() {
  const [draft, setDraft] = useState<ScheduleInput | null>(null);
  const [status, setStatus] = useState<ScheduleStatus | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    let active = true;
    async function refresh(initial: boolean) {
      try {
        const data = await api.getSchedule();
        if (!active) return;
        setStatus(data);
        if (initial) setDraft({enabled:data.enabled, practice_time:data.practice_time, timezone:data.timezone});
        setError("");
      } catch (e) { if (active) setError(getErrorMessage(e)); }
    }
    void refresh(true);
    const timer = window.setInterval(() => void refresh(false), 60000);
    return () => { active = false; window.clearInterval(timer); };
  }, [revision]);
  async function save() {
    if (!draft || busy) return;
    setBusy(true); setError("");
    try { setStatus(await api.saveSchedule(draft)); setRevision(n => n+1); }
    catch(e) { setError(getErrorMessage(e)); }
    finally { setBusy(false); }
  }
  return <section className="panel" style={{marginTop:20}}>
    <h2>Daily practice schedule</h2>
    {error && <p role="alert">{error}</p>}
    {!draft ? <button onClick={() => setRevision(n=>n+1)}>Reload schedule</button> :
      <form onSubmit={e=>{e.preventDefault();void save();}} style={{display:"grid",gap:12}}>
        <label><input type="checkbox" checked={draft.enabled} disabled={busy} onChange={e=>setDraft({...draft,enabled:e.target.checked})}/> Enable in-app reminders</label>
        <label>Practice time<input type="time" required value={draft.practice_time} disabled={busy} onChange={e=>setDraft({...draft,practice_time:e.target.value})}/></label>
        <label>IANA time zone<input required maxLength={100} value={draft.timezone} disabled={busy} onChange={e=>setDraft({...draft,timezone:e.target.value})}/></label>
        <small>Examples: Europe/London, Asia/Kolkata, UTC. Reminders appear only while the app is open.</small>
        <button type="button" disabled={busy} onClick={()=>setDraft({...draft,timezone:Intl.DateTimeFormat().resolvedOptions().timeZone})}>Use device time zone</button>
        <button disabled={busy}>Save schedule</button>
      </form>}
    {status?.due && <p role="status">Your scheduled practice time has arrived. Check today's questions below.</p>}
    {status && <small>Saved: {status.enabled ? `${status.practice_time} (${status.timezone})` : "Reminders off"}. No automatic AI requests.</small>}
  </section>;
}
