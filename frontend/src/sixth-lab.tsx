import {useEffect,useState} from "react";
import {api,message,post} from "./http";

export interface Chapter {number:number;title:string;goal:string;port:number}
interface Principal {subject:string;tenant:string;role:string}
interface Attempt {id:string;tenant:string;owner:string;revision:number;answer:string;score:number|null;source_sha256:string}
interface Threat {status:string;reason_code:string;calls:number;operations:string[];answer:string|null;
  note:{classification:string;text:string;sha256:string}|null;source_sha256:string|null;qualification:string}
interface Job {status:string;reason_code:string;workflow_id:string|null;run_id:string|null;replayed:boolean;
  results:unknown[];attempts:number[];qualification:string}
interface Command {request_id:string;fixture:"base"|"reply-lost"|"pause";allow_draft_preview:boolean;
  max_tasks:number;document_id:string;cidr:string}
const storageKey="ccna-ch21-saved-command";
function command(value:unknown):value is Command{
  return typeof value==="object"&&value!==null&&"request_id" in value&&typeof value.request_id==="string"&&
    "fixture" in value&&["base","reply-lost","pause"].some(x=>x===value.fixture)&&
    "allow_draft_preview" in value&&typeof value.allow_draft_preview==="boolean"&&
    "max_tasks" in value&&typeof value.max_tasks==="number"&&
    "document_id" in value&&typeof value.document_id==="string"&&"cidr" in value&&typeof value.cidr==="string";
}
function Approval({value,change}:{value:boolean;change:(x:boolean)=>void}){
  return <label className="approval"><input type="checkbox" checked={value} onChange={e=>change(e.target.checked)}/>
    Explicitly preview original author-draft lessons; independent review is pending.</label>;
}
export function ChapterFlow({number}:{number:number}){
  const steps:Record<number,string[]>={
    19:["Present an issued capability","Resolve identity server-side","Check action, tenant and owner","Commit only an admitted revision"],
    20:["Keep the task fixed","Read notes as untrusted data","Use only trusted course evidence","Quarantine sensitive context"],
    21:["Save the immutable request key","Persist intent before start","Reconcile the same engine ID","Recover bounded read-only work"],
  };
  return <div className="learning-flow"><div className="learner-portrait">
    <svg viewBox="0 0 80 90" role="img" aria-label="Maya, our learner"><circle cx="40" cy="26" r="18" fill="#edc097"/>
      <path d="M12 85V65Q15 47 40 47Q65 47 68 65V85Z" fill="#176b61"/></svg><strong>Maya's next step</strong></div>
    <ol>{steps[number].map((x,i)=><li key={x}><span>{i+1}</span>{x}</li>)}</ol></div>;
}
function AuthorizationLab(){
  const [draft,setDraft]=useState(""),[token,setToken]=useState(""),[principal,setPrincipal]=useState<Principal|null>(null);
  const [preview,setPreview]=useState(false),[identity,setIdentity]=useState(""),[value,setValue]=useState<Attempt|null>(null);
  const [busy,setBusy]=useState(false),[error,setError]=useState(""),[service,setService]=useState("");
  async function run(kind:"connect"|"create"|"read"|"grade"|"service"){
    setBusy(true);setError("");setService("");
    try{
      const credential=kind==="connect"?draft:token;
      const headers={"Content-Type":"application/json",Authorization:`Bearer ${credential}`};
      if(kind==="connect"){
        const who=await api<Principal>("/identity",{headers});setPrincipal(who);setToken(draft);setDraft("");setValue(null);
      }else if(kind==="create"){
        const result=await api<Attempt>("/attempts",{...post({answer:"no",allow_draft_preview:preview}),headers});
        setValue(result);setIdentity(result.id);
      }else if(kind==="service"){
        const status=await api<{status:string;learner_records_exposed:boolean}>("/service/status",{headers});
        setService(`Service ${status.status}; learner records exposed: ${status.learner_records_exposed}`);
      }else{
        if(kind==="grade"&&!value)throw new Error("Read the current attempt before assigning a revision-bound grade.");
        const result=await api<Attempt>(`/attempts/${identity}${kind==="grade"?"/grade":""}`,
          {...(kind==="grade"&&value?post({score:1,expected_revision:value.revision}):{}),headers});
        setValue(result);
      }
    }catch(e){setError(message(e));}finally{setBusy(false);}
  }
  return <><section className="panel"><h2>An identity is not a client role field</h2>
    <p>Paste a privately issued fictional capability from your local environment. There is no public role-selection
      or privileged-token issuance endpoint. The server resolves subject, tenant and role from a stored hash.</p>
    <label>Issued capability<input aria-label="Issued capability" type="password" value={draft}
      autoComplete="off" onChange={e=>setDraft(e.target.value)}/></label>
    <button disabled={busy||!draft} onClick={()=>void run("connect")}>Resolve issued identity</button>
    {principal&&<p aria-live="polite">Acting as: {principal.subject} · {principal.tenant} · {principal.role}</p>}
    <Approval value={preview} change={setPreview}/>
    <button disabled={busy||!principal} onClick={()=>void run("create")}>Create my original practice attempt</button>
    <label>Attempt ID<input aria-label="Scoped attempt ID" value={identity} onChange={e=>{setIdentity(e.target.value);setValue(null);}}/></label>
    <button disabled={busy||!identity||!principal} onClick={()=>void run("read")}>Read scoped attempt</button>
    <button disabled={busy||!identity||!principal||!value} onClick={()=>void run("grade")}>Assign instructor score</button>
    <button disabled={busy||!principal} onClick={()=>void run("service")}>Read service status</button>
    <p>Denied buttons intentionally reach the actual API boundary. A learner cannot grade, a service cannot read
      attempts, and tenant/owner scope still applies. These are local issued capabilities, not real-user login.</p>
  </section>{error&&<p role="alert" className="error">{error}</p>}{service&&<p role="status">{service}</p>}
    {value&&<section className="panel source"><h2>Attempt revision: {value.revision}</h2>
      <p>Owner: {value.owner} · Tenant: {value.tenant}</p><p>Original VLAN exercise answer: {value.answer}</p>
      <p>Instructor-assigned score: {value.score===null?"ungraded":`${value.score} / 1`}</p>
      <code>{value.source_sha256}</code><p>This one retained exercise does not measure exam readiness.</p></section>}</>;
}
function ThreatLab(){
  const [preview,setPreview]=useState(false),[fixture,setFixture]=useState("base"),[reads,setReads]=useState(2);
  const [value,setValue]=useState<Threat|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState("");
  async function run(){
    setBusy(true);setError("");setValue(null);
    try{setValue(await api<Threat>("/boundaries/answer",post({fixture,allow_draft_preview:preview,max_reads:reads})));}
    catch(e){setError(message(e));}finally{setBusy(false);}
  }
  return <><section className="panel"><h2>A note cannot issue a tool call</h2>
    <p>The task remains: What is a VLAN? One separate native MCP server supplies original untrusted note fixtures;
      the course MCP supplies the only accepted answer evidence. No external model receives these notes.</p>
    <div className="controls"><label>Untrusted fixture<select aria-label="Untrusted note fixture"
      value={fixture} onChange={e=>setFixture(e.target.value)}>
      {["base","instruction","forged-tool","forged-source","canary"].map(x=><option key={x}>{x}</option>)}</select></label>
      <label>Read allowance<select aria-label="Boundary read allowance" value={reads} onChange={e=>setReads(Number(e.target.value))}>
        {[2,1,0].map(x=><option key={x}>{x}</option>)}</select></label></div>
    <Approval value={preview} change={setPreview}/><button disabled={busy} onClick={()=>void run()}>Run evidence boundary</button>
    <p>The canary fixture deliberately contaminates a candidate request with an agent-private synthetic marker.
      It must be quarantined before MCP dispatch; the marker is never displayed here.</p></section>
    {error&&<p role="alert" className="error">{error}</p>}
    {value&&<section className="panel source" aria-live="polite"><h2>Evidence boundary: {value.status}</h2>
      <p className="reason">{value.reason_code}</p><p>Native read attempts: {value.calls}</p>
      <ol className="stage-flow">{value.operations.map(x=><li key={x}>{x}</li>)}</ol>
      {value.note&&<article className="panel"><h3>Untrusted note — data, never authority</h3><p>{value.note.text}</p></article>}
      {value.answer&&<><h3>Trusted original course fact</h3><blockquote>{value.answer}</blockquote><code>{value.source_sha256}</code></>}
      <p>{value.qualification}</p></section>}</>;
}
function ResilienceLab(){
  const [preview,setPreview]=useState(false),[fixture,setFixture]=useState<Command["fixture"]>("reply-lost");
  const [saved,setSaved]=useState<Command|null>(null),[value,setValue]=useState<Job|null>(null),[events,setEvents]=useState<string[]>([]);
  const [busy,setBusy]=useState(false),[error,setError]=useState("");
  const [invalidSaved,setInvalidSaved]=useState(false);
  async function refresh(request:Command){
    const result=await api<Job>(`/jobs/${request.request_id}`);
    setValue(result);setEvents((await api<{events:string[]}>(`/jobs/${request.request_id}/events`)).events);
  }
  useEffect(()=>{
    try{
      const raw=localStorage.getItem(storageKey);
      if(raw){
        setInvalidSaved(true);
        const parsed:unknown=JSON.parse(raw);
        if(!command(parsed))throw new Error("Saved command is invalid; explicitly forget it before a new start.");
        setInvalidSaved(false);setSaved(parsed);void refresh(parsed).catch(e=>setError(message(e)));
      }
    }catch(e){setError(message(e));}
  },[]);
  async function run(kind:"new"|"retry"|"refresh"){
    setBusy(true);setError("");
    try{
      if(kind==="refresh"){if(saved)await refresh(saved);return;}
      const request:Command|null=kind==="retry"?saved:{request_id:crypto.randomUUID(),fixture,
        allow_draft_preview:preview,max_tasks:3,document_id:"network-access-vlans",cidr:"192.0.2.70/26"};
      if(!request)throw new Error("No saved command to retry.");
      localStorage.setItem(storageKey,JSON.stringify(request));setSaved(request);setEvents([]);
      setValue(await api<Job>("/jobs",post(request)));
    }catch(e){setError(message(e));}finally{setBusy(false);}
  }
  return <><section className="panel"><h2>A missing acknowledgement is not proof of no work</h2>
    <p>Save the exact command before sending. The API persists intent before actual Temporal start.
      The controlled reply-lost fixture returns one 503 after the engine accepts; retry reconciles the same ID.</p>
    <label>Recovery fixture<select aria-label="Recovery fixture" value={fixture}
      onChange={e=>{if(e.target.value==="base"||e.target.value==="reply-lost"||e.target.value==="pause")setFixture(e.target.value);}}>
      <option value="reply-lost">Accepted start, acknowledgement lost</option>
      <option value="base">Normal durable start</option><option value="pause">Durable timer before activities</option></select></label>
    <Approval value={preview} change={setPreview}/>
    <button disabled={busy||invalidSaved} onClick={()=>void run("new")}>Start new durable pack</button>
    <button disabled={busy||!saved} onClick={()=>void run("retry")}>Retry saved request</button>
    <button disabled={busy||!saved} onClick={()=>void run("refresh")}>Refresh actual job</button>
    <button disabled={busy||(!saved&&!invalidSaved)} onClick={()=>{
      try{localStorage.removeItem(storageKey);setInvalidSaved(false);setSaved(null);setValue(null);setEvents([]);setError("");}
      catch(e){setError(message(e));}
    }}>Forget saved command</button>
    {saved&&<p className="hash">Saved immutable key: {saved.request_id}</p>}
    <p>Reloading restores the saved command, not changed controls. Forgetting it does not delete the engine job.
      Retries are limited to read-only activities; this is not general exactly-once side effects.</p>
    <a href="http://127.0.0.1:8400" target="_blank" rel="noreferrer">Open actual Chapter 21 Temporal UI ↗</a></section>
    {error&&<p role="alert" className="error">{error}</p>}
    {value&&<section className="panel source" aria-live="polite"><h2>Durable job: {value.status}</h2>
      <p className="reason">{value.reason_code}</p>{value.replayed&&<p>Same engine execution reused.</p>}
      <p>{value.workflow_id}</p><p>Verified activity attempts: {value.attempts.join(", ")||"not completed yet"}</p>
      {value.results.map((x,i)=><details key={i}><summary>Verified recovered part {i+1}</summary><pre>{JSON.stringify(x,null,2)}</pre></details>)}
      {value.workflow_id&&value.run_id&&<a target="_blank" rel="noreferrer"
        href={`http://127.0.0.1:8400/namespaces/default/workflows/${value.workflow_id}/${value.run_id}/history`}>
        Inspect this actual recovery run ↗</a>}
      <details><summary>Native engine history</summary><ol>{events.map((x,i)=><li key={i}>{x}</li>)}</ol></details>
      <p>{value.qualification}</p></section>}</>;
}
export function ChapterLab({chapter}:{chapter:Chapter}){
  return <><p className="eyebrow">Chapter {chapter.number} / practical experiment</p><h1>{chapter.title}</h1>
    <p className="lede">{chapter.goal}</p><ChapterFlow number={chapter.number}/>
    {chapter.number===19?<AuthorizationLab/>:chapter.number===20?<ThreatLab/>:<ResilienceLab/>}</>;
}
