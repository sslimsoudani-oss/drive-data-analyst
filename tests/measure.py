from __future__ import annotations

import json
import sqlite3
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
RAW = EVIDENCE / "raw"
RAW.mkdir(parents=True, exist_ok=True)
REPETITIONS = 5
LOG: list[dict[str, Any]] = []


def recoil(db: Path, *args: str) -> list[str]:
    return [sys.executable, "-m", "recoil", "--db", str(db), *args]


def baseline(db: Path, *args: str) -> list[str]:
    return [sys.executable, "-m", "recoil.baseline", "--db", str(db), *args]


def run(command: list[str], expected: int | None = 0) -> subprocess.CompletedProcess[str]:
    completed = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    LOG.append(
        {
            "command": command,
            "exit_code": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }
    )
    if expected is not None and completed.returncode != expected:
        raise AssertionError(f"command {command} returned {completed.returncode}: {completed.stderr}")
    return completed


def measured(command: list[str], expected: int = 0) -> dict[str, Any]:
    wrapper = [sys.executable, str(ROOT / "tests" / "measured_run.py"), *command]
    completed = run(wrapper, expected=0)
    result = json.loads(completed.stdout)
    LOG.append({"measured_result": result})
    if result["exit_code"] != expected:
        raise AssertionError(f"measured command returned {result['exit_code']}: {result['stderr']}")
    return result


def status_recoil(db: Path, task: str) -> dict[str, Any]:
    return json.loads(run(recoil(db, "status", "--tenant", "acme", "--task", task)).stdout)


def status_baseline(db: Path, task: str) -> dict[str, Any]:
    return json.loads(run(baseline(db, "status", "--tenant", "acme", "--task", task)).stdout)


def setup_recoil(directory: str, task: str) -> tuple[Path, str]:
    db = Path(directory) / f"{task}.db"
    run(recoil(db, "init"))
    run(recoil(db, "demo", "--tenant", "acme", "--task", task, "--crash-after", "3"), expected=70)
    planned = json.loads(run(recoil(db, "plan", "--tenant", "acme", "--task", task, "--mode", "rollback")).stdout)
    return db, planned["plan_id"]


def setup_baseline(directory: str, task: str) -> Path:
    db = Path(directory) / f"{task}.db"
    run(baseline(db, "init"))
    run(baseline(db, "run", "--tenant", "acme", "--task", task, "--crash-after", "3"), expected=70)
    return db


def reversal_count(state: dict[str, Any]) -> int:
    return len([entry for entry in state["domain_state"]["ledger"] if entry["entry_type"] == "reversal"])


