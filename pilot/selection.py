"""Retained equal-contract measurements, not a production tutoring benchmark."""

from time import perf_counter

from .corpus import PilotError
from .delegation import TutorIn, run_tutor
from .team_client import Supervisor, verify_team
from .schemas import StrictModel
from .delegation import TutorOut


class FailureOut(StrictModel):
    status: str
    reason_code: str


class Measurement(StrictModel):
    case: str
    policy: str
    request: TutorIn
    expected_status: str
    expected_reason: str
    passed: bool
    elapsed_ms: float
    output: TutorOut | FailureOut
    provider_calls: int
    model_tokens: int
    provider_cost_usd: float


class SelectionOut(StrictModel):
    rows: list[Measurement]
    eligible: list[str]
    selected: str | None
    corpus_sha256: str
    adr: str
    qualification: str


CASES = [
    ("explain-vlan", {"goal": "explanation"}, "completed", "TASK_VERIFIED"),
    ("worked-practice", {"goal": "practice"}, "completed", "TASK_VERIFIED"),
    ("subnet", {"goal": "calculation"}, "completed", "TASK_VERIFIED"),
    ("three-part-pack", {"goal": "pack"}, "completed", "TASK_VERIFIED"),
    ("unsupported-task", {"goal": "unsupported"}, "abstained", "UNSUPPORTED_TASK"),
    ("no-budget", {"max_calls": 0}, "denied", "CALL_BUDGET_EXHAUSTED"),
    ("bad-prefix", {"cidr": "192.0.2.1/33"}, "denied", "INVALID_TASK_ARGUMENTS"),
    ("unapproved-draft", {"allow_draft_preview": False}, "denied", "DRAFT_PREVIEW_APPROVAL_REQUIRED"),
]


async def evaluate(store, tools, children, supervisor=None):
    rows = []
    for index, (name, extra, expected, code) in enumerate(CASES):
        request = TutorIn.model_validate({"allow_draft_preview": True, **extra})
        # Rotate order to avoid always warming one policy first.
        candidates = ["workflow", "router", "supervisor"]
        for policy in candidates[index % 3:] + candidates[:index % 3]:
            start = perf_counter()
            try:
                result = (verify_team(store, request, await (supervisor or Supervisor()).run(request))
                          if policy == "supervisor" else
                          await run_tutor(store, tools, children, request, policy))
                passed = result.status == expected and result.reason_code == code
                value = result.model_dump()
            except PilotError as exc:
                passed, value = False, {"status": "failed", "reason_code": exc.code}
            rows.append({"case": name, "policy": policy, "request": request.model_dump(),
                         "expected_status": expected, "expected_reason": code, "passed": passed,
                         "elapsed_ms": round((perf_counter() - start) * 1000, 3), "output": value,
                         "provider_calls": 0, "model_tokens": 0, "provider_cost_usd": 0})
    eligible = [name for name in ("workflow", "router", "supervisor")
                if all(row["passed"] for row in rows if row["policy"] == name)]
    selected = eligible[0] if eligible else None
    return {
        "rows": rows, "eligible": eligible, "selected": selected,
        "corpus_sha256": store.snapshot()["metadata"]["corpus_sha256"],
        "adr": (f"Decision: {selected or 'no eligible candidate'}. Eight retained cases share "
                "identical task/source/output contracts and at most three tool calls. Select by "
                "explicit complexity order workflow < router < supervisor, not noisy latency. "
                "The router is only a dispatch table here and has no demonstrated quality advantage. "
                "Revisit when independently scoped delegation or new task requirements justify it."),
        "qualification": ("Deterministic retained author-machine tasks, not held-out tutoring quality, "
                          "production latency, learner outcomes or total operating cost. Zero model "
                          "tokens/provider cost excludes containers, network and developer effort."),
    }
