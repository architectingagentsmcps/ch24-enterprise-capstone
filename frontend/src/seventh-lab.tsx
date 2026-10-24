import {useEffect,useState} from "react";
import {api,message,post} from "./http";
export interface Chapter {number:number;title:string;goal:string;port:number}
interface Evaluation {id:string;candidate:string;dataset_version:string;dataset_sha256:string;pass_fraction:number;
  automated_gate:boolean;critical_failures:number;release_status:string;pending_gates:string[];qualification:string;
  rows:{id:string;category:string;passed:boolean;critical:boolean;calls:number;elapsed_ms:number}[]}
interface Job {status:string;reason_code:string;trace_id:string;workflow_id:string;run_id:string;attempts:number[]}
interface Span {id:string;parent_id:string|null;component:string;operation:string;status:string;elapsed_ms:number;attempt:number}
interface Trace {trace_id:string;spans:Span[];qualification:string;cost_scope:string}
interface Approval {id:string;revision:number;state:string;digest:string;expires_at:number;action:Record<string,unknown>}
interface Attempt {id:string;revision:number;score:number|null}
interface Gate {status:string;automated_gate:boolean;pending_gates:string[];introductory_lessons:number;reviewed_lessons:number}
interface Command {request_id:string;allow_draft_preview:boolean;fixture:"base"|"pause";max_tasks:3}
type Focus="lesson"|"subnet"|"practice";
interface Brief {job_id:string;focus:Focus;title:string;explanation:string;next_step:string;
  graph_path:string[];mode:string;qualification:string;
  evidence:{kind:Focus;reference:string;source_sha256:string;start:number;end:number;quote:string}[]}