def main() -> int:
    functional: dict[str, dict[str, int]] = {
        "happy_path_correct": {"RECOIL": 0, "baseline": 0},
        "interrupted_rollback_correct": {"RECOIL": 0, "baseline": 0},
        "duplicate_recovery_idempotent": {"RECOIL": 0, "baseline": 0},
        "tamper_detected": {"RECOIL": 0, "baseline": 0},
        "evidence_chain_valid": {"RECOIL": 0, "baseline": 0},
    }
    recovery_metrics: dict[str, list[dict[str, Any]]] = {"RECOIL": [], "baseline": []}
    with tempfile.TemporaryDirectory() as directory:
        recoil_happy = Path(directory) / "recoil-happy.db"
        run(recoil(recoil_happy, "init"))
        run(recoil(recoil_happy, "demo", "--tenant", "acme", "--task", "happy"))
        recoil_state = status_recoil(recoil_happy, "happy")
        functional["happy_path_correct"]["RECOIL"] = int(recoil_state["domain_state"]["refund_status"] == "notified")
        recoil_evidence = json.loads(run(recoil(recoil_happy, "verify", "--tenant", "acme", "--task", "happy")).stdout)
        functional["evidence_chain_valid"]["RECOIL"] = int(recoil_evidence["valid"] and recoil_evidence["count"] > 0)

        baseline_happy = Path(directory) / "baseline-happy.db"
        run(baseline(baseline_happy, "init"))
        run(baseline(baseline_happy, "run", "--tenant", "acme", "--task", "happy"))
        baseline_state = status_baseline(baseline_happy, "happy")
        functional["happy_path_correct"]["baseline"] = int(baseline_state["domain_state"]["refund_status"] == "notified")
        baseline_verify = run(baseline(baseline_happy, "verify"), expected=4)
        functional["evidence_chain_valid"]["baseline"] = 0
        LOG.append({"baseline_verify_unsupported": baseline_verify.stdout})

        for index in range(REPETITIONS):
            recoil_db, plan_id = setup_recoil(directory, f"recoil-recovery-{index}")
            recoil_metric = measured(
                recoil(
                    recoil_db,
                    "apply",
                    "--tenant",
                    "acme",
                    "--task",
                    f"recoil-recovery-{index}",
                    "--plan",
                    plan_id,
                    "--approve",
                )
            )
            recoil_state = status_recoil(recoil_db, f"recoil-recovery-{index}")
            if index == 0:
                functional["interrupted_rollback_correct"]["RECOIL"] = int(
                    recoil_state["status"] == "rolled_back" and reversal_count(recoil_state) == 1
                )
            repeated = measured(
                recoil(
                    recoil_db,
                    "apply",
                    "--tenant",
                    "acme",
                    "--task",
                    f"recoil-recovery-{index}",
                    "--plan",
                    plan_id,
                    "--approve",
                )
            )
            if index == 0:
                repeated_state = status_recoil(recoil_db, f"recoil-recovery-{index}")
                functional["duplicate_recovery_idempotent"]["RECOIL"] = int(
                    repeated["exit_code"] == 0 and reversal_count(repeated_state) == 1
                )
            recovery_metrics["RECOIL"].append(recoil_metric)

            baseline_db = setup_baseline(directory, f"baseline-recovery-{index}")
            baseline_metric = measured(
                baseline(baseline_db, "rollback", "--tenant", "acme", "--task", f"baseline-recovery-{index}")
            )
            baseline_state = status_baseline(baseline_db, f"baseline-recovery-{index}")
            if index == 0:
                functional["interrupted_rollback_correct"]["baseline"] = int(
                    baseline_state["domain_state"]["refund_status"] == "reversed"
                    and reversal_count(baseline_state) == 1
                )
            measured(
                baseline(baseline_db, "rollback", "--tenant", "acme", "--task", f"baseline-recovery-{index}")
            )
            if index == 0:
                repeated_state = status_baseline(baseline_db, f"baseline-recovery-{index}")
                functional["duplicate_recovery_idempotent"]["baseline"] = int(
                    reversal_count(repeated_state) == 1
                )
            recovery_metrics["baseline"].append(baseline_metric)

        tamper_db = Path(directory) / "tamper.db"
        run(recoil(tamper_db, "init"))
        run(recoil(tamper_db, "demo", "--tenant", "acme", "--task", "tamper", "--crash-after", "2"), expected=70)
        conn = sqlite3.connect(tamper_db)
        conn.execute(
            "UPDATE evidence SET body_json = ? WHERE tenant = ? AND task_id = ? AND seq = 2",
            (json.dumps({"tampered": True}), "acme", "tamper"),
        )
        conn.commit()
        conn.close()
        tamper_result = measured(
            recoil(tamper_db, "verify", "--tenant", "acme", "--task", "tamper"), expected=6
        )
        functional["tamper_detected"]["RECOIL"] = int(tamper_result["exit_code"] == 6)
        functional["tamper_detected"]["baseline"] = 0

    def summary(metrics: list[dict[str, Any]]) -> dict[str, float]:
        return {
            "mean_elapsed_seconds": statistics.mean(m["elapsed_seconds"] for m in metrics),
            "mean_cpu_seconds": statistics.mean(
                m["user_cpu_seconds"] + m["system_cpu_seconds"] for m in metrics
            ),
            "max_peak_rss_kib": max(m["peak_rss_kib"] for m in metrics),
        }

    recoil_summary = summary(recovery_metrics["RECOIL"])
    baseline_summary = summary(recovery_metrics["baseline"])
    deltas = {
        "elapsed_seconds_RECOIL_minus_baseline": recoil_summary["mean_elapsed_seconds"]
        - baseline_summary["mean_elapsed_seconds"],
        "cpu_seconds_RECOIL_minus_baseline": recoil_summary["mean_cpu_seconds"]
        - baseline_summary["mean_cpu_seconds"],
        "peak_rss_kib_RECOIL_minus_baseline": recoil_summary["max_peak_rss_kib"]
        - baseline_summary["max_peak_rss_kib"],
    }
    result = {
        "evidence_label": "FAIT_VERIFIE for local measurements; competitive superiority UNVERIFIED",
        "baseline_comparator": "manual SQL rollback runbook in recoil/baseline.py",
        "repetitions": REPETITIONS,
        "functional_scenario_pass": functional,
        "recovery_latency_cpu_memory": {
            "RECOIL": recoil_summary,
            "baseline": baseline_summary,
            "deltas": deltas,
        },
        "human_review_effort": {
            "RECOIL": "one explicit --approve flag per plan; manual cognitive effort not measured",
            "baseline": "manual SQL runbook; cognitive effort not measured",
            "label": "NON_TESTE",
        },
        "raw_log": "evidence/raw/measurements.log",
    }
    (EVIDENCE / "measurements.json").write_text(json.dumps(result, indent=2, sort_keys=True), encoding="utf-8")
    with (RAW / "measurements.log").open("w", encoding="utf-8") as handle:
        for entry in LOG:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")
    lines = [
        "# Baseline comparison",
        "",
        "Baseline: manual SQL rollback runbook (`recoil/baseline.py`). All values below are local measurements, not customer evidence.",
        "",
        "## Functional scenarios",
        "",
        "| Scenario | RECOIL | Baseline |",
        "|---|---:|---:|",
    ]
    for name, values in functional.items():
        lines.append(f"| {name} | {values['RECOIL']} | {values['baseline']} |")
    lines.extend(
        [
            "",
            "## Recovery measurements (5 fresh runs each)",
            "",
            "| Metric | RECOIL | Baseline | Delta (RECOIL - baseline) |",
            "|---|---:|---:|---:|",
            f"| Mean elapsed seconds | {recoil_summary['mean_elapsed_seconds']:.6f} | {baseline_summary['mean_elapsed_seconds']:.6f} | {deltas['elapsed_seconds_RECOIL_minus_baseline']:.6f} |",
            f"| Mean CPU seconds | {recoil_summary['mean_cpu_seconds']:.6f} | {baseline_summary['mean_cpu_seconds']:.6f} | {deltas['cpu_seconds_RECOIL_minus_baseline']:.6f} |",
            f"| Max peak RSS KiB | {recoil_summary['max_peak_rss_kib']} | {baseline_summary['max_peak_rss_kib']} | {deltas['peak_rss_kib_RECOIL_minus_baseline']} |",
            "",
            "Human review effort: NON_TESTE. RECOIL exposes one explicit approval flag; cognitive effort is not observable.",
            "",
            "Competitive superiority against external products: UNVERIFIED.",
            "",
        ]
    )
    (EVIDENCE / "baseline-comparison.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
