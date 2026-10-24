"""Optional Azure proposal comparison; existing offline CLI and service defaults are unchanged."""

import argparse
import asyncio
import json
import sys

from .azure import AzureProposer
from .core import compare
from .corpus import PilotError, SCENARIOS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-mock", action="store_true",
                        help="Authorize potentially paid Azure proposals; local tools and baselines stay deterministic.")
    parser.add_argument("--scenario", choices=SCENARIOS, default="base")
    parser.add_argument("--max-steps", type=int, choices=range(1, 9), default=6)
    parser.add_argument("--max-reads", type=int, choices=range(1, 6), default=3)
    args = parser.parse_args()
    if args.no_mock and args.scenario == "forbidden-operation":
        parser.error("The forbidden-operation scenario is a deterministic fault injection; omit --no-mock.")
    try:
        proposer = AzureProposer() if args.no_mock else None
    except ValueError:
        print(json.dumps({"status": "failed", "reason_code": "AZURE_CONFIGURATION_INVALID"}))
        raise SystemExit(2)
    try:
        report = asyncio.run(compare(scenario=args.scenario, max_steps=args.max_steps,
                                     max_reads=args.max_reads, proposer=proposer))
        report["proposal_mode"] = "azure" if args.no_mock else "deterministic"
        print("Comparison report only: exit code zero does not mean every candidate succeeded. "
              "Inspect status, reason_code, goal_met and trace. Only the observation-driven "
              "candidate uses Azure; tools and comparison baselines remain deterministic.", file=sys.stderr)
        print(json.dumps(report, indent=2))
    except PilotError as error:
        print(json.dumps({"status": "failed", "reason_code": error.code}))
        raise SystemExit(2)


if __name__ == "__main__":
    main()
