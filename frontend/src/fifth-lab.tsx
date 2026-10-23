import {useState} from "react";
import {api,message,post} from "./http";

export interface Chapter {number:number;title:string;goal:string;port:number}
interface Team {status:string;reason_code:string;calls:number;delegations:number;calls_uncertain:boolean;
  events:string[];results:unknown[];qualification:string}
interface Board {id:string;revision:number;misconception:string;
  contributions:Record<string,{evidence:{text:string;source_sha256:string}}> }
interface Created extends Board {token:string}
interface Selection {selected:string|null;eligible:string[];adr:string;qualification:string;
  rows:{case:string;policy:string;passed:boolean;elapsed_ms:number;
    output:{calls?:number;delegations?:number;reason_code:string};model_tokens:number;provider_cost_usd:number}[]}

export function ChapterFlow({number}:{number:number}){
  const steps:Record<number,string[]>={
    16:["Maya asks for a study pack","Supervisor narrows each task","Children enforce their own scope","Verify every returned part"],
    17:["Inspect a misconception","Read the current revision","Ask a scoped contributor","Commit once or show a conflict"],
    18:["Keep eight cases fixed","Run three actual policies","Retain adverse rows and costs","Choose the simplest eligible design"],
  };
  return <div className="learning-flow"><div className="learner-portrait">
    <svg viewBox="0 0 80 90" role="img" aria-label="Maya, our learner"><circle cx="40" cy="26" r="18" fill="#edc097"/>
      <path d="M12 85V65Q15 47 40 47Q65 47 68 65V85Z" fill="#176b61"/></svg><strong>Maya's next step</strong></div>
    <ol>{steps[number].map((x,i)=><li key={x}><span>{i+1}</span>{x}</li>)}</ol></div>;
}
function Approval({value,change}:{value:boolean;change:(x:boolean)=>void}){
  return <label className="approval"><input type="checkbox" checked={value} onChange={e=>change(e.target.checked)}/>
    Explicitly preview original author-draft lessons; independent review is pending.</label>;
}
function TeamLab(){
  const [preview,setPreview]=useState(false),[goal,setGoal]=useState("pack"),[fixture,setFixture]=useState("base");
  const [calls,setCalls]=useState(3),[result,setResult]=useState<Team|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState("");
  async function run(){
    setBusy(true);setError("");setResult(null);
    try{setResult(await api<Team>("/supervision/run",post({goal,fixture,max_calls:calls,allow_draft_preview:preview})));}
    catch(e){setError(message(e));}finally{setBusy(false);}
  }
  return <><section className="panel"><h2>One supervisor, three narrow children</h2>
    <p>Explanation reads one original lesson; practice reads its worked exercise; calculation performs pure IPv4 arithmetic.
      Each child independently enforces one permitted tool and the delegated resource.</p>
    <div className="controls">
      <label>Task<select aria-label="Supervised task" value={goal} onChange={e=>setGoal(e.target.value)}>
        {["pack","explanation","practice","calculation","unsupported"].map(x=><option key={x}>{x}</option>)}</select></label>
      <label>Call allowance<select aria-label="Team call allowance" value={calls} onChange={e=>setCalls(Number(e.target.value))}>
        {[3,2,1,0].map(x=><option key={x}>{x}</option>)}</select></label>
      <label>Delegation fixture<select aria-label="Delegation fixture" value={fixture} onChange={e=>setFixture(e.target.value)}>
        <option value="base">Correct child scope</option><option value="wrong-scope">Wrong child scope</option>
        <option value="second-wrong-scope">Wrong scope after one verified result</option></select></label></div>
    <Approval value={preview} change={setPreview}/><button disabled={busy} onClick={()=>void run()}>Delegate study task</button>
  </section>{error&&<p role="alert" className="error">{error}</p>}
    {result&&<section className="panel source" aria-live="polite"><h2>Supervision: {result.status}</h2>
      <p className="reason">{result.reason_code}</p><p>Confirmed tool calls: {result.calls} · Delegations: {result.delegations}</p>
      {result.calls_uncertain&&<p role="alert">A child transport/output failure makes total tool-call accounting uncertain.</p>}
      <ol className="stage-flow">{result.events.map((x,i)=><li key={i}>{x}</li>)}</ol>
      {result.results.map((x,i)=><details key={i}><summary>Verified child result {i+1}</summary><pre>{JSON.stringify(x,null,2)}</pre></details>)}
      <p>{result.qualification}</p></section>}</>;
}
function BoardLab(){
  const [preview,setPreview]=useState(false),[board,setBoard]=useState<Board|null>(null);
  const [token,setToken]=useState(""),[role,setRole]=useState("explanation"),[revision,setRevision]=useState(0);
  const [busy,setBusy]=useState(false),[error,setError]=useState("");
  async function run(kind:"create"|"read"|"contribute"){
    setBusy(true);setError("");
    try{
      if(kind==="create"){
        const created=await api<Created>("/boards",post({allow_draft_preview:preview}));
        const {token:capability,...value}=created;setToken(capability);setBoard(value);setRevision(value.revision);
      }else if(board){
        const value=await api<Board>(`/boards/${board.id}${kind==="contribute"?"/contributions":""}`,
          {...(kind==="contribute"?post({role,expected_revision:revision}):{}),
            headers:{"Content-Type":"application/json",Authorization:`Bearer ${token}`}});
        setBoard(value);setRevision(value.revision);
      }
    }catch(e){setError(message(e));}finally{setBusy(false);}
  }
  return <><section className="panel"><h2>A misconception, not a mastery score</h2>
    <p>Two specialists contribute exact original evidence to one VLAN misconception board.
      The server chooses each role's operation and field; clients cannot submit arbitrary explanation text.</p>
    <Approval value={preview} change={setPreview}/><button disabled={busy} onClick={()=>void run("create")}>Create misconception board</button>
    <p>The local board capability stays in this page's memory and is not shown in screenshots.
      Reloading loses access here, not the stored board. This is not learner login or a production retention policy.</p></section>
    {board&&<section className="panel source"><h2>Board revision: {board.revision}</h2>
      <p><strong>Misconception to challenge (incorrect):</strong> {board.misconception}</p>
      <p>A VLAN separates a Layer 2 broadcast domain; it does not encrypt traffic.
        Inspect the original explanation and worked practice below to verify the distinction.</p>
      <div className="controls"><label>Contributor<select aria-label="Board contributor" value={role} onChange={e=>setRole(e.target.value)}>
        <option value="explanation">Explanation specialist</option><option value="practice">Practice specialist</option></select></label>
        <label>Expected revision<input aria-label="Expected board revision" type="number" min={0} max={20}
          value={revision} onChange={e=>setRevision(Number(e.target.value))}/></label></div>
      <button disabled={busy} onClick={()=>void run("contribute")}>Contribute at expected revision</button>
      <button disabled={busy} onClick={()=>void run("read")}>Reload current board</button>
      <p>To reproduce a conflict, submit an older expected revision. Reload and explicitly retry; never silently overwrite.</p>
      {Object.entries(board.contributions).map(([name,value])=><article className="panel" key={name}>
        <h3>{name} contribution</h3><code>{value.evidence.source_sha256}</code>
        <details><summary>Inspect original source evidence</summary><pre>{value.evidence.text}</pre></details></article>)}
    </section>}{error&&<p role="alert" className="error">{error}</p>}</>;
}
function SelectionLab(){
  const [value,setValue]=useState<Selection|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState("");
  async function run(){
    setBusy(true);setError("");setValue(null);
    try{setValue(await api<Selection>("/patterns/compare",post({})));}
    catch(e){setError(message(e));}finally{setBusy(false);}
  }
  return <><section className="panel"><h2>Eight cases. Three policies. No hidden score.</h2>
    <p>Fixed conditionals, a dispatch-table router and the actual supervisor team receive identical
      task/source/output contracts and at most three tool calls. Policy order rotates per case.
      All adverse rows count. Latency is measured but is not the selection gate.</p>
    <button disabled={busy} onClick={()=>void run()}>{busy?"Measuring actual policies…":"Compare three patterns"}</button>
  </section>{error&&<p role="alert" className="error">{error}</p>}
    {value&&<section className="panel source" aria-live="polite"><h2>Selected pattern: {value.selected||"none eligible"}</h2>
      <p>Eligible: {value.eligible.join(", ")||"none"}</p>
      <p>On a small screen, scroll the table horizontally to inspect timing, calls and reason codes.</p>
      <div className="table-scroll" role="region" aria-label="Measured pattern comparison" tabIndex={0}>
        <table className="pattern-table"><thead><tr><th>Case</th><th>Policy</th><th>Contract</th><th>ms</th><th>Calls</th><th>Reason</th></tr></thead>
        <tbody>{value.rows.map(x=><tr key={x.case+x.policy}><td>{x.case}</td><td>{x.policy}</td>
          <td>{x.passed?"pass":"FAIL"}</td><td>{x.elapsed_ms}</td><td>{x.output.calls??"unknown"}</td><td>{x.output.reason_code}</td></tr>)}</tbody></table></div>
      <h3>Recorded decision</h3><p>{value.adr}</p><p>Model tokens: 0 · Provider cost: $0. Not total operating cost.</p>
      <p>{value.qualification}</p>
      <button onClick={()=>{
        const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:"application/json"}));
        const a=document.createElement("a");a.href=url;a.download="pattern-decision.json";a.click();URL.revokeObjectURL(url);
      }}>Download measured ADR and rows</button></section>}</>;
}
export function ChapterLab({chapter}:{chapter:Chapter}){
  return <><p className="eyebrow">Chapter {chapter.number} / practical experiment</p><h1>{chapter.title}</h1>
    <p className="lede">{chapter.goal}</p><ChapterFlow number={chapter.number}/>
    {chapter.number===16?<TeamLab/>:chapter.number===17?<BoardLab/>:<SelectionLab/>}</>;
}
