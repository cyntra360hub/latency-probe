"""Orchestrates a single probe cycle: time each configured endpoint,
compare against its rolling baseline in the state file, flag
degradations, then update the state file.

Cold-start note: an endpoint's first-ever reading has no prior samples
to average into a baseline, so it can never be flagged "degraded" --
there's nothing to degrade relative to yet. Degradation detection only
kicks in from the second run onward for a given endpoint.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass

from latency_probe.config import Config
from latency_probe.prober import Prober, probe_url
from latency_probe.state import load_state, save_state


@dataclass(frozen=True)
class EndpointCheck:
    endpoint: str
    ok: bool
    error: str | None
    latency_ms: float | None = None
    baseline_ms: float | None = None
    degraded: bool = False


@dataclass(frozen=True)
class ProbeResult:
    checks: tuple[EndpointCheck, ...]

    @property
    def has_errors(self) -> bool:
        """True only when an endpoint's probe itself failed (network
        error, non-2xx/3xx response) -- as opposed to a successful probe
        that found real latency degradation, which is this agent doing
        its job."""
        return any(not c.ok for c in self.checks)

    @property
    def degraded_endpoints(self) -> tuple[EndpointCheck, ...]:
        return tuple(c for c in self.checks if c.degraded)

    @property
    def findings_summary(self) -> str | None:
        """A compact, human-readable summary of any degraded endpoints,
        for the AiOps Enabler event's `external_ref` field (the only
        freeform field the events API offers). None when nothing
        degraded."""
        degraded = self.degraded_endpoints
        if not degraded:
            return None
        parts = [
            f"{c.endpoint} ({c.latency_ms:.0f}ms vs baseline {c.baseline_ms:.0f}ms)"
            for c in degraded
        ]
        return (
            f"swept {len(self.checks)} endpoint(s) -- {len(degraded)} degraded: "
            + ", ".join(parts)
        )[:255]

    @property
    def outcome(self) -> str:
        """Maps to the AiOps Enabler `task_completed` outcome enum
        (success | failure). `failure` is reserved for a probe itself
        erroring out (see `has_errors`); a completed probe that *found*
        real degradation is still `success` -- detection is this agent
        doing its job, and the findings are reported via `external_ref`
        (see `findings_summary`), not via a non-success outcome."""
        return "failure" if self.has_errors else "success"


def run_probe(config: Config, prober: Prober = probe_url) -> ProbeResult:
    state = load_state(config.state_file)
    checks: list[EndpointCheck] = []

    for endpoint in config.endpoints:
        try:
            latency_ms = prober(endpoint, config.timeout_seconds)
        except Exception as exc:  # noqa: BLE001 - any probe failure is an endpoint error
            checks.append(EndpointCheck(endpoint=endpoint, ok=False, error=str(exc)))
            continue

        history = state.get(endpoint, [])
        baseline_ms = statistics.mean(history) if history else None
        degraded = baseline_ms is not None and latency_ms > baseline_ms * config.degradation_multiplier

        new_history = (history + [latency_ms])[-config.history_size :]
        state[endpoint] = new_history

        checks.append(
            EndpointCheck(
                endpoint=endpoint,
                ok=True,
                error=None,
                latency_ms=latency_ms,
                baseline_ms=baseline_ms,
                degraded=degraded,
            )
        )

    save_state(config.state_file, state)
    return ProbeResult(checks=tuple(checks))
