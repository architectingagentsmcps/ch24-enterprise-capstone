# Workshops and completed architectural decisions

Run only this chapter's project. The UI's Concept Preview is the first stop;
the common comparison remains a separate baseline. All source material is an
explicit original author-draft preview, not official exam content.

## Chapter 16: delegation is not permission

1. Start a three-call pack. Inspect the three actual child results and events.
2. Change to two allowed calls: no delegation should occur.
3. Select wrong-child scope: the actual child rejects the call.
4. Explain why supervisor admission, child enforcement and API verification
   are three different boundaries. Run `python3 scripts/verify_chapter.py`.

**ADR 16:** use one bounded deterministic supervisor and three separately scoped
reference children to teach independently enforced delegation. A single fixed
workflow remains the simpler alternative for these known tasks. This team does
not claim autonomous model reasoning, production IAM or improved exam outcomes.
Revisit only when actual independently scoped work justifies the extra services.

## Chapter 17: the misconception board

1. Create the board and inspect the original VLAN/encryption misconception.
2. Let explanation then practice contribute source evidence.
3. Set expected revision to zero: retain the visible 409 conflict.
4. Reload, then explicitly retry. Explain why no role can submit arbitrary
   client text or overwrite the other role's field.
5. The runtime script sends actual concurrent contributions and requires
   exactly one 200 and one 409; it then preserves both contributions.

**ADR 17:** PostgreSQL plus atomic revision comparison is enough for this small
shared artifact. Reject stale writes instead of last-write-wins or automatic
retry. Retain role/source provenance, a twenty-revision bound, and a scoped
local board capability. An event-sourcing service or graph engine would add
complexity without a demonstrated requirement. Revisit for durable multi-step
jobs, production identity/retention or larger collaboration requirements.

## Chapter 18: compare before choosing

1. Run all three policies. Keep all 24 rows, including unsupported and denied
   requests. Inspect actual latency, known calls and zero provider usage.
2. Explain why provider cost is not total operating cost.
3. Download the measured ADR/rows. Identify which requirement would justify
   the supervisor despite the simpler eligible workflow.
4. Run the chapter script; unit tests also corrupt evidence and require no
   eligible candidate rather than a fake successful selection.

**ADR 18:** select the conditional workflow when every retained case passes.
The dispatch-table router has equal coverage here; supervision adds independent
child boundaries but no measured quality advantage on this tiny task set.
Eligibility is all-case correctness, not a hidden average or timing rank.
Use explicit no-selection when every candidate fails. Revisit with new task,
scope and independent evaluation requirements. This is not a learner trial.
