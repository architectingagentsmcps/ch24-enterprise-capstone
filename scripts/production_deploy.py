"""Build a source-bound release artifact and deploy it only to the private rehearsal."""

import argparse
import json
from pathlib import Path
import subprocess

from production_setup import ROOT, source_hash
from production_verify import Rehearsal


def deploy(env, release):
    rehearsal = Rehearsal(env)
    try:
        config = rehearsal.config
        digest = source_hash()
        config.update(SCHEMA_TARGET=str(release), CAPSTONE_RELEASE=str(release),
                      REHEARSAL_BUILD_ID=f"{digest}:release-{release}",
                      REHEARSAL_IMAGE=f"{config['REHEARSAL_PROJECT']}:source-{digest[:12]}-release-{release}")
        rehearsal.env.write_text("".join(f"{key}={value}\n" for key, value in config.items()))
        rehearsal.compose("up", "--build", "-d", "--wait", "--wait-timeout", "360", capture=False)
        image = json.loads(subprocess.check_output(
            ["docker", "image", "inspect", config["REHEARSAL_IMAGE"]]))[0]["Id"]
        report = {"release": release, "source_sha256": digest, "image_id": image,
                  "image_tag": config["REHEARSAL_IMAGE"],
                  "build_id": config["REHEARSAL_BUILD_ID"]}
        (rehearsal.private / f"release-{release}.json").write_text(json.dumps(report, indent=2) + "\n")
        return report
    finally:
        rehearsal.client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("environment", type=Path)
    parser.add_argument("release", type=int, choices=(1, 2))
    args = parser.parse_args()
    print(json.dumps(deploy(args.environment, args.release)))
