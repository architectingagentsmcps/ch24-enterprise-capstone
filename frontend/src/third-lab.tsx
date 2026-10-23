import {useEffect, useState} from "react";
import type {ReactNode} from "react";
import {api, message, post} from "./http";

export interface Chapter {number: number; title: string; goal: string; port: number}
interface Result {status: string; reason_code: string}
interface Invocation extends Result {dispatched: number; trace: string[]; result: unknown}
interface Resource extends Result {server: string; uri: string | null; discovered: string[];
  payload: unknown; trace: string[]}
interface Context extends Result {stages: string[]; used_bytes: number; max_bytes: number;
  packet_json: string | null; qualification: string}
interface Descriptor {name: string; purpose: string; input_schema: Record<string, unknown>; authority: string}
interface Objective {key: string; document_id: string; title: string}

function useAction<T>() {
  const [result,setResult]=useState<T|null>(null),[error,setError]=useState(""),[busy,setBusy]=useState(false);
  async function run(path: string, body: unknown) {
    setError("");setResult(null);setBusy(true);
    try {setResult(await api<T>(path,post(body)));}
    catch(e){setError(message(e));}
    finally{setBusy(false);}
  }
  return {result,error,busy,run};
}

export function ChapterFlow({number}: {number: number}) {
  const stages: Record<number,string[]> = {
    10:["Discover the typed catalog","Validate and admit","Call the actual MCP tool","Verify the result"],
    11:["Discover native resources","Check service capability","Read the selected resource","Validate original data"],
    12:["Choose an exact objective","Check the source boundary","Count canonical UTF-8 bytes","Emit data, not instructions"],
  };
  return <div className="learning-flow" aria-label="Maya's chapter learning path">
    <div className="learner-portrait"><svg viewBox="0 0 80 90" role="img" aria-label="Maya, our learner">
      <circle cx="40" cy="26" r="18" fill="#edc097"/><path d="M12 85V65Q15 47 40 47Q65 47 68 65V85Z" fill="#176b61"/>
    </svg><strong>Maya's next step</strong></div>
    <ol>{stages[number].map((stage,i)=><li key={stage}><span>{i+1}</span>{stage}</li>)}</ol>
  </div>;
}

function Outcome({title,result,children}: {title: string; result: Result; children: ReactNode}) {
  return <section className="panel source" aria-live="polite">
    <h2>{title}: {result.status}</h2><p className="reason">{result.reason_code}</p>{children}
  </section>;
}

function RegistryLab(){
  const [tools,setTools]=useState<Descriptor[]>([]),[loadError,setLoadError]=useState("");
  const [name,setName]=useState("calculate_ipv4"),[cidr,setCidr]=useState("192.0.2.70/26");
  const [document,setDocument]=useState("network-access-vlans"),[calls,setCalls]=useState(1);
  const [fixture,setFixture]=useState("base");
  const action=useAction<Invocation>();
  useEffect(()=>{void api<{tools:Descriptor[]}>("/registry").then(x=>setTools(x.tools))
    .catch(e=>setLoadError(message(e)));},[]);
  function run(){
    const args: Record<string,unknown>=name==="calculate_ipv4"?{cidr}:name==="read_progress"?{}:{document_id:document};
    if(fixture==="extra-argument")args.authorized=true;
    void action.run("/registry/invoke",{name:fixture==="unknown-tool"?"undeclared_tool":name,
      arguments:args,max_calls:calls});
  }
  return <>
    {(loadError||action.error)&&<p className="error" role="alert">{loadError||action.error}</p>}
    <section className="panel"><h2>A catalog is a map, not a permission slip</h2>
      <p>Four actual read-only or pure-computation capabilities. Progress counts saved local experiments, not mastery.</p>
      <div className="cards">{tools.map(tool=><article className="source" key={tool.name}>
        <h3>{tool.name}</h3><p>{tool.purpose}</p><p>{tool.authority}</p>
        <details><summary>Inspect input schema</summary><pre>{JSON.stringify(tool.input_schema,null,2)}</pre></details>
      </article>)}</div></section>
    <section className="panel"><div className="controls">
      <label>Capability<select aria-label="Capability" value={name} onChange={e=>setName(e.target.value)}>
        {tools.map(tool=><option key={tool.name}>{tool.name}</option>)}</select></label>
      {name==="calculate_ipv4"?<label>IPv4 CIDR<input value={cidr} onChange={e=>setCidr(e.target.value)}/></label>:
        name!=="read_progress"&&<label>Lesson ID<input value={document} onChange={e=>setDocument(e.target.value)}/></label>}
      <label>Call allowance<select aria-label="Call allowance" value={calls} onChange={e=>setCalls(Number(e.target.value))}>
        <option value={1}>1 call</option><option value={0}>0 calls</option></select></label>
      <label>Admission fixture<select aria-label="Admission fixture" value={fixture} onChange={e=>setFixture(e.target.value)}>
        <option value="base">Valid request</option><option value="extra-argument">Undeclared argument</option>
        <option value="unknown-tool">Unknown tool</option></select></label>
      <button disabled={action.busy||tools.length!==4} onClick={run}>Discover and invoke</button>
    </div></section>
    {action.result&&<Outcome title="Invocation" result={action.result}>
      <p>MCP calls dispatched: {action.result.dispatched}</p>
      <ol className="stage-flow">{action.result.trace.map(x=><li key={x}>{x}</li>)}</ol>
      {action.result.result!==null&&<pre>{JSON.stringify(action.result.result,null,2)}</pre>}
    </Outcome>}
  </>;
}

