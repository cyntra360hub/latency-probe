"""latency-probe command-line entry point."""

from __future__ import annotations

import sys
import time

from latency_probe.config import load_config
from latency_probe.probe import ProbeResult, run_probe
from latency_probe.reporting import report_run


def _print_report(result: ProbeResult) -> None:
    for check in result.checks:
        if not check.ok:
            print(f"[ERROR] {check.endpoint}: {check.error}")
            continue
        label = "DEGRADED" if check.degraded else "OK"
        baseline = f", baseline {check.baseline_ms:.0f}ms" if check.baseline_ms is not None else ""
        print(f"[{label}] {check.endpoint}: {check.latency_ms:.0f}ms{baseline}")
    print()
    print(f"Overall: outcome={result.outcome}")


def main() -> int:
    run_started = time.monotonic()
    config = load_config()
    result = run_probe(config)
    _print_report(result)

    if config.report_enabled:
        try:
            report_run(config, result, run_started=run_started)
            print("Reported run to AiOps Enabler.")
        except Exception as exc:  # noqa: BLE001
            print(f"AiOps Enabler reporting failed (non-fatal): {exc}", file=sys.stderr)
    else:
        print("AiOps Enabler reporting disabled (no credentials configured).")

    return 1 if result.has_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
