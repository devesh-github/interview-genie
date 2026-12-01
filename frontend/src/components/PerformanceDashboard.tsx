import { useEffect, useState } from "react";
import { api, getErrorMessage, type DashboardData } from "../services/api";
import "./PerformanceDashboard.css";

export default function PerformanceDashboard({revision}: {revision: number}) {
  const [days, setDays] = useState(30);
  const [refresh, setRefresh] = useState(0);
  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true); setError("");
      try { const result = await api.getDashboard(days); if (active) setData(result); }
      catch (err) { if (active) {setError(getErrorMessage(err)); setData(null);} }
      finally { if (active) setLoading(false); }
    }
    void load(); return () => {active = false;};
  }, [days, revision, refresh]);
  const d = data?.days === days ? data : null;
  const fmt = (n: number | null) => n === null ? "Not available" : n.toFixed(1);
  return <section className="panel performance" aria-labelledby="performance-title">
    <h2 id="performance-title">Performance dashboard</h2>
    <div className="performance-controls"><label htmlFor="performance-period">Period</label><select id="performance-period" value={days} onChange={e => setDays(Number(e.target.value))}>{[7,30,90].map(n => <option key={n} value={n}>Last {n} days</option>)}</select><button type="button" disabled={loading} onClick={() => setRefresh(n => n+1)}>Refresh performance</button></div>
    {loading && <p role="status">Updating performance…</p>}{error && <p role="alert">{error}</p>}
    {d && <><div className="performance-metrics">{[
      ["Average score", d.average_score === null ? "Not available" : `${fmt(d.average_score)}/10`],
      ["Change vs previous period", d.score_change === null ? "Not available" : `${d.score_change > 0 ? "+" : ""}${fmt(d.score_change)} points`],
      ["Answered / generated", `${d.answered}/${d.generated}`], ["Evaluated", d.evaluated], ["Completion", `${d.completion_rate}%`],
      ["Current streak (all time)", `${d.current_streak} days`], ["Longest streak (all time)", `${d.longest_streak} days`],
      ["Readiness indicator", d.readiness === null ? "Insufficient evidence" : `${fmt(d.readiness)}/100`]
    ].map(([label,value]) => <div key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>
    <p className="muted">Readiness is a practice heuristic, not a hiring prediction. Requires five evaluated questions; evidence coverage reaches full weight at twenty.</p>
    <h3>Daily score progression</h3>
    <svg className="performance-chart" viewBox="0 0 640 180" role="img" aria-label="Daily average score, zero to ten; missing days have no points">
      {[0,5,10].map(n => <g key={n}><line x1="35" x2="625" y1={155-n*13} y2={155-n*13} stroke="#cbd5e1"/><text x="4" y={159-n*13} fontSize="12">{n}</text></g>)}
      {d.trend.map((p,i) => {const x=35+i*590/Math.max(1,d.trend.length-1); const prev=d.trend[i-1]; return p.average_score === null ? null : <g key={p.day}>{prev && prev.average_score !== null && <line x1={x-590/Math.max(1,d.trend.length-1)} y1={155-prev.average_score*13} x2={x} y2={155-p.average_score*13} stroke="#2563eb" strokeWidth="2"/>}<circle cx={x} cy={155-p.average_score*13} r="3" fill="#2563eb"><title>{p.day}: {p.average_score}/10</title></circle></g>;})}
    </svg><p className="muted">{d.trend[0]?.day} — {d.trend[d.trend.length-1]?.day}</p>
    <h3>Skill performance</h3>{d.skills.length === 0 && <p>No evaluated questions in this period.</p>}{d.skills.map(s => <div className="performance-skill" key={s.skill}><span>{s.skill} · {s.evaluated} evaluated</span><strong>{fmt(s.average_score)}/10</strong><progress max={10} value={s.average_score} aria-label={`${s.skill} score`}/></div>)}
    <details><summary>Daily practice activity and score data</summary><div className="performance-table"><table><thead><tr><th>Date</th><th>Generated</th><th>Answered</th><th>Evaluated</th><th>Score</th></tr></thead><tbody>{d.trend.map(p => <tr key={p.day}><td>{p.day}</td><td>{p.generated}</td><td>{p.answered}</td><td>{p.evaluated}</td><td>{fmt(p.average_score)}</td></tr>)}</tbody></table></div></details>
    <p className="muted">Scores and completion are grouped by question date; streaks use UTC answer submission dates. Earlier scores may change after new attempts.</p></>}
  </section>;
}
