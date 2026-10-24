# Turn a verified pack into useful study help

Maya has a pack, but a pack is not yet a learning experience. She needs one idea
she can explain, a subnet calculation she can check, or an exercise she can try.
The new **Evidence-backed study coach** gives her those three views without
giving a planner permission to change her grades.

## Try it in the learning app

1. Open the app on port 8303 and choose **Chapter lab**. Resolve your privately
   issued blue learner identity.
2. Explicitly enable the author-draft preview and start a normal durable pack.
   Refresh the actual job and trace until the job is **completed**.
3. In **Evidence-backed study coach**, choose **Explain the lesson**, then
   **Build verified coaching brief**. Expect the original VLAN definition and
   `prepare -> lesson -> verify`.
4. Choose **Check subnet boundaries** and build again. For `192.0.2.70/26`,
   expect network `192.0.2.64/26`, broadcast `192.0.2.127`, and 62 usable hosts.
   The next step asks you to work out the host bounds before comparing them.
5. Choose **Try the worked practice**. Try it before reading the answer rationale.
   This is deliberately worked practice, not a secret answer bank or mastery test.
6. Open **Inspect exact evidence and provenance** and download the brief.
   Resolve another identity: the previous brief must disappear.

Changing focus clears the old answer; it does not silently display a lesson
answer under a subnet label. Starting/clearing a command or switching identity
also clears the answer. Tokens and briefs stay out of browser local storage;
the existing saved durable command contains only non-secret request fields.

## What actually runs

`POST /coach/jobs/{uuid}/brief` accepts only
`{"focus":"lesson"}`, `{"focus":"subnet"}` or `{"focus":"practice"}`.
The default focus is lesson. Unknown fields and focus values return 422.
The existing bearer, tenant and owner checks run **before** any engine lookup.
A same-tenant instructor may inspect a learner's pack; a peer learner, another
tenant or a service principal cannot borrow that authority.

The API reconciles the actual Temporal execution and refuses any pack that is
not completed with `409 COACH_COMPLETED_PACK_REQUIRED`. It then checks the
immutable command, current corpus fingerprint, all three source/tool replies,
and the completed attempt inventory. A fabricated source or calculation is a
typed 503 failure, not a reassuring but unsupported explanation.

- **LangChain Core:** `Document` holds the exact verified lesson, practice
  section, or formatted calculation. A real `RunnableLambda | RunnableLambda`
  pipeline selects the requested evidence and extracts an exact span.
- **LangGraph:** a real compiled `StateGraph` runs
  `prepare -> lesson|subnet|practice -> verify`. Conditional edges choose one
  branch. The final node compares the extraction, hash, reference and character
  bounds with the original verified input. It never accepts arbitrary output
  just because a graph reached its last node.
- **Temporal:** still owns the three native-MCP activities, bounded retries,
  cancellation, workflow history, idempotent start and coordinated recovery.
  The graph runs only after the durable pack completes, not inside workflow
  replay. There is no second LangGraph checkpointer or competing recovery log.
- **Authority:** the graph has no MCP client, provider client, grade writer,
  approval tool or database mutation node. Existing instructor approval remains
  a separate exact-action transaction.

The graph has three executed nodes, no loop, recursion limit six and a
five-second async deadline. A node limit or timeout raises
`COACH_EXECUTION_LIMIT`; there is no automatic model or alternate-source fallback.
The async deadline is not an operating-system CPU/memory quota.
LangSmith tracing is explicitly disabled around execution even when inherited
tracing flags are enabled. No prompts or source documents are sent externally.
Dependencies are pinned in both requirement manifests; the LangGraph SDK requires
the locked compatible `websockets==16.1.1`.

## Inspect the evidence instead of trusting the library name

The output includes the job UUID, selected focus, explanation, next step,
actual graph path, exact evidence and qualification. Lesson/practice
`source_sha256` is the original full-document hash; `start` and `end` are
Python character offsets into the returned lesson or practice text, not byte
offsets into the whole source file. The end is exclusive.

For subnet help, the reference names the exact `calculate_ipv4(cidr)` call,
the hash covers its formatted verified calculation, and offsets refer to that
formatted text. It is arithmetic provenance, **not a quotation from a textbook**.
`/31` and `/32` do not invent broadcast addresses.

There are no LLM calls, embeddings, open-ended chat, agent reflection or automatic
grading in this feature. Enabling the shared baseline's Azure proposer does not
change this coach into a generative tutor. Exact extraction is intentional:
first make support and authority inspectable; qualify a model separately before
asking it to paraphrase. A LangChain dependency alone would not achieve that.

## Call the HTTPS rehearsal without exposing a token

Complete the [production login walkthrough](production-path.md) first. Set
`PRIVATE` and `SESSION` there and explicitly refresh an expired session with
`learner_api.py --refresh`. Keep this repository's locked Python environment
active. This example is a new, explicitly requested pack; preserve the printed
request UUID if an acknowledgement is lost. Reuse that UUID and identical body
to reconcile rather than creating another job.

```bash
python - "$PRIVATE" "$SESSION" <<'PY'
import json, sys, time
from pathlib import Path
from uuid import uuid4
sys.path.insert(0, "scripts")
from learner_support import private_directory, reader_session, verified_client

private = private_directory(Path(sys.argv[1]))
_, tokens = reader_session(private, Path(sys.argv[2]))
request_id = str(uuid4())
body = {"request_id": request_id, "allow_draft_preview": True}
print("Keep this request UUID for reconciliation:", request_id, flush=True)
with verified_client(private) as client:
    client.headers["Authorization"] = "Bearer " + tokens["access_token"]
    base = "https://localhost:19443/coach/jobs"
    response = client.post(base, json=body)
    response.raise_for_status()
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        response = client.get(base + "/" + request_id)
        response.raise_for_status()
        job = response.json()
        if job["status"] == "completed":
            break
        if job["status"] not in ("running", "pending"):
            raise RuntimeError("Pack did not complete: " + job["reason_code"])
        time.sleep(0.5)
    else:
        raise TimeoutError("Pack still running; reconcile the printed UUID")
    for focus in ("lesson", "subnet", "practice"):
        response = client.post(base + "/" + request_id + "/brief", json={"focus": focus})
        response.raise_for_status()
        print(json.dumps(response.json(), indent=2))
PY
```

The example verifies the exact local CA and ignores environment proxy settings.
It prints no bearer credential. HTTP 401 needs explicit refresh/login; 403 means
the identity lacks scope; 409 means the pack is not completed; 503 is a real
dependency/evidence failure. None is an empty successful coaching answer.

## Change something and prove the boundary

Run `python -m pytest -q tests/test_study_coach.py` in the locked environment.
Change the extracted quote in a local experiment: `verify` must reject it.
Try a peer/green identity before the engine is touched, an unfinished pack,
unknown request fields, corrupted evidence on an unselected branch, `/31`,
`/32`, and tracing-enabled environment flags.

The [production acceptance runner](../scripts/production_verify.py) exercises
all three actual HTTPS graph paths plus role/tenant/nonterminal denials.
The [recovery runner](../scripts/production_operations.py) also builds a brief
from the recovered original workflow. The browser test exercises all focuses,
download, identity clearing and desktop/mobile layouts against real services.
These are author-executed controls, not independent learner or live-model proof.
