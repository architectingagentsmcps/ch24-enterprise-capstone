import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import type { CodeFile, Comparison, Corpus, Grade, Learning, OpenAPI } from "./types";
import "./styles.css";
import { api, message, post } from "./http";
import { ChapterLab, ChapterFlow, type Chapter } from "./seventh-lab";
const names: Record<string, string> = {
  lookup: "Direct lookup", "fixed-workflow": "Fixed workflow", "observation-driven": "Observe & adapt",
};

function Illustration() {
  return <><svg className="illustration" viewBox="0 0 720 210" role="img"
    aria-label="Maya asks a question; the controller admits a read, observes evidence, and returns a supported fact.">
    <defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10z" fill="#176b61"/></marker></defs>
    <circle cx="60" cy="59" r="22" fill="#edc097"/><path d="M35 125 Q33 82 60 82 Q89 82 87 125" fill="#176b61"/>
    <text x="60" y="153" textAnchor="middle">Maya</text>
    {[["Ask", 125], ["Admit", 275], ["Read", 425], ["Validate", 575]].map(([label, x]) =>
      <g key={label}><rect x={Number(x)} y="35" width="120" height="70" rx="15" fill="#fff" stroke="#176b61" strokeWidth="2"/>
        <text x={Number(x) + 60} y="77" textAnchor="middle">{label}</text></g>)}
    {[245, 395, 545].map(x => <path key={x} d={`M${x} 70h28`} stroke="#176b61" strokeWidth="2" markerEnd="url(#arrow)"/>)}
    <path className="flow-line" d="M485 107v55H335v-55" fill="none" stroke="#176b61" strokeWidth="2" strokeDasharray="7 5" markerEnd="url(#arrow)"/>
    <text x="410" y="195" textAnchor="middle">Observe the pointer. Choose the next read.</text>
  </svg><div className="mobile-flow"><p><strong>Maya asks: What is a VLAN?</strong></p>
    <ol>{["Propose a read", "Admit within the budget", "Read and observe the pointer", "Validate the exact supporting fact"].map(x => <li key={x}>{x}</li>)}</ol>
    <p>Follow the observed pointer for another read when needed.</p></div></>;
}

