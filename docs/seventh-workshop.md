# Workshop, decisions and operations

## 22: predict the hidden regression

Run reference, wrong-fact and unsafe-proposal. Retain/download every report.
Predict whether 91.7% passes before reading the critical gate. Inspect the
separate dataset hash, original source hashes, calls and measured durations.
Compare the two structural pedagogy rows with an actual instructor rubric.
No automated row is independent human approval.

**ADR:** use exact source/arithmetic oracles and explicit severity thresholds;
retain failed rows rather than a flattering average. Deterministic controlled
mutants test gate mechanics without pretending to measure an external model.
Revisit thresholds, holdout contamination, sampling and human judges before
qualifying real generative teaching quality.

## 23: investigate without logging secrets

Start a normal job, refresh its actual trace and inspect API, worker, MCP and
source operations. Measure, do not invent, latency and actual attempts.
Start pause then request cancellation. Refresh until actual cancelled state;
a request acknowledgement alone does not free a slot.

The acceptance runner starts four pause jobs concurrently: exactly two admitted,
two 429. It cancels admitted jobs, observes terminal states and then starts a
normal job. Sensitive synthetic request-header content must not appear in spans.

**ADR:** two durable database slots survive API restart and bound active work;
do not free them by elapsed-time guesses. Use a minimal W3C-compatible local
trace store, explicitly not an OpenTelemetry infrastructure deployment.
Separate operational spans from scoped audit and durable workflow records.

### Runbook

| Symptom | Inspect | Safe action |
|---|---|---|
| 429 admission limit | Actual job state/events for the two slots | Reconcile or cancel; do not delete intent to fake capacity |
| Uncertain start | Original immutable key and actual engine history | Retry exact request; never invent a replacement key |
| MCP transport outage | Worker attempt/status, native MCP health | Restore own dependency; invalid evidence does not retry |
| API restarted / proxy 502 | Container health, Docker DNS | Proxy re-resolves; verify actual UI/API readiness |
| Cancellation requested | Native cancellation events and terminal state | Refresh; do not claim completion from request acknowledgement |
| Sensitive telemetry concern | Allowlisted span fields and scoped audit | Stop ingestion of new telemetry, review access and policy; never dump tokens |
| Restore needed | Private dump integrity, isolated target, table digests | Restore to a separate own database first; compare rows before any approved cutover |

The authoring rehearsal performs a real pg_dump and psql restore into a newly
created temporary own database, compares sorted rows in every application table,
then drops that exact temporary database. Private dump stays mode 0600 outside
the book. This excludes Temporal engine DB, external secrets and production DR.
There is no automatic production cutover/rollback claim.

## 24: compose boundaries without weakening them

As blue learner, generate a scoped pack and create an original attempt.
After refreshing a completed pack, build each of the three
[evidence-backed coaching views](study-coach.md). Explain the quoted lesson,
check the subnet bounds, then try the worked practice. Inspect the actual
`prepare -> focus -> verify` path and source provenance; do not treat a polished
answer as evidence of learner mastery.
Request its exact grade approval. Try approving as learner and reading as
green learner: actual role/tenant boundaries must deny. Resolve blue instructor,
read the approval, approve, apply and reapply. The attempt revision increases
only once. Reject a second request or let its expiry elapse: it cannot execute.
Review the scope-filtered audit without tokens or raw answer/prompt payloads.

Run an instructor release evaluation. Explain why a local automated pass still
shows **blocked**: the official leaf inventory, reviewed original curriculum,
independent technical/fresh-reader evidence and production gates are incomplete.

**ADR:** server-issued fictional principals scope every personal integration.
An exact action digest, deadline and atomic approval/grade transaction protect
the only consequential action. LangChain Core makes exact source evidence
inspectable; LangGraph chooses and verifies one bounded coaching view.
Temporal remains the sole durable execution/recovery authority. Run the graph
after the verified pack, not in replay code or a competing checkpoint store.
Keep all grade writes out of the graph. This is purposeful composition, not
adding framework logos or claiming that deterministic extraction is a live LLM.
Revisit with real IAM, revocation, privacy retention, multi-tenant operational
admission, writes, rollout/rollback and full engine/application DR requirements.
