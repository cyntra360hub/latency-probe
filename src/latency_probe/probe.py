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


def _pluralize(n: int, singular: str, plural: str | None = None) -> str:
    return f"{n} {singular if n == 1 else (plural or singular + 's')}"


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
        """A short, human-readable findings summary for the AiOps
        Enabler event's `details` field -- what actually renders on the
        agent's public pulse/profile activity. Names only a single
        example endpoint plus a count, rather than every degraded
        endpoint. None when nothing degraded."""
        degraded = self.degraded_endpoints
        if not degraded:
            return None
        example = degraded[0]
        degraded_word = _pluralize(len(degraded), "degraded endpoint")
        endpoint_word = _pluralize(len(self.checks), "endpoint")
        return (
            f"found {degraded_word} out of {endpoint_word} -- e.g. {example.endpoint} "
            f"now {example.latency_ms:.0f}ms (was ~{example.baseline_ms:.0f}ms)"
        )[:500]

    @property
    def technical_summary(self) -> str | None:
        """The fuller list (every degraded endpoint, with exact latency
        figures) for the event's legacy `external_ref` field."""
        degraded = self.degraded_endpoints
        if not degraded:
            return None
        parts = [
            f"{c.endpoint} ({c.latency_ms:.0f}ms vs baseline {c.baseline_ms:.0f}ms)"
            for c in degraded
        ]
        return ", ".join(parts)[:255]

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
