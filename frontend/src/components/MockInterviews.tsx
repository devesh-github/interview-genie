import { useEffect, useRef, useState } from "react";
import { api, getErrorMessage, type MockSession, type MockSetup } from "../services/api";
import "./MockInterviews.css";

export default function MockInterviews({role}: {role: string}) {
  const [setup, setSetup] = useState<MockSetup>({role, kind:"Mixed", difficulty:"Adaptive", duration:30});
  const [history, setHistory] = useState<MockSession[]>([]);
  const [session, setSession] = useState<MockSession|null>(null);
  const [position, setPosition] = useState(1);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [remaining, setRemaining] = useState(0);
  const lock = useRef(false);
  const pending = useRef<{request_id:string; setup:MockSetup}|null>(null);
  const [hasPending, setHasPending] = useState(false);
  const clock = useRef(0);
  const dirty = session !== null && draft !== (session.answers[String(position)] ?? "");
  function apply(row: MockSession, p: number) {
    setSession(row); setPosition(p); setDraft(row.answers[String(p)] ?? "");
    clock.current = performance.now() + Math.max(0,row.deadline-row.server_time)*1000;
    setRemaining(Math.max(0,row.deadline-row.server_time));
    setHistory(old => [row,...old.filter(x=>x.id!==row.id)].sort((a,b)=>b.id-a.id));
  }
  useEffect(()=>{
    let active=true;
    api.listMocks().then(rows=>{if(active){setHistory(rows);setLoaded(true);}}).catch(e=>{if(active)setError(getErrorMessage(e));});
    return ()=>{active=false;};
  },[]);
  useEffect(()=>{
    if(session?.status!=="active")return;
    const timer=window.setInterval(()=>setRemaining(Math.max(0,Math.ceil((clock.current-performance.now())/1000))),250);
    return ()=>window.clearInterval(timer);
  },[session]);
  useEffect(()=>{
    if(!dirty)return;
    const warn=(e:BeforeUnloadEvent)=>{e.preventDefault();e.returnValue="";};
    window.addEventListener("beforeunload",warn);
    return ()=>window.removeEventListener("beforeunload",warn);
  },[dirty]);
  async function run(action:()=>Promise<void>){
    if(lock.current)return;
    lock.current=true;setBusy(true);setError("");
    try{await action();}catch(e){setError(getErrorMessage(e));}finally{lock.current=false;setBusy(false);}
  }
  function open(id:number){if(dirty&&!window.confirm("Discard unsaved answer?"))return;void run(async()=>apply(await api.getMock(id),1));}
  function start(){void run(async()=>{
    const data=pending.current ?? {request_id:crypto.randomUUID(),setup:{...setup}};
    pending.current=data;
    setHasPending(true);
    apply(await api.startMock({...data.setup,request_id:data.request_id}),1);
    pending.current=null; setHasPending(false);
  });}
  const active=session?.status==="active"&&remaining>0;
  const answered=session?Object.values(session.answers).filter(a=>a.trim()).length:0;
  return <section className="panel mock-panel">
    <h2>Mock interviews</h2><p className="muted">Five questions, timed practice and a separate AI report. Starting and evaluating each use one logical AI request.</p>
    {error&&<p role="alert" className="mock-error">{error}</p>}
    {!loaded&&<button disabled={busy} onClick={()=>void run(async()=>{setHistory(await api.listMocks());setLoaded(true);})}>Load interview history</button>}
    {loaded&&!session&&<form onSubmit={e=>{e.preventDefault();start();}}>
      <label>Target role<input required maxLength={150} value={setup.role} disabled={busy||hasPending} onChange={e=>setSetup({...setup,role:e.target.value})}/></label>
      <label>Interview type<select value={setup.kind} disabled={busy||hasPending} onChange={e=>setSetup({...setup,kind:e.target.value as MockSetup["kind"]})}>{["Technical","Behavioral","Mixed"].map(x=><option key={x}>{x}</option>)}</select></label>
      <label>Difficulty<select value={setup.difficulty} disabled={busy||hasPending} onChange={e=>setSetup({...setup,difficulty:e.target.value as MockSetup["difficulty"]})}>{["Easy","Medium","Hard","Adaptive"].map(x=><option key={x}>{x}</option>)}</select></label>
      <label>Duration<select value={setup.duration} disabled={busy||hasPending} onChange={e=>setSetup({...setup,duration:Number(e.target.value) as MockSetup["duration"]})}>{[15,30,45].map(x=><option key={x} value={x}>{x} minutes</option>)}</select></label>
      <button disabled={busy||history.some(x=>x.status==="active")&&!hasPending}>{busy?"Working…":hasPending?"Retry start":"Start interview"}</button>
      {hasPending&&<button type="button" disabled={busy} onClick={()=>void run(async()=>{setHistory(await api.listMocks());pending.current=null; setHasPending(false);})}>Refresh history / reset setup</button>}
      {history.some(x=>x.status==="active")&&<p>Resume the existing interview below, or refresh its status.</p>}
    </form>}
    {session&&<div className="mock-session">
      <h3>{session.role} · {session.kind}</h3><p>{session.difficulty} · {session.duration} minutes · {answered}/5 saved answers</p>
      {session.status==="active"&&<p className="mock-clock" role="timer">{Math.floor(remaining/60)}:{String(remaining%60).padStart(2,"0")}</p>}
      {session.status==="active"&&!active&&<p>Time expired. Only saved answers will be evaluated. Refresh status or finish.</p>}
      <h3>Question {position} of 5</h3><p>{session.questions[position-1]}</p>
      <label htmlFor="mock-answer">Your answer</label><textarea id="mock-answer" rows={7} maxLength={6000} value={draft} disabled={!active||busy} onChange={e=>setDraft(e.target.value)}/>
      <p className="muted">{draft.length}/6000 · {dirty?"Unsaved changes":"Saved state"}</p>
      <div className="mock-actions">
        <button disabled={!active||busy||!dirty} onClick={()=>void run(async()=>apply(await api.saveMock(session.id,position,draft),position))}>Save answer</button>
        {[1,2,3,4,5].map(p=><button key={p} disabled={busy||p===position} onClick={()=>{if(!dirty||window.confirm("Discard unsaved answer?")){setPosition(p);setDraft(session.answers[String(p)]??"");}}}>{p}{session.answers[String(p)]?.trim()?" ✓":""}</button>)}
        {session.status==="active"&&<button disabled={busy} onClick={()=>{if(window.confirm(dirty?"Finish and discard unsaved changes?":"Finish interview? Answers cannot be edited afterwards."))void run(async()=>apply(await api.finishMock(session.id),position));}}>Finish interview</button>}
        {session.status==="finished"&&<button disabled={busy||answered===0} onClick={()=>void run(async()=>apply(await api.evaluateMock(session.id),position))}>Evaluate interview</button>}
        <button disabled={busy} onClick={()=>open(session.id)}>Refresh status</button>
        <button disabled={busy} onClick={()=>{if(!dirty||window.confirm("Discard unsaved answer?")){setSession(null);setDraft("");}}}>Back to setup</button>
      </div>
      {session.report&&<div className="mock-report"><h3>Interview report: {session.report.overall_score.toFixed(1)}/10</h3><p>{session.report.answered_count}/5 answered. Unanswered questions count as zero.</p>{session.questions.map((q,i)=>{const f=session.report?.feedback.find(x=>x.position===i+1);return <details key={i}><summary>Question {i+1}: {f?.score??0}/10</summary><p>{q}</p><p>{session.answers[String(i+1)]||"Unanswered"}</p><p>{f?.feedback||"No answer evaluated."}</p></details>;})}<h4>Strengths</h4><ul>{session.report.strengths.map((x,i)=><li key={i}>{x}</li>)}</ul><h4>Improvements</h4><ul>{session.report.improvements.map((x,i)=><li key={i}>{x}</li>)}</ul><p className="muted">AI feedback is guidance, not a hiring decision.</p></div>}
    </div>}
    <h3>Interview history</h3><button disabled={busy} onClick={()=>void run(async()=>{setHistory(await api.listMocks());setLoaded(true);})}>Refresh history</button>
    {loaded&&history.length===0&&<p>No interviews yet.</p>}
    {history.map(row=><div className="mock-history" key={row.id}><span>{row.role} · {new Date(row.started_at*1000).toLocaleString()} · {row.status}{row.report?` · ${row.report.overall_score}/10`:""}</span><button disabled={busy} onClick={()=>open(row.id)}>{row.status==="active"?"Resume":"View"}</button></div>)}
  </section>;
}
