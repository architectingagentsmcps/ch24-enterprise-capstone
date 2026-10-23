# One readable architecture per chapter

## 16: narrow the delegation

```text
Maya -> React -> API -> supervisor-agent
                       |-> explanation-agent -> read_lesson
                       |-> practice-agent    -> list_practice
                       `-> calculation-agent -> calculate_ipv4
                                  | native course MCP
                                  `-> PostgreSQL / pure arithmetic
     <- independently verified operations and exact evidence/results
```

Each specialist has a different private capability and independent fixed tool
allowlist. A valid route is not authority. The supervisor can narrow resource
and call allowance, never expand a child's fixed operation. No learner IAM or
malicious-host containment is established by these local service capabilities.

## 17: collaborate without silent overwrites

```text
Maya -> React -> board API -> scoped explanation OR practice agent
                   |            -> native MCP -> original source
                   `-> PostgreSQL: UPDATE board WHERE revision=expected
                       one row: commit revision+1; zero rows: explicit conflict
```

Board capabilities bind one artifact, not a client-supplied learner identity.
Both role fields retain exact evidence and source hashes. Retrieval validates
stored evidence again; a source-version mismatch or corruption fails explicitly.
Concurrent candidates may perform read-only work before one loses the CAS;
no grade/write side effect is repeated. Actual API restart preserves the board.

## 18: measure the simpler alternatives too

```text
same eight requests -> conditional workflow ---------\
                    -> dispatch-table router --------+-> native MCP / same oracles
                    -> actual supervisor and children/
                  all rows -> all-case eligibility -> simplest eligible ADR
```

The workflow and router deliberately have equivalent task coverage here.
Their real selection/dispatch logic differs, but additional routing/supervision
has no demonstrated quality advantage on this retained dataset. Measured wall
time includes each path's actual HTTP/MCP/source checks; tiny timings are not a
production comparison. No LangGraph/Temporal engine is needed for this batch.