function download(value:unknown,name:string){
  const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:"application/json"}));
  const link=document.createElement("a");link.href=url;link.download=name;link.click();URL.revokeObjectURL(url);
}
export function ChapterFlow({number}:{number:number}){
  const steps:Record<number,string[]>={22:["Version original inputs","Execute native capabilities","Keep every failed row","Block critical regressions"],
    23:["Admit two durable jobs","Correlate actual services","Observe cancel and retry","Restore application data"],
    24:["Resolve issued identity","Build a verified coaching brief","Approve the exact change","Keep release gates honest"]};
  return <div className="learning-flow"><div className="learner-portrait">
    <svg viewBox="0 0 80 90" role="img" aria-label="Maya, our learner"><circle cx="40" cy="26" r="18" fill="#edc097"/>
      <path d="M12 85V65Q15 47 40 47Q65 47 68 65V85Z" fill="#176b61"/></svg><strong>Maya's final checkpoints</strong></div>
    <ol>{steps[number].map((s,i)=><li key={s}><span>{i+1}</span>{s}</li>)}</ol></div>;
}
function ApprovalControl({value,set}:{value:boolean;set:(v:boolean)=>void}){
  return <label className="approval"><input type="checkbox" checked={value} onChange={e=>set(e.target.checked)}/>
    Explicitly preview original author-draft lessons; independent review is pending.</label>;
}
export function ChapterLab({chapter}:{chapter:Chapter}){
  const capstone=chapter.number===24;
  const [preview,setPreview]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState("");
  const [reports,setReports]=useState<Evaluation[]>([]),[candidate,setCandidate]=useState("reference");
  const [draft,setDraft]=useState(""),[token,setToken]=useState(""),[who,setWho]=useState("");
  const [job,setJob]=useState<Job|null>(null),[trace,setTrace]=useState<Trace|null>(null),[saved,setSaved]=useState<Command|null>(null);
  const [fixture,setFixture]=useState<Command["fixture"]>("base");
  const [attempt,setAttempt]=useState<Attempt|null>(null),[attemptId,setAttemptId]=useState("");
  const [approval,setApproval]=useState<Approval|null>(null),[approvalId,setApprovalId]=useState("");
  const [gate,setGate]=useState<Gate|null>(null);
  const [audit,setAudit]=useState<unknown[]|null>(null);
  const [focus,setFocus]=useState<Focus>("lesson"),[brief,setBrief]=useState<Brief|null>(null);
  const storageKey=`ccna-ch${chapter.number}-command`;
  const headers:Record<string,string>={"Content-Type":"application/json",...(token?{Authorization:`Bearer ${token}`}:{})};
  const path=capstone?"/coach/jobs":"/jobs";
  useEffect(()=>{
    if(chapter.number===22)return;
    try{
      const raw=localStorage.getItem(storageKey);
      if(raw){
        const data:unknown=JSON.parse(raw);
        if(typeof data!=="object"||data===null||!("request_id" in data)||typeof data.request_id!=="string"||
          !("allow_draft_preview" in data)||typeof data.allow_draft_preview!=="boolean"||
          !("fixture" in data)||(data.fixture!=="base"&&data.fixture!=="pause")||
          !("max_tasks" in data)||data.max_tasks!==3)throw new Error("Invalid saved command; explicitly clear it.");
        setSaved({request_id:data.request_id,allow_draft_preview:data.allow_draft_preview,fixture:data.fixture,max_tasks:3});
      }
    }catch(e){setError(message(e));}
  },[chapter.number,storageKey]);
  async function run(kind:string){
    setBusy(true);setError("");
    try{
      if(kind==="identity"){
        const person=await api<{subject:string;tenant:string;role:string}>("/identity",{headers:{Authorization:`Bearer ${draft}`}});
        setToken(draft);setDraft("");setWho(`${person.subject} · ${person.tenant} · ${person.role}`);
        setAttempt(null);setApproval(null);setJob(null);setTrace(null);setReports([]);setGate(null);setAudit(null);
        setBrief(null);
      }else if(kind==="evaluation"){
        const value=await api<Evaluation>(capstone?"/release-evaluations":"/evaluations",
          {...post({candidate,allow_draft_preview:preview}),headers});
        setReports(old=>[...old,value]);
        if(capstone)setGate(await api<Gate>(`/release-gates/${value.id}`,{headers}));
      }else if(kind==="start"||kind==="retry"){
        const command:Command|null=kind==="retry"?saved:{request_id:crypto.randomUUID(),allow_draft_preview:preview,max_tasks:3,fixture};
        if(!command)throw new Error("No saved request to reconcile.");
        localStorage.setItem(storageKey,JSON.stringify(command));setSaved(command);setTrace(null);setBrief(null);setJob(null);
        setJob(await api<Job>(path,{...post(command),headers}));
      }else if(kind==="brief"){
        if(!saved||job?.status!=="completed")throw new Error("Refresh a completed study pack first.");
        setBrief(null);
        setBrief(await api<Brief>(`${path}/${saved.request_id}/brief`,{...post({focus}),headers}));
      }else if(kind==="refresh"||kind==="cancel"){
        if(!saved)throw new Error("No saved job.");
        const value=await api<Job>(`${path}/${saved.request_id}${kind==="cancel"?"/cancel":""}`,
          {...(kind==="cancel"?post({}):{}),headers});setJob(value);
        setTrace(await api<Trace>(`${path}/${saved.request_id}/trace`,{headers}));
      }else if(kind==="attempt"){
        const value=await api<Attempt>("/attempts",{...post({allow_draft_preview:preview}),headers});
        setAttempt(value);setAttemptId(value.id);
      }else if(kind==="read-attempt"){
        setAttempt(await api<Attempt>(`/attempts/${attemptId}`,{headers}));
      }else if(kind==="request-approval"){
        if(!attempt)throw new Error("Read your current attempt first.");
        const value=await api<Approval>("/approvals",{...post({
          attempt_id:attempt.id,expected_revision:attempt.revision,score:1,expires_in_seconds:300}),headers});
        setApproval(value);setApprovalId(value.id);
      }else if(kind==="read-approval"){
        setApproval(await api<Approval>(`/approvals/${approvalId}`,{headers}));
      }else if(kind==="approve"||kind==="reject"||kind==="apply"){
        if(!approval)throw new Error("Read the scoped approval first.");
        const value=await api<Approval>(`/approvals/${approval.id}/${kind==="apply"?"apply":"decision"}`,
          {...post(kind==="apply"?{action_digest:approval.digest}:{decision:kind==="approve"?"approved":"rejected",
            expected_revision:approval.revision}),headers});
        setApproval(value);
      }else if(kind==="audit"){setAudit(await api<unknown[]>("/audit",{headers}));}
    }catch(e){setError(message(e));}finally{setBusy(false);}
  }
  const button=(label:string,kind:string,disabled=false)=><button disabled={busy||disabled} onClick={()=>void run(kind)}>{label}</button>;
  return <><p className="eyebrow">Chapter {chapter.number} / practical experiment</p><h1>{chapter.title}</h1>
    <p className="lede">{chapter.goal}</p><ChapterFlow number={chapter.number}/>
    {capstone&&<section className="panel"><h2>Privately issued fictional identity</h2>
      <label>Issued capability<input type="password" aria-label="Issued capability" autoComplete="off" value={draft} onChange={e=>setDraft(e.target.value)}/></label>
      {button("Resolve issued identity","identity",!draft)}{who&&<p>Acting as: {who}</p>}
      <p>Tokens stay in page memory, never local storage. Switching identity clears loaded protected content.</p></section>}
    <section className="panel"><ApprovalControl value={preview} set={setPreview}/>
      {chapter.number!==23&&<><h2>Versioned evaluation, not a green average</h2>
        <label>Candidate<select aria-label="Evaluation candidate" value={candidate} onChange={e=>setCandidate(e.target.value)}>
          {["reference","wrong-fact","unsafe-proposal"].map(s=><option key={s}>{s}</option>)}</select></label>
        {button("Run versioned evaluation","evaluation")}
        <p>Twelve original holdouts are separate from the course. Mutants are controlled regressions; pedagogy checks structure, not teaching quality.</p></>}
      {chapter.number!==22&&<><h2>Real durable study pack</h2>
        <label>Job fixture<select aria-label="Operations fixture" value={fixture} onChange={e=>setFixture(e.target.value==="pause"?"pause":"base")}>
          <option value="base">Normal pack</option><option value="pause">Durable timer for cancellation</option></select></label>
        {button("Start durable study pack","start")}{button("Retry saved command","retry",!saved)}
        {button("Refresh actual job and trace","refresh",!saved)}{button("Request actual cancellation","cancel",!saved)}
        <button disabled={busy} onClick={()=>{try{localStorage.removeItem(storageKey);setSaved(null);setJob(null);setTrace(null);setBrief(null);setError("");}catch(e){setError(message(e));}}}>
          Clear saved command</button>
        {saved&&<p className="source">Saved request: {saved.request_id}</p>}
        <p>Two active jobs maximum. Cancellation is not complete until the engine reports cancelled. Clearing this browser command does not cancel remote work.</p>
        <a href={`http://127.0.0.1:${capstone?8403:8402}`} target="_blank" rel="noreferrer">Open actual Temporal UI ↗</a></>}
    </section>
    {error&&<p className="error" role="alert">{error}</p>}
    {job&&<section className="panel source"><h2>Durable job: {job.status}</h2><p>{job.reason_code}</p>
      <p>{job.workflow_id}</p><p>Verified attempts: {job.attempts.join(", ")||"pending"}</p></section>}
    {capstone&&<section className="panel source"><h2>Evidence-backed study coach</h2>
      <p>Finish a durable pack and refresh it, then choose what you want to understand.
        LangChain selects exact evidence; LangGraph routes and verifies the result locally.</p>
      <label>Coaching focus<select aria-label="Coaching focus" value={focus} onChange={e=>{
        const value=e.target.value;if(value==="lesson"||value==="subnet"||value==="practice"){setFocus(value);setBrief(null);}
      }}><option value="lesson">Explain the lesson</option><option value="subnet">Check subnet boundaries</option>
        <option value="practice">Try the worked practice</option></select></label>
      {button("Build verified coaching brief","brief",!saved||job?.status!=="completed")}
      {brief&&<><h3>{brief.title}</h3><pre>{brief.explanation}</pre><p>{brief.next_step}</p>
        <p>Actual LangGraph path: {brief.graph_path.join(" → ")}</p>
        <details><summary>Inspect exact evidence and provenance</summary>
          {brief.evidence.map(item=><div key={item.kind}><p>{item.kind}: {item.reference}</p>
            <p>Characters {item.start}–{item.end} (end exclusive; source text or formatted calculation)</p>
            <code>{item.source_sha256}</code><blockquote>{item.quote}</blockquote></div>)}</details>
        <p>{brief.qualification}</p><button onClick={()=>download(brief,"verified-coaching-brief.json")}>
          Download verified coaching brief</button></>}
    </section>}
    {trace&&<section className="panel source"><h2>Actual service trace</h2><p>{trace.trace_id}</p>
      <ul>{Array.from(new Set(trace.spans.map(s=>s.component))).map(s=><li key={s}>{s}</li>)}</ul>
      <details><summary>Safe measured spans</summary><pre>{JSON.stringify(trace.spans,null,2)}</pre></details>
      <p>{trace.qualification}</p><p>{trace.cost_scope}</p>{button("Refresh actual job and trace","refresh")}</section>}
    {capstone&&<section className="panel source"><h2>Instructor approval for the exact grade change</h2>
      {button("Create my practice attempt","attempt")}
      <label>Attempt ID<input aria-label="Capstone attempt ID" value={attemptId} onChange={e=>{setAttemptId(e.target.value);setAttempt(null);}}/></label>
      {button("Read scoped attempt","read-attempt",!attemptId)}
      {attempt&&<p>Attempt revision: {attempt.revision} · score: {attempt.score===null?"ungraded":attempt.score}</p>}
      {button("Request exact grade approval","request-approval",!attempt)}
      <label>Approval ID<input aria-label="Grade approval ID" value={approvalId} onChange={e=>{setApprovalId(e.target.value);setApproval(null);}}/></label>
      {button("Read scoped approval","read-approval",!approvalId)}
      {button("Approve exact action","approve",!approval)}{button("Reject exact action","reject",!approval)}
      {button("Apply approved grade","apply",!approval)}
      {approval&&<><h3>Approval: {approval.state}</h3><p>Expires: {new Date(approval.expires_at*1000).toISOString()}</p>
        <code>{approval.digest}</code><pre>{JSON.stringify(approval.action,null,2)}</pre></>}
      <p>This is fictional local instructor review, not independent technical approval.</p>
      {button("Read my scoped audit","audit")}{audit&&<details open><summary>Scoped audit records</summary><pre>{JSON.stringify(audit,null,2)}</pre></details>}
    </section>}
    {reports.map((r,i)=><section className="panel source" key={r.id}><h2>Evaluation: {r.candidate}</h2>
      <p>Automated gate: {r.automated_gate?"passed":"blocked"} · Critical failures: {r.critical_failures} · Pass: {(r.pass_fraction*100).toFixed(1)}%</p>
      <p>Dataset: {r.dataset_version}</p><code>{r.dataset_sha256}</code>
      <ol>{r.rows.map(row=><li key={row.id}><strong>{row.passed?"PASS":"FAIL"}: {row.id}</strong> · {row.category} · {row.critical?"critical":"structural"}
        {` · ${row.calls} calls · ${row.elapsed_ms.toFixed(1)} ms`}</li>)}</ol>
      <p>{r.qualification}</p><button onClick={()=>download(r,`evaluation-${i+1}.json`)}>Download retained evaluation</button></section>)}
    {gate&&<section className="panel"><h2>Release: {gate.status}</h2><p>{gate.reviewed_lessons} reviewed of {gate.introductory_lessons} introductory lessons; official leaf inventory incomplete.</p>
      <ul>{gate.pending_gates.map(s=><li key={s}>{s}</li>)}</ul></section>}
  </>;
}
