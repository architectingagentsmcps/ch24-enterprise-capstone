# Study-coach learner baseline and acceptance criteria

## Method and baseline

This is an author-executed software rehearsal using AI-simulated learner
personas, not recruited participants or independent usability research.
Do not interpret software completion as measured learning, teaching quality,
exam readiness or production certification.

Before this integration, inspection of capstone commit
`01453d871406f5edba82caa740081e640dbe7fc5` established:

- No LangChain or LangGraph dependencies in the capstone requirements.
- A real scoped three-part Temporal pack, but no coaching-brief endpoint.
- A UI for job/trace/approval/release controls, but no focus selector, evidence
  brief or brief download.
- Exact source/arithmetic verification and instructor approval already existed;
  this integration must preserve them, not count them as new functionality.

Those observations came from pre-change source inspection, not a retrospective
execution of the old commit. Earlier persona and production reports remain
historical; the previous current JSON reports were archived before re-execution.

## Personas and observable tasks

| Persona | Task | Software acceptance criterion |
|---|---|---|
| Maya, first-time learner | Finish a normal pack; get lesson, subnet and practice help; inspect/download support | Three actual graph branches, exact evidence, correct /26 bounds, visible next step and mobile layout without overflow |
| Jamal, returning peer learner | Attempt to inspect Maya's coaching brief | 403 before engine lookup; no peer answer or grade authority |
| Lee, learner in another tenant | Attempt to reuse Maya's saved request | 403; identity switch clears the displayed brief and disables building until a scoped completed pack is read |
| Blue instructor, technical reviewer | Inspect a same-tenant brief and approve only the separately bound grade action | Instructor brief read allowed; graph has zero protected writes; exact-action approval and single grade revision preserved |

Adverse acceptance also covers missing bearer, unfinished/failed/cancelled packs,
unknown focus/grade fields, altered lesson/practice/calculation evidence,
unsupported extraction, execution-limit failure, /31 and /32 arithmetic,
and inherited tracing flags without external requests.

## Results and limits

The source-bound [current execution report](framework-coach-current.json)
records the actual follow-up checks and persona observations. The
[HTTPS acceptance](production-path-current.json) executes all graph branches
through the real API/identity provider/native-MCP-derived pack. The
[operations report](production-operations-current.json) also exercises a brief
from the original recovered workflow. The browser report and screenshots cover
the learning-profile UI; they are not an interactive production PKCE/Firefox
trust test.

Do not merge pass counts across these differently scoped checks or claim that
the graph qualifies a live model. No paid provider, embedding index, independent
human teaching assessment, sustained-load SLO or cloud deployment is included.