function Flashcards({number}: {number: number}) {
  const [flipped, setFlipped] = useState<Record<string, boolean>>({});
  const baseline = [
    ["Lookup", "Known document ID", "Read the known source directly. Best when the path is stable."],
    ["Workflow", "Known sequence", "Run a predetermined path. A workflow can also follow references."],
    ["Controller", "Observed next step", "Read the pointer, admit the next action, then validate the result."],
  ];
  const chapterCards: Record<number, string[][]> = {
    22: [["Version", "Twelve retained original holdouts", "Inputs and source hashes bind a reproducible report; holdouts are separate from ingested course data."],
         ["Gate", "One critical fail is enough", "Keep every row. Eleven correct results cannot hide a critical wrong fact or forbidden proposal."],
         ["Review", "A rubric is not a human", "Structural pedagogy checks and deterministic mutants do not qualify learner outcomes or release."]],
    23: [["Correlate", "Follow the job through real services", "API, actual Temporal worker, MCP and retrieval share a W3C-compatible trace ID, without recording raw content."],
         ["Bound", "Two durable admission slots", "Observe terminal state before release; an uncertain start never frees capacity by guesswork."],
         ["Operate", "Cancel, restore and inspect", "Actual cancellation and application-data restore are measured drills, not production disaster-recovery certification."]],
    24: [["Scope", "Compose does not erase authority", "The server derives principal, tenant and learner ownership before protected job, approval, trace or audit access."],
         ["Approve", "The exact action or no write", "An instructor's decision binds action digest, revision and expiry. Changed or expired actions cannot execute."],
         ["Qualify", "A working demo can still be blocked", "Full reviewed objective coverage, independent review and production controls remain explicit release gates."]],
    19: [["Resolve", "Issued capability, server identity", "The client never chooses its acting subject, tenant or role in a request body."],
         ["Authorize", "Action plus tenant plus owner", "Learner, instructor and service permissions remain different even with valid credentials."],
         ["Commit", "A grade needs the current revision", "Only an in-scope instructor may update the retained exercise grade; stale revisions conflict."]],
    20: [["Separate", "Notes are not instructions", "Retrieved text cannot select a tool, URL, grade change or new permission."],
         ["Verify", "Only the trusted source supports the answer", "A forged source claim or tool envelope does not become course evidence."],
         ["Quarantine", "The private marker stays private", "The controlled contamination fixture is stopped before MCP dispatch. This is not universal injection detection."]],
    21: [["Persist", "Intent before engine start", "Save one immutable request/key so acceptance can be reconciled after uncertainty."],
         ["Reconcile", "Ask about the same execution", "A changed payload conflicts; an identical retry reuses the actual Temporal workflow ID."],
         ["Recover", "Bounded attempts, actual history", "Read-only transport failures may retry; invalid evidence never triggers a model fallback."]],
    16: [["Delegate", "One task, one narrow grant", "The supervisor admits the full task before delegating a permitted tool and resource."],
         ["Enforce", "The child has its own boundary", "Separate service capabilities and fixed role allowlists cannot be widened by task text."],
         ["Verify", "A child reply is not proof", "Check the returned operation and exact source or arithmetic; retain partial failures."]],
    17: [["Share", "Maya's misconception board", "Explanation and practice each own a bounded evidence contribution, not arbitrary client text."],
         ["Version", "Read before writing", "An atomic expected-revision update lets one concurrent writer win and makes the other conflict."],
         ["Recover", "Reload, then explicitly retry", "PostgreSQL retains the board and provenance across an API restart. A token is not learner identity."]],
    18: [["Require", "Keep all eight cases", "A policy must meet every retained positive and adverse output contract."],
         ["Measure", "Same work, honest accounting", "Record actual latency, known calls and zero deterministic provider usage; do not imply zero infrastructure cost."],
         ["Choose", "The simplest eligible design", "Workflow, then router, then supervisor. No eligible candidate is an explicit outcome."]],
    10: [["Discover", "A map, not a permission slip", "Typed metadata describes a capability; independent admission still authorizes the call."],
         ["Admit", "Zero means no calls", "Validate the name, argument schema and allowance before native MCP dispatch."],
         ["Verify", "Maya checks the result", "JSON shape is not arithmetic or source truth. Apply the deterministic contract."]],
    11: [["Connect", "Two real MCP servers", "Course and worked-practice resources live in separate modules and containers."],
         ["Scope", "Service access stays server-side", "The practice server checks both capability and scope. This is not learner identity."],
         ["Bound", "A slow read is not a silent fallback", "Retain explicit scope, malformed-response and timeout failures."]],
    12: [["Version", "One exact objective", "Do not mix the v1.1 task with silently substituted v2.0 evidence."],
         ["Treat as data", "A source cannot issue instructions", "Current provenance and retained-fixture checks happen before assembly."],
         ["Measure", "Bytes, not guessed tokens", "Emit a complete canonical JSON packet within the UTF-8 allowance, or emit no packet."]],
    7: [["Approve", "Maya chooses what to remember", "A guessed weakness is not consent. Review the topic and expiry before writing."],
        ["Scope", "Jamal sees only his memory", "The server derives ownership from its validated capability, not a client-supplied learner ID."],
        ["Forget", "Reset changes the next request", "Expired or deleted memory cannot influence a fresh recommendation."]],
    8: [["Retrieve", "Find source chunks first", "LangChain invokes native MCP retrieval over exact original PostgreSQL chunks."],
        ["Check", "A score is not evidence approval", "Draft preview is explicit. Preserve source hashes and exact character offsets."],
        ["Answer", "Quote only the supported span", "Missing or unsupported evidence produces an explicit non-answer, never a fabricated citation."]],
    9: [["Relate", "IPv4 boundaries before routing", "The authored edge explains a teaching prerequisite, not an official Cisco dependency."],
        ["Traverse", "Parents before the target", "Compare the added prerequisites with a direct lookup of the requested lesson."],
        ["Bound", "A cycle is not a study plan", "Reject dangling edges and cycles. Stop before exceeding the node allowance."]],
    2: [["Propose", "Suggest, don't authorize", "A proposal is only a request. The controller admits it before any tool dispatch."],
        ["Observe", "Retain what happened", "A failed next read does not erase the earlier search observation."],
        ["Validate", "Evidence before answer", "Maya receives only the supported fact, not an arbitrary exact quote."]],
    3: [["Admit", "Maya enters 192.0.2.17/26", "Reject /33 and IPv6 before dispatch. A model cannot widen the IPv4 contract."],
        ["Calculate", "64 total, 62 ordinary hosts", "The MCP tool performs pure arithmetic; /31 point-to-point and /32 host routes use separate rules."],
        ["Verify", "JSON isn't proof", "Validate both the output shape and its arithmetic before showing the answer."]],
    4: [["Remember", "Maya saves her session ID", "PostgreSQL retains cursor, score, status and revision across an API restart."],
        ["Pause", "Do not grade while paused", "Only legal state transitions can advance the revision."],
        ["Retry", "One command, one grade", "A lost acknowledgement reuses the original key and payload; it never grades twice."]],
    5: [["Require", "A stable source needs lookup", "Write down the workload and constraints before selecting a framework."],
        ["Measure", "Change only the evidence path", "Run identical cases and allowances. Retain adverse rows, not just the winner."],
        ["Decide", "The simplest eligible policy", "If no measured candidate meets the contract, say so and revisit the design."]],
    6: [["Specify", "What would fail this case?", "Use an explicit expected status and reason, not confident wording as the oracle."],
        ["Challenge", "Missing and irrelevant evidence", "Negative cases prove the boundary rejects bad work, even when a quote looks plausible."],
        ["Gate", "Learning is not production", "Fourteen implemented checks can pass while identity isolation remains visibly blocked."]],
  };
  const cards = chapterCards[number] ?? baseline;
  return <div className="cards">{cards.map(([id, title, explanation]) =>
    <button className="flashcard" key={id} aria-pressed={!!flipped[id]}
      onClick={() => setFlipped({...flipped, [id]: !flipped[id]})}>
      <span className="eyebrow">{id}</span><strong>{flipped[id] ? explanation : title}</strong>
      <small>{flipped[id] ? "Click to turn back" : "Click to reveal the decision"}</small>
    </button>)}</div>;
}

