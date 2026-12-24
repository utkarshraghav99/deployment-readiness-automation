"""Guard one existing quotes Deployment in a dedicated lab namespace."""
import re
import argparse
import json
import subprocess
import sys


def release(run, image, approved):
    if not approved:
        raise ValueError("Explicit approval required")
    if not re.fullmatch(r"[a-z0-9][a-z0-9.:_/-]*@sha256:[a-f0-9]{64}", image):
        raise ValueError("Supply an immutable image digest")
    rollout = ["rollout", "status", "deployment/quotes", "--timeout=90s"]
    smoke = ["get", "--raw", "/api/v1/namespaces/release-lab/services/quotes:80/proxy/quote"]

    def verify():
        run(*rollout)
        if run(*smoke).strip() != "INR 120":
            raise RuntimeError("Unexpected quote")

    verify()
    previous = run("get", "deployment/quotes", "-o",
                   "jsonpath={.spec.template.spec.containers[?(@.name=='api')].image}").strip()
    if not previous or previous == image:
        raise ValueError("Missing baseline or unchanged image")
    run("set", "image", "deployment/quotes", "api=" + image)
    try:
        verify()
    except (RuntimeError, subprocess.SubprocessError) as cause:
        print(json.dumps({"event": "rollback", "reason": str(cause)}))
        run("set", "image", "deployment/quotes", "api=" + previous)
        verify()
        raise RuntimeError("Release failed. Previous image restored and verified.") from cause
    print(json.dumps({"event": "promoted", "image": image}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("context")
    parser.add_argument("image")
    parser.add_argument("--approve", action="store_true")
    args = parser.parse_args()

    def kubectl(*command):
        return subprocess.check_output(
            ["kubectl", "--context", args.context, "-n", "release-lab", *command],
            text=True, timeout=110)

    try:
        release(kubectl, args.image, args.approve)
    except (ValueError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
