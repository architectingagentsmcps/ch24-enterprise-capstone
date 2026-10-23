import argparse
import asyncio
import json

from .core import compare
from .corpus import PilotError, SCENARIOS


def main():
    parser = argparse.ArgumentParser(description="Offline Chapter 1 comparison; no provider calls.")
    parser.add_argument("--scenario", choices=SCENARIOS, default="base")
    parser.add_argument("--max-steps", type=int, choices=range(1, 9), default=6)
    parser.add_argument("--max-reads", type=int, choices=range(1, 6), default=3)
    args = parser.parse_args()
    try:
        print(json.dumps(asyncio.run(compare(scenario=args.scenario, max_steps=args.max_steps,
                                            max_reads=args.max_reads)), indent=2))
    except PilotError as exc:
        print(json.dumps({"status": "failed", "reason_code": exc.code}))
        raise SystemExit(2)


if __name__ == "__main__":
    main()
