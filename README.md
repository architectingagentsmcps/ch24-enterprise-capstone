# Chapter 24 — Compose the Boundaries

Integrate scoped durable study packs, original practice, instructor approval, safe traces and an honest blocked release decision.

The [evidence-backed study coach](docs/study-coach.md) now uses **LangChain Core**
for exact evidence selection and **LangGraph** for bounded lesson/subnet/practice
routing and verification. It runs over a completed, scoped pack; **Temporal**
retains durable execution/recovery and instructor approval still controls grades.
In Chapter lab, finish and refresh a pack, then choose a coaching focus, inspect
its source provenance and download the brief. No model key or paid calls needed.

Standalone `ch24-enterprise-capstone`, with complete Python/React/PostgreSQL source and locked
dependencies. No sibling repository is needed at runtime.

## Docker Compose

```bash
cp .env.example .env
# Set POSTGRES_PASSWORD to a fresh random value.
# Chapter 24: also set every named *_TOKEN to an independent private value.
# Generate each value: python3 -c 'import secrets; print(secrets.token_urlsafe(40))'
docker compose up --build -d --wait --wait-timeout 240
docker compose ps -a
```

App: <http://127.0.0.1:8303> → **Chapter lab**.
Swagger: <http://127.0.0.1:8303/api/docs>.
Actual Temporal UI: Chapter 23 port **8402**, Chapter 24 port **8403**.
Only loopback UIs are published. Introduced evaluation agent, native MCP and
workflow worker have separate modules/containers. The successful seed exits zero.

For an existing rehearsal volume, reuse its private environment:

```bash
docker compose --env-file /absolute/private/ccna-ch24.env up -d
docker compose --env-file /absolute/private/ccna-ch24.env stop
```

Stop retains data. Never replace a retained PostgreSQL password, commit tokens,
prune other projects or include private backup dumps in the book.

## Learn and verify

[Current APIs and architecture](docs/seventh-api.md),
[workshop, ADRs and operations runbook](docs/seventh-workshop.md), and
[capstone traceability and open gates](docs/seventh-traceability.md).
For the separate opt-in real-OIDC, versioned-release and coordinated four-database
rehearsal, follow [the production path](docs/production-path.md). It does not reuse
this learning stack's data, and does not confer production sign-off.
That walkthrough includes profile-scoped browser CA trust, synthetic login,
the first private-token API request, a runnable native MCP client, and returning
to the retained recovery profile without repeating its one-time restore drill.
Knowledge Base includes specific concept illustrations/flashcards, code,
tools, patterns, formulas, collapsed glossary and seven original questions.

```bash
python3 scripts/verify_runtime.py
# Chapter 24: privately export its issued-token values for HTTP/browser acceptance.
python3 scripts/verify_chapter.py
docker run --rm -e PYTHONPATH=/app \
  -v "$PWD/tests:/app/tests:ro" \
  -v "$PWD/requirements.txt:/app/requirements.txt:ro" \
  ccna-ch24-python:0.1.0 python -m pytest -q -p no:cacheprovider /app/tests
cd frontend
npm ci
npm run build
CHROME_PATH=/absolute/path/to/chrome npm run test:e2e
```

Source-bound reports live in `docs/evidence/`; chapter-organized desktop/mobile
screenshots live in `screenshots/`. The authoring acceptance performs actual
PostgreSQL dump/restore to a temporary database for 23/24 and compares every
application table's sorted rows. It does not restore the Temporal engine database.

## Honest qualification

The six original v1.1 lessons remain partial **author-draft** introductions, not
full reviewed exam-objective coverage. No proprietary courseware/exam dumps or
guaranteed learner outcomes. Evaluation holdouts are original, versioned and
separate from retrieved course material; they are retained controls, not proof
of unseen-model generalization. Wrong-fact/unsafe-proposal variants are controlled
mutants, never a claimed live LLM test. Pedagogy measures structure, not human
teaching quality. Critical failures block regardless of average.

Trace storage is real local W3C-compatible SQL instrumentation, **not a deployed
OpenTelemetry collector**. Provider usage is zero in deterministic labs; hosting
and human costs are excluded. Two durable slots bound active jobs. Cancellation
must reach an actual terminal state before capacity is released.

Chapter 24's privately issued fictional principals are not production login.
They scope personal jobs, traces, attempts, approvals and audit access; common
original-data comparison endpoints remain public. Direct grade mutation and
unscoped durable-job endpoints are absent. Exact action digest, server expiry,
tenant/owner scope and atomic revision checks bind instructor-approved grading.
The release gate remains **blocked**, even after an automated pass, until full
reviewed coverage, independent review and production gates are actually met.
Production IAM, retention, cloud rollout/rollback and full disaster recovery
are not silently declared complete.

`PROPOSAL_MODE=deterministic` is the default. `azure` explicitly enables the
shared baseline proposer via `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT`,
`AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_API_VERSION`; provider failures never fall
back silently. This is not Azure infrastructure deployment or live-Azure proof.
The new coach remains deterministic/extractive in either setting. It is not
open-ended LLM chat, a mastery assessment, or LangGraph durable checkpointing.

## Repository names and existing Docker data

Repository folders use `chNN-...` names. Run Docker Compose from this repository.
The explicit `name:` in `compose.yaml` intentionally stays unchanged when the
folder is renamed, preserving existing containers, networks and PostgreSQL
volumes. Keep the same private environment file and project name when reusing
data; a different `-p` selects a separate project and its resources.
