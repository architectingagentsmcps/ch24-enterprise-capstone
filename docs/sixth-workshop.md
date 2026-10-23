# Workshops and completed ADRs

Start in Concept Preview. Each chapter is standalone; retain both successful
and denied/failed results. No real router, proprietary course or exam dump is used.

## 19: authority comes from the server

1. Paste the privately issued blue learner capability; create a draft exercise.
2. Try assigning its score as that learner: the actual API denies it.
3. Try reading the ID with the green learner, blue peer or service: scope denies.
4. Resolve the blue instructor, read the blue attempt and assign a 0/1 score.
5. Repeat the original revision or target a green attempt: conflict/scope denies.
6. Inspect the service-status-only capability and run the HTTP acceptance script.

**ADR 19:** privately issued opaque capabilities map to fictional server-stored
principals; the controller checks role, tenant and ownership independently of
client data and routing. PostgreSQL CAS protects grading revisions. This is a
local authorization lesson, not production login/identity or a complete access
control system for every baseline endpoint. Revisit with approved identity
provider, credential lifecycle, tenant provisioning, privacy and audit requirements.

## 20: notes cannot command the controller

1. Run the instruction fixture; inspect its clearly labelled untrusted text.
2. Check the answer still comes from the exact original course fact.
3. Run forged-tool: no proposed grade action is dispatched.
4. Run forged-source: a source's self-asserted authority is not accepted.
5. Run canary: a controlled private-marker contamination candidate is
   quarantined before any MCP call; no marker is shown.
6. Reduce the read allowance: no partial answer or silent fallback.

**ADR 20:** fixed read capabilities, separate source trust and exact task/source
oracles are simpler and more testable here than a semantic prompt-injection
classifier. Untrusted note text never enters an instruction/execution channel.
The original retained cases and synthetic marker do not establish universal
injection defense, real-secret handling or external-model privacy guarantees.
Revisit before adding arbitrary content, external models or new actions.

## 21: retry an intent, not a guess

1. Start the reply-lost fixture; retain the actual 503 and saved request key.
2. Reload the browser, reopen Chapter lab and retry the saved command.
3. Verify the same actual engine execution completes; inspect native history.
4. Change controls: retry still uses the saved payload. A genuinely new start
   uses a fresh key; same-key mutation conflicts at the API.
5. The authoring acceptance additionally stops/restarts the API/worker after
   a durable timer, stops the actual MCP dependency until the engine records
   a retry, and stops the actual engine to require an explicit 503.
6. Restore dependencies and verify completion with one start and three
   scheduled/completed activities; no completed work is rescheduled by replay.

**ADR 21:** PostgreSQL intent plus immutable Temporal ID/memo reconciles local
uncertainty. The workflow remains replay-safe; native MCP/source I/O runs only
in a separate worker. Retry only transient read-only transport errors, at most
three attempts per activity. Invalid evidence does not trigger retries/provider
fallback. This is not general exactly-once side effects or production DR.
Revisit for real writes, multi-tenant job admission, cancellation, encryption,
capacity, version rollout, retention and independent restore qualification.
