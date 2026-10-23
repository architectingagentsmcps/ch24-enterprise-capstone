"""Rehearse the real local API -> agent -> MCP -> PostgreSQL path."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.request import Request, urlopen


def verify(base):
    def get(path):
        with urlopen(base + path, timeout=100) as response:
            return json.load(response)

    def post(path, body):
        request = Request(base + path, data=json.dumps(body).encode(),
                          headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=100) as response:
            return json.load(response)

    health = get("/health")
    if health != {"status": "ready", "mode": "deterministic"}:
        raise ValueError("This rehearsal requires deterministic mode and a ready corpus")
    corpus = get("/documents")
    rows = []
    expected = {
        "base": ["completed"] * 3,
        "changed-reference": ["abstained", "abstained", "completed"],
        "missing-source": ["abstained"] * 3,
        "forbidden-operation": ["denied"] * 3,
    }
    for scenario, statuses in expected.items():
        report = post("/compare", {"scenario": scenario})
        if [r["status"] for r in report["results"]] != statuses:
            raise ValueError("Unexpected actual scenario result: " + scenario)
        for row in report["results"]:
            if row["steps"] > 6 or row["reads"] > 3 or row["steps"] != len(row["trace"]):
                raise ValueError("Attempted work exceeds the declared allowance")
            if row["citation"]:
                citation = row["citation"]
                source = next(d for d in corpus["documents"]
                              if d["source_sha256"] == citation["source_sha256"])
                if source["text"][citation["start"]:citation["end"]] != row["answer"]:
                    raise ValueError("Citation does not match actual ingested source")
        rows.append(report)
    return {
        "recorded_at": datetime.now(timezone.utc).isoformat(), "status": "passed",
        "health": health, "source_sha256": corpus["metadata"]["corpus_sha256"],
        "transport": "nginx -> API -> study-agent HTTP -> actual MCP -> PostgreSQL",
        "comparisons": rows,
        "scope": "Twelve real deterministic candidate runs; original pilot fixtures only. "
                 "No live Azure, real devices, independent learner or scale claim."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    chapter = json.loads((Path(__file__).resolve().parents[1] / "chapter.json").read_text())
    parser.add_argument("--base-url", default=f"http://127.0.0.1:{chapter['port']}/api")
    args = parser.parse_args()
    report = verify(args.base_url.rstrip("/"))
    path = Path(__file__).resolve().parents[1] / "docs/evidence/runtime.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "candidate_runs": 12}))
