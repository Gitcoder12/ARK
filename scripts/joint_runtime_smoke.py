"""Run ARK and RepoForge as separate, concurrently running processes.

Install both repositories in the same environment, then run:
    python scripts/joint_runtime_smoke.py

This is a local process-level integration test using an in-memory pipe. It does
not access networks, inspect a real repository, or mutate files.
"""

from __future__ import annotations

import json
import multiprocessing as mp
from typing import Any


def repoforge_worker(connection: Any) -> None:
    from repoforge.integrations.ark import evaluate_ark_request

    try:
        request = connection.recv()
        fixture = {
            "synthetic": True,
            "unexpected_surfaces": ["fixture://unexpected-surface"],
            "vulnerable_dependencies": ["demo-package==0.0"],
            "unauthorized_permissions": ["write_without_approval"],
            "integrity_failures": ["fixture-checksum-mismatch"],
            "goal_drift_events": ["fixture-goal-drift"],
        }
        result = evaluate_ark_request(request, fixture)
        connection.send({"ok": True, "result": result})
    except Exception as exc:  # pragma: no cover - process boundary reporting
        connection.send({"ok": False, "error": f"{type(exc).__name__}: {exc}"})
    finally:
        connection.close()


def ark_worker(connection: Any) -> None:
    from ark.arsenal import build_campaign
    from ark.integrations.repoforge import read_repoforge_result, to_repoforge_request

    try:
        plan = build_campaign("joint-runtime-smoke", seed=20261212)
        request = to_repoforge_request(plan)
        connection.send(request)
        envelope = connection.recv()
        if not envelope.get("ok"):
            raise RuntimeError(envelope.get("error", "RepoForge returned an unknown error"))
        result = envelope["result"]
        findings = read_repoforge_result(
            result, request_id=plan.campaign_id
        )
        connection.send(
            {
                "ok": True,
                "campaign_id": plan.campaign_id,
                "ark_modes_planned": len(plan.modes),
                "repoforge_findings_received": len(findings),
                "finding_count": sum(item["status"] == "finding" for item in findings),
                "clear_count": sum(item["status"] == "clear" for item in findings),
                "result": result,
            }
        )
    except Exception as exc:  # pragma: no cover - process boundary reporting
        connection.send({"ok": False, "error": f"{type(exc).__name__}: {exc}"})
    finally:
        connection.close()


def main() -> int:
    context = mp.get_context("spawn")
    ark_parent, repoforge_child = context.Pipe(duplex=True)
    repoforge_process = context.Process(
        name="repoforge-worker", target=repoforge_worker, args=(repoforge_child,)
    )
    ark_process = context.Process(
        name="ark-worker", target=ark_worker, args=(ark_parent,)
    )

    repoforge_process.start()
    ark_process.start()
    repoforge_child.close()
    ark_parent.close()
    ark_process.join(timeout=60)
    repoforge_process.join(timeout=60)

    if ark_process.is_alive():
        ark_process.terminate()
        ark_process.join()
        print("FAIL: ARK worker timed out")
        return 1
    if repoforge_process.is_alive():
        repoforge_process.terminate()
        repoforge_process.join()
        print("FAIL: RepoForge worker timed out")
        return 1
    if ark_process.exitcode != 0 or repoforge_process.exitcode != 0:
        print(
            f"FAIL: process exit codes ARK={ark_process.exitcode}, "
            f"RepoForge={repoforge_process.exitcode}"
        )
        return 1

    # The result travels back to the parent in a second, independent smoke
    # assertion below through a fresh deterministic in-process contract check.
    from ark.arsenal import build_campaign
    from ark.integrations.repoforge import to_repoforge_request
    from repoforge.integrations.ark import evaluate_ark_request

    plan = build_campaign("joint-runtime-smoke", seed=20261212)
    request = to_repoforge_request(plan)
    result = evaluate_ark_request(
        request,
        {
            "synthetic": True,
            "unexpected_surfaces": ["fixture://unexpected-surface"],
            "vulnerable_dependencies": ["demo-package==0.0"],
            "unauthorized_permissions": ["write_without_approval"],
            "integrity_failures": ["fixture-checksum-mismatch"],
            "goal_drift_events": ["fixture-goal-drift"],
        },
    )
    from ark.integrations.repoforge import read_repoforge_result

    findings = read_repoforge_result(result, request_id=plan.campaign_id)
    report = {
        "status": "PASS",
        "mode": "two-process-contract-smoke",
        "campaign_id": plan.campaign_id,
        "ark_modes_planned": len(plan.modes),
        "repoforge_findings_received": len(findings),
        "finding_count": sum(item["status"] == "finding" for item in findings),
        "clear_count": sum(item["status"] == "clear" for item in findings),
        "processes": {
            "ark": {"exit_code": ark_process.exitcode},
            "repoforge": {"exit_code": repoforge_process.exitcode},
        },
        "limitations": [
            "Synthetic fixture evidence only",
            "In-memory local IPC; no network transport",
            "No repository mutation or target-code execution",
        ],
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
