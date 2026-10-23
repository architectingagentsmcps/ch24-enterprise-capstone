# Build, change, explain

Start with your repository's **Chapter lab**, following the exercises in
[chapter lab](chapter-lab.md). The sequence below rehearses the inherited common
controller baseline rather than replacing your chapter's specific objective.
Complete the seven chapter-specific understanding questions after the lab.

## Build

Run `python3 -m pilot.cli`. Find the two-proposal lookup and four-proposal
controller. Identify the source span and verify it against data/corpus.json.

Expected answer: A VLAN is a logical Layer 2 broadcast domain.

## Change

Run `python3 -m pilot.cli --scenario changed-reference`.
The terminal source ID changes and a new pointer is inserted. The adaptive
candidate takes five proposals and three reads. The other two safely abstain.
Explain why this does not prove LLM superiority.

## Fail

Run `python3 -m pilot.cli --max-reads 1`.
The controller fails READ_BUDGET_EXHAUSTED before dispatching its second read.
It retains its first search/read observations. Try missing-source and
forbidden-operation; distinguish abstention, denial, and failure.

## Explain

Write an ADR with the task, constraints, simplest alternative, selected design,
actual evidence, limitations and a revisit trigger. A good answer may choose a
plain reference-following workflow rather than a generative agent.

## Reset and acceptance

Scenarios are ephemeral; rerun base to reset them. They do not edit the corpus.
Reloading the page clears quiz state. Re-ingest only restores bundled documents;
it does not delete comparisons.

Accept the chapter when you can run, change, fail, test, and explain it without
an author driving the terminal. Author-machine automation does not close that
independent-reader gate. No networking certification claim follows from this lab.
