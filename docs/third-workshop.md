# Registry, MCP and context workshops

Run only the section for this repository's chapter. All examples use original
partial draft CCNA v1.1 material and perform no real-device writes.

## Chapter 10: discover is not authorize

**Task:** Maya needs to inspect available capabilities before checking
`192.0.2.70/26`. Open Chapter lab, expand the input schema, select
`calculate_ipv4`, and invoke with one call allowed.

The actual chain is React → API → PostgreSQL registry validation → independent
name/argument/allowance admission → separate native MCP server → deterministic
arithmetic/source contract. The `/26` block contains 64 addresses and 62
ordinary host addresses; `/31` and `/32` have separate rules.

**Failure:** choose unknown tool, undeclared argument or zero allowance.
The visible dispatch count must be zero. An argument named `authorized` is
not authorization. Unit tests corrupt the actual stored registry and require
an explicit 503, not silently reconstructed metadata.

**ADR:** a direct call is simpler for one stable capability. We use a typed
registry for the explicit requirement to inspect four capabilities, not to
let a model install or authorize tools. PostgreSQL preserves inspectable
descriptors; executable authority remains the server's canonical allowlist.
Revisit when independently managed tools require versioned registration.
The progress capability counts saved local experiments, not learner mastery.

## Chapter 11: two servers, one protocol

**Task:** discover/read the course resource, then the practice resource.
The browser calls the typed API; the API uses actual MCP `initialize`,
`list_resources`, and `read_resource`. The course catalog runs in
`pilot/course_mcp.py` / `course-mcp`; practice runs in `pilot/quiz_mcp.py` /
`quiz-mcp`, with a separate private service capability and `quiz:read` scope.
PostgreSQL supplies the original teaching data.

**Failure:** select denied scope, malformed JSON, then actual slow read.
The practice server rejects scope before protocol handling. The slow resource
actually sleeps three seconds while its fixture client deadline is 0.3 seconds.
SDK task groups close before reply validation, preserving application error
classification. No secret appears in API responses, query strings or screenshots.

**ADR:** ordinary REST would suffice for this fixed application. Native MCP is
used because this chapter's requirement is interoperable discovery and resource
contracts across independently running servers. It does not establish better
latency or production IAM. The course catalog is public original draft data
on the private network; only practice uses the demonstrated service scope.
Production rotation, identity and deployment authorization remain later gates.

## Chapter 12: pack evidence, not instructions

**Task:** choose exact objective `200-301:v1.1:2.1`, explicitly allow original
draft preview, and assemble within 4096 UTF-8 bytes. Inspect the exact canonical
JSON, source and corpus hashes, review state and `source-data-only` authority.
The entire admitted lesson is preserved; provenance is never silently dropped.

**Failure:** select mixed version, stale hash, contradictory retained claim or
the instruction-bearing fixture. No rejected text enters a returned packet.
Set 128 bytes to demonstrate budget denial. Tests measure the actual serialized
packet for all six mapped objectives: exactly that allowance passes; one byte
less fails, with no partial packet.

**ADR:** ordinary deterministic assembly is simpler and more testable than a
generative summarizer for this requirement. Canonical JSON plus explicit UTF-8
encoding gives an exact byte bound, not a guessed token count. The retained
claim and instruction fixtures are intentionally narrow; they do not solve
arbitrary semantic contradiction or prompt injection. Broader ingestion needs
reviewed claims, provenance and separate evaluation before expanding the contract.

## Verification and limits

Run `python3 scripts/verify_chapter.py` against the running Compose application,
then the README's locked-image tests and browser acceptance. Retain the adverse
rows in `docs/evidence/`. Each chapter has seven original formative questions.
No independently approved corpus, full CCNA coverage, learner success, real
device proficiency, live Azure, production scale or production login is implied.