function ProtocolLab(){
  const [server,setServer]=useState("quiz"),[fixture,setFixture]=useState("base");
  const action=useAction<Resource>();
  return <>
    <section className="panel"><h2>Separate servers, visible boundaries</h2>
      <div className="server-cards"><article><h3>Course MCP · 8002</h3>
        <p>Public original draft catalog on the private Compose network.</p><code>ccna://course/catalog</code></article>
        <article><h3>Practice MCP · 8003</h3><p>Separate module/container; service bearer plus quiz:read scope.</p>
          <code>ccna://quiz/practice</code></article></div>
      <p>Neither port is published to the host. The API forwards the service capability; the UI never sees it.
        This is not production learner authentication. Original worked practice includes its answer rationales.</p>
    </section>
    <section className="panel"><div className="controls">
      <label>Resource server<select aria-label="Resource server" value={server} onChange={e=>{setServer(e.target.value);setFixture("base");}}>
        <option value="quiz">Practice MCP</option><option value="course">Course MCP</option></select></label>
      <label>Protocol fixture<select aria-label="Protocol fixture" value={fixture} onChange={e=>setFixture(e.target.value)}>
        <option value="base">Valid resource</option><option value="forbidden">Denied service scope</option>
        <option value="malformed">Malformed response</option><option value="timeout">Actual slow read</option></select></label>
      <button disabled={action.busy} onClick={()=>void action.run("/mcp/inspect",{server,fixture})}>
        Discover and read resource</button></div></section>
    {action.error&&<p role="alert" className="error">{action.error}</p>}
    {action.result&&<Outcome title="Resource" result={action.result}>
      <p>{action.result.server} · {action.result.uri||"No verified resource emitted"}</p>
      <ol className="stage-flow">{action.result.trace.map(x=><li key={x}>{x}</li>)}</ol>
      <details><summary>Actually discovered URIs</summary><ul>{action.result.discovered.map(x=><li key={x}>{x}</li>)}</ul></details>
      {action.result.payload!==null&&<pre>{JSON.stringify(action.result.payload,null,2)}</pre>}
    </Outcome>}
  </>;
}

function ContextLab(){
  const [objectives,setObjectives]=useState<Objective[]>([]),[loadError,setLoadError]=useState("");
  const [key,setKey]=useState("200-301:v1.1:2.1"),[preview,setPreview]=useState(false);
  const [bytes,setBytes]=useState(4096),[fixture,setFixture]=useState("base");
  const action=useAction<Context>();
  useEffect(()=>{void api<{objectives:Objective[]}>("/context/objectives").then(x=>setObjectives(x.objectives))
    .catch(e=>setLoadError(message(e)));},[]);
  return <>
    <section className="panel"><h2>One objective. One inspectable evidence packet.</h2>
      <p>Source data never becomes instructions. This lab checks exact versions, current source bytes,
        and retained contradiction/instruction fixtures—not arbitrary semantic attacks.</p>
      <div className="controls">
        <label>Versioned objective<select aria-label="Versioned objective" value={key} onChange={e=>setKey(e.target.value)}>
          {objectives.map(x=><option key={x.key} value={x.key}>{x.key} · {x.title}</option>)}</select></label>
        <label>Packet byte allowance<select aria-label="Packet byte allowance" value={bytes} onChange={e=>setBytes(Number(e.target.value))}>
          {[128,4096,8192].map(n=><option key={n} value={n}>{n} UTF-8 bytes</option>)}</select></label>
        <label>Source fixture<select aria-label="Source fixture" value={fixture} onChange={e=>setFixture(e.target.value)}>
          <option value="base">Current source</option><option value="mixed-version">Mixed exam version</option>
          <option value="stale">Stale source hash</option><option value="contradictory">Contradictory retained claim</option>
          <option value="instruction">Instruction-bearing fixture</option></select></label>
      </div>
      <label className="check"><input type="checkbox" checked={preview} onChange={e=>setPreview(e.target.checked)}/>
        Explicitly preview original author-draft evidence; not independently approved material.</label>
      <button disabled={action.busy||objectives.length===0} onClick={()=>void action.run("/context/assemble",
        {objective_key:key,allow_draft_preview:preview,max_bytes:bytes,fixture})}>Assemble evidence packet</button>
    </section>
    {(loadError||action.error)&&<p className="error" role="alert">{loadError||action.error}</p>}
    {action.result&&<Outcome title="Context" result={action.result}>
      <p>{action.result.used_bytes} / {action.result.max_bytes} UTF-8 bytes</p>
      <ol className="stage-flow">{action.result.stages.map(x=><li key={x}>{x}</li>)}</ol>
      <p>{action.result.qualification}</p>
      {action.result.packet_json?<><h3>Exact serialized packet</h3><pre>{action.result.packet_json}</pre></>:
        <p>No partial or rejected source packet emitted.</p>}
    </Outcome>}
  </>;
}

export function ChapterLab({chapter}:{chapter:Chapter}){
  return <><span className="eyebrow">Chapter {chapter.number} / practical experiment</span>
    <h1>{chapter.title}</h1><p className="lede">{chapter.goal}</p><ChapterFlow number={chapter.number}/>
    {chapter.number===10?<RegistryLab/>:chapter.number===11?<ProtocolLab/>:<ContextLab/>}</>;
}
