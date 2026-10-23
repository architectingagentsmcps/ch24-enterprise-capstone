# End-to-end architecture and shared baseline

For this repository's **current** lab, follow the worked architecture and ADR in
[registry/MCP/context workshops](third-workshop.md). Chapter 10 independently
admits a registry-selected tool before native MCP dispatch. Chapter 11 reads
resources from separate course/practice MCP containers, with server-side
practice capability/scope checks. Chapter 12 performs deterministic PostgreSQL
source checks and exact-byte context assembly, not an agent/model call.
The diagrams and earlier chapter examples below document the inherited shared
comparison baseline and historical alternatives, not additional deployed labs.

The repository's identity and distinct lab are pinned in `chapter.json`.
This diagram shows the shared comparison path inherited from Chapter 1.
Chapter-specific paths are shown separately below, not passed off as agent calls.

| Step | Responsibility | Why it exists |
|---|---|---|
| 1 | Validate the hashed original snapshot | Reject malformed or altered bundled content |
| 2 | Seed PostgreSQL in a transaction | Create a reproducible local evidence set |
| 3 | UI sends a bounded scenario request | Make task, fixture and allowances visible |
| 4 | API validates request and current source inventory | Reject invalid parameters and corrupt evidence |
| 5 | Agent runs three separate policies | Compare control choices, not different corpora |
| 6 | Propose an operation | Deterministic by default; optional Azure for one candidate |
| 7 | Admit operation and read allowance | Deny forbidden work before dispatch |
| 8 | Read-only MCP tool queries PostgreSQL | Isolate tool transport from control logic |
| 9 | Observe result and choose next proposal | Fixed path or reference-following choice |
| 10 | Validate exact source span and supported fact | Quoting arbitrary text is not task acceptance |
| 11 | Persist comparison and source version | Retain successful and adverse results |
| 12 | UI displays traces, citations and explanation | Let the reader inspect the actual behavior |

```mermaid
flowchart LR
  Maya["Maya: explain a VLAN"] --> UI["React / nginx"]
  UI --> API["Typed FastAPI API"]
  API --> Agent["Study-agent container"]
  Agent --> Admission["Admission + work budgets"]
  Admission --> MCP["Read-only course-MCP container"]
  MCP --> DB[("PostgreSQL")]
  Seed["Validated corpus seed"] --> DB
  DB --> MCP
  MCP --> Agent
  Agent --> Fact["Exact-span + supported-fact check"]
  Fact --> API
  API --> DB
  API --> UI
```

## Chapter-specific paths

```mermaid
flowchart LR
  Reader["Reader changes one input"] --> Lab["React chapter lab"]
  Lab --> Boundary["Typed API boundary"]
  Boundary --> Runtime["Ch2: actual agent event ledger"]
  Runtime --> Agent["Study-agent / MCP / source DB"]
  Boundary --> Calculator["Ch3: validated arithmetic"]
  Calculator --> MCP["Native calculate_ipv4 MCP tool"]
  Boundary --> Session["Ch4: row lock + revision + command journal"]
  Session --> DB[("PostgreSQL durable sessions")]
  Boundary --> ADR["Ch5: identical workload and budgets"]
  ADR --> Agent
  Boundary --> Tests["Ch6: retained positive and adverse checks"]
  Tests --> Agent
  Tests --> MCP
  Tests --> Local["Labeled controlled-local evidence attacks"]
```

Only the current chapter's feature routes and necessary MCP tools are exposed.
Each export has its own image, project, host port, network and data volume.
The pure controller has no authority to change a router or bypass admission.
Chapter 4's session path intentionally does not need an LLM. Chapter 5 chooses
the simplest measured eligible policy; Chapter 6 keeps production gates honest.

## Shared baseline ADR

Requirement: explain the supported VLAN definition from current bundled
evidence, with no writes, bounded reads, and an inspectable failure.

Alternatives: lookup is simplest for a known stable ID; a fixed sequence is
sufficient for a known path; following observed pointers tolerates a changed
path. A workflow can itself follow references and does not need an LLM.

Decision: implement all three over one common boundary and show the adverse
changed-reference row. Default to deterministic proposals. Add Azure only as
an opt-in proposer, not as a source of authority or a fallback.

Evidence: unit suite plus actual Compose/browser rehearsal recorded separately
in docs/evidence. The fixture is synthetic and not a broad effectiveness study.

Consequences: more observable teaching steps, but not proof that generative
agents are necessary. No index/embedding, multi-agent orchestration, distributed
workflow engine, or real-device integration is hidden behind this diagram.
# Current chapter architecture

For Chapters 16–18 use [the current end-to-end diagrams](fifth-architecture.md)
and [workshop/ADRs](fifth-workshop.md). Older material below is historical.
# Chapters 22–24

Current diagrams: [evaluation, operations and integrated boundaries](seventh-api.md).
All earlier material below is historical.

# Chapters 19–21

Use [current end-to-end boundaries](sixth-api.md) and
[workshops/ADRs](sixth-workshop.md). Older diagrams below are historical.