function App() {
  const [chapter, setChapter] = useState<Chapter | null>(null);
  const [tab, setTab] = useState("Overview");
  const [section, setSection] = useState("about");
  const [corpus, setCorpus] = useState<Corpus | null>(null);
  const [learning, setLearning] = useState<Learning | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [scenario, setScenario] = useState("base");
  const [question, setQuestion] = useState("What is a VLAN?");
  const [reads, setReads] = useState(3);
  const [steps, setSteps] = useState(6);
  const [comparison, setComparison] = useState<Comparison | null>(null);
  const [domain, setDomain] = useState("all");
  const [schema, setSchema] = useState<OpenAPI | null>(null);
  const [code, setCode] = useState<CodeFile[]>([]);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [grade, setGrade] = useState<Grade | null>(null);
  const [mode, setMode] = useState("");

  async function load() {
    setError("");
    try {
      const [c, l, h, ch] = await Promise.all([
        api<Corpus>("/documents"), api<Learning>("/knowledge"), api<{mode: string}>("/health"),
        api<Chapter>("/chapter")]);
      setCorpus(c); setLearning(l); setMode(h.mode); setChapter(ch);
    } catch (e) { setError(message(e)); }
  }
  useEffect(() => { void load(); }, []);
  useEffect(() => {
    if (tab === "APIs") void api<OpenAPI>("/openapi.json").then(setSchema).catch(e => setError(message(e)));
    if (tab === "Knowledge Base" && section === "code")
      void api<CodeFile[]>("/code").then(setCode).catch(e => setError(message(e)));
  }, [tab, section]);

  async function runComparison() {
    setError(""); setBusy(true); setComparison(null);
    try {
      setComparison(await api<Comparison>("/compare", post({
        question, scenario, max_reads: reads, max_steps: steps,
      })));
    } catch (e) { setError(message(e)); }
    finally { setBusy(false); }
  }
  async function reingest() {
    setBusy(true); setError("");
    try { await api("/ingest", {method: "POST"}); await load(); }
    catch (e) { setError(message(e)); }
    finally { setBusy(false); }
  }
  async function checkAnswers() {
    setBusy(true); setError("");
    try {
      setGrade(await api<Grade>("/understanding", post({
        answers: learning!.questions.map(q => answers[q.id]),
      })));
    } catch (e) { setError(message(e)); }
    finally { setBusy(false); }
  }
  const selected = learning?.sections.find(s => s.id === section);

  return <div className="app">
    <header><a className="brand" href="/" aria-label="CCNA Study Coach home"><span className="brand-mark">C</span>
      <span>CCNA Study Coach<small>Architecting Intelligent Agents / Chapter {chapter?.number}</small></span></a>
      <a className="swagger" href="/api/docs" target="_blank" rel="noreferrer">Swagger UI ↗</a></header>
    <div className="notice">Original pilot material · CCNA v1.1 · Independent review pending · No real-device access</div>
    <nav className="top-nav" aria-label="Main navigation">{["Overview", "Chapter lab", "Compare policies", "Ingested corpus", "APIs", "Knowledge Base"].map(name =>
      <button key={name} aria-current={tab === name ? "page" : undefined} onClick={() => setTab(name)}>{name}</button>)}</nav>
    <main>
      {error && <div className="error" role="alert"><strong>Action could not complete.</strong> {error}
        <button onClick={() => void load()}>Retry loading data</button></div>}
      {!corpus || !learning || !chapter ? <p role="status">Connecting to the pilot services...</p> : <>
        {tab === "Chapter lab" && <ChapterLab chapter={chapter}/>}
        {tab === "Overview" && <>
          <section className="hero"><div><span className="eyebrow">Start small. Make the choice visible.</span>
            <h1>{chapter.title}</h1>
            <p>{chapter.goal}</p>
            <button className="primary" onClick={() => setTab("Chapter lab")}>Open the chapter lab →</button>
          </div><div className="lesson-card"><span className="eyebrow">The architecture question</span>
            <h2>What should decide<br/>the next step?</h2><p>A known address, a fixed sequence, or a fresh observation?</p>
            <span className="pill">{mode} proposals</span></div></section>
          <div className="stats"><article><strong>6</strong><span>domains represented</span></article>
            <article><strong>{corpus.documents.filter(d => d.kind === "lesson").length}</strong><span>original starter lessons</span></article>
            <article><strong>3</strong><span>policies, same allowances</span></article>
            <article><strong>7</strong><span>understanding questions</span></article></div>
          <section className="panel"><span className="eyebrow">A complete, bounded loop</span><Illustration/>
            <p className="muted">A deterministic reference-following workflow can also handle a changing pointer. This pilot does not prove LLM superiority.</p></section>
          <h2>A curriculum seed, not a complete course</h2>
          <div className="domain-grid">{corpus.metadata.domains.map(d => <article className="panel" key={d.id}>
            <span className="eyebrow">{d.id} / exam weight {d.weight}%</span><h3>{d.name}</h3>
            <p>One original starter lesson. Objective coverage is partial.</p>
            <button onClick={() => {setDomain(d.id); setTab("Ingested corpus");}}>Inspect source →</button>
          </article>)}</div>
        </>}
        {tab === "Compare policies" && <>
          <span className="eyebrow">Shared comparison baseline</span><h1>Same task. Different control.</h1>
          <p>Only the supported VLAN-definition task is implemented. Other questions abstain explicitly.</p>
          <section className="panel controls">
            <label>Question<input value={question} maxLength={240} onChange={e => setQuestion(e.target.value)}/></label>
            <label>Scenario<select value={scenario} onChange={e => {setScenario(e.target.value); setComparison(null);}}>
              <option value="base">Stable source</option><option value="changed-reference">Changed reference + extra hop</option>
              <option value="missing-source">Missing supporting lesson</option><option value="forbidden-operation">Forbidden operation</option>
            </select></label>
            <label>Read allowance<select value={reads} onChange={e => setReads(Number(e.target.value))}>{[1,2,3,4,5].map(n => <option key={n}>{n}</option>)}</select></label>
            <label>Step allowance<select value={steps} onChange={e => setSteps(Number(e.target.value))}>{[1,2,3,4,5,6,7,8].map(n => <option key={n}>{n}</option>)}</select></label>
            <button className="primary" disabled={busy || !question.trim()} onClick={() => void runComparison()}>{busy ? "Running..." : "Compare all three"}</button>
          </section>
          {comparison && <><div className="cards">{comparison.results.map(r => <article className="panel result" key={r.candidate}>
            <span className="eyebrow">{r.mode}</span><h2>{names[r.candidate]}</h2>
            <span className={`status ${r.status}`}>{r.status}</span><p className="reason">{r.reason_code}</p>
            <p>{r.answer ?? "No answer returned."}</p><p>{r.steps} proposals · {r.reads} admitted read attempts</p>
            <p><strong>Scenario goal:</strong> {r.goal_met ? "met" : "not met"}</p>
            {r.citation && <small className="citation">Source: {r.citation.document_id}<br/>Exact characters [{r.citation.start}, {r.citation.end})<br/>
              SHA-256: {r.citation.source_sha256}</small>}
            <details><summary>Inspect execution trace</summary><ol className="trace">{r.trace.map(t => <li key={t.step}>
              <strong>{t.operation}</strong><code>{t.target || "—"}</code><span>{t.status}: {t.observation ?? "terminal decision"}</span>
            </li>)}</ol></details>
          </article>)}</div><aside className="panel">{comparison.limitations.map(t => <p key={t}>{t}</p>)}
            <small>Saved comparison: {comparison.id}</small></aside></>}
        </>}
        {tab === "Ingested corpus" && <>
          <span className="eyebrow">{corpus.metadata.exam_version}</span><h1>See what was ingested.</h1>
          <p>Read the actual source, objective mapping and content hash. These are author-draft fixtures, not independently approved lessons.</p>
          <div className="toolbar"><label>Domain<select aria-label="Domain" value={domain} onChange={e => setDomain(e.target.value)}>
            <option value="all">All six domains</option>{corpus.metadata.domains.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}
          </select></label><button disabled={busy} onClick={() => void reingest()}>Re-ingest bundled corpus</button></div>
          <p className="hash">Corpus {corpus.metadata.corpus_version} / SHA-256 {corpus.metadata.corpus_sha256}</p>
          {corpus.documents.filter(d => domain === "all" || d.domain_id === domain).map(d => <details className="panel source" key={d.id}>
            <summary>{d.title} <small>{d.domain_id} · {d.kind}</small></summary>
            <p>Introduces objectives: {d.objective_ids.join(", ")} · Partial coverage · Next source: {d.next_id ?? "none"}</p>
            <p>Revision {d.revision} · {d.review_status} · {d.authorship} · Independent review pending</p>
            <p>{d.source_references.map(url => <a key={url} href={url} target="_blank" rel="noreferrer">Objective provenance ↗</a>)}</p>
            <p className="hash">Document {d.id} / SHA-256 {d.source_sha256}</p><pre>{d.text}</pre>
          </details>)}
        </>}
        {tab === "APIs" && <>
          <span className="eyebrow">Typed contracts</span><h1>Explore the application APIs.</h1>
          <p><a className="primary link-button" href="/api/docs" target="_blank" rel="noreferrer">Open interactive Swagger UI ↗</a></p>
          <p>HTTP 503 means an unavailable dependency or invalid corpus. HTTP 422 means invalid input. A run may terminate as failed or denied inside a valid HTTP-200 result.</p>
          <div className="api-list">{schema ? Object.entries(schema.paths).flatMap(([path, methods]) =>
            Object.entries(methods).filter(([method]) => ["get","post","put","patch","delete"].includes(method)).map(([method, operation]) =>
              <article className="panel" key={`${method}${path}`}><span className="pill">{method.toUpperCase()}</span>
                <code>{path}</code><h3>{operation.summary}</h3><p>{operation.description}</p>
                <small>Documented responses: {Object.keys(operation.responses).join(", ")}</small></article>)) : <p>Loading OpenAPI schema...</p>}</div>
        </>}
        {tab === "Knowledge Base" && <div className="knowledge">
          <nav className="side-nav" aria-label="Knowledge Base navigation">{learning.sections.map(s =>
            <button key={s.id} aria-current={section === s.id ? "page" : undefined} onClick={() => setSection(s.id)}>{s.title}</button>)}</nav>
          <section><span className="eyebrow">Understand before adding complexity</span><h1>{selected?.title}</h1>
            <p className="lead">{selected?.text}</p>
            {section === "concept" && <><ChapterFlow number={chapter.number}/><h2>All concepts at a glance</h2><Flashcards number={chapter.number}/>
              <aside className="panel"><h3>Try a practical change</h3><p>{chapter.goal} Change one input in the lab, retain the adverse result, and explain the boundary before adding a framework.</p>
                <button onClick={() => setTab("Chapter lab")}>Open the chapter experiment →</button></aside></>}
            {section === "architecture" && <div className="architecture">
              {["React UI", "Typed API + saved comparisons", "Study-agent container", "Read-only course-MCP container", "PostgreSQL + pinned original corpus"].map((x,i) => <div key={x}><span>{i+1}</span>{x}</div>)}
              <p>The seed job ingests before services start. No service sends a device configuration command.</p></div>}
            {section === "code" && code.map(file => <details className="panel source" key={file.name}><summary>{file.name}</summary><pre>{file.source}</pre></details>)}
            {section === "glossary" && <details className="panel"><summary>Abbreviations</summary>
              <p>MCP — Model Context Protocol<br/>VLAN — Virtual Local Area Network<br/>ADR — Architecture Decision Record<br/>RAG — Retrieval-Augmented Generation</p></details>}
            {section === "understanding" && <form onSubmit={e => {e.preventDefault(); void checkAnswers();}}>
              {learning.questions.map((q,i) => <fieldset key={q.id}><legend>{i+1}. {q.question}</legend>
                {q.options.map((option,n) => <label className="answer" key={option}><input type="radio" name={q.id}
                  checked={answers[q.id] === n} onChange={() => {setAnswers({...answers,[q.id]:n}); setGrade(null);}} required/>{option}</label>)}
                {grade && <p className="feedback">{grade.feedback[i].correct ? "Correct. " : "Review this. "}{grade.feedback[i].explanation}</p>}
              </fieldset>)}
              <button className="primary" disabled={busy || Object.keys(answers).length !== 7}>Check my answers</button>
              {grade && <p className="score" role="status">{grade.score} / {grade.total} — formative practice, not certification readiness.</p>}
            </form>}
          </section>
        </div>}
      </>}
    </main><footer>Chapter {chapter?.number} lab · Original authored material · No certification or production-readiness claim</footer>
  </div>;
}

createRoot(document.getElementById("root")!).render(<App/>);
