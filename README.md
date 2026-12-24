# Deployment readiness and rollback

[![Verify](https://github.com/utkarshraghav99/deployment-readiness-automation/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/utkarshraghav99/deployment-readiness-automation/actions/workflows/verify.yml)  ·  [Utkarsh Raghav · DevOps portfolio](https://github.com/utkarshraghav99/aws-to-gcp-kubernetes-migration/blob/main/PORTFOLIO.md)

**Block unhealthy releases and restore the previous image if a new version returns the wrong price.**

[Release checks](release.py) · [Workflow](.github/workflows/verify.yml) · [Verified run](https://github.com/utkarshraghav99/deployment-readiness-automation/actions/runs/51507280385)

```mermaid
flowchart TD
A{Approval and digest} -->|Valid| B[Check baseline]
A -->|Invalid| C[Stop]
B -->|Healthy| D[Update image]
D --> E{Rollout and quote pass}
E -->|Yes| F[Promote]
E -->|No| G[Restore image and verify]
```

**Test coverage** — Five unit tests simulate kubectl, including blocked deployment, successful recovery and failed recovery.

A running pod can still quote the wrong price. This release gate checks both rollout status and the Service response before and after replacing a single container image.

## Safe demo
Open the repository in VS Code and run:

    python3 -m unittest -v
    bash check.sh

The Bash wrapper also displays CLI help. Tests simulate kubectl. Expect five passing cases, including a failed rollback. JSON rollback messages during tests are intentional. Actions runs only this offline suite.

## Optional Kubernetes exercise
Use an isolated cluster with kubectl access to the Service proxy and no concurrent writers. Build quotes:lab from the [observability companion](https://github.com/utkarshraghav99/cloud-native-observability) and load it into a disposable kind cluster called gate. From this repository:

    kubectl --context kind-gate create namespace release-lab
    kubectl --context kind-gate -n release-lab apply -f baseline.yaml
    kubectl --context kind-gate -n release-lab rollout status deployment/quotes
    python3 release.py kind-gate "$CANDIDATE" --approve

Set CANDIDATE to a reachable image reference ending in @sha256: and 64 lowercase hex digits. The candidate must serve /ready, /health and /quote on 8080. The flag is operator confirmation, not independent CAB authorization.

No approval or bad baseline means no write. After a successful image update the script waits up to 90 seconds for rollout and expects INR 120. A failed check restores the saved image and checks it again. Even successful recovery exits nonzero to stop promotion. If recovery fails or the update request times out, inspect the actual image, pod events and rollout history before retrying. This restores only the image. Delete the disposable cluster after the exercise.
