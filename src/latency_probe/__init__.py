"""latency-probe: probes public endpoints, records response times,
tracks trend vs a state file, and flags degradations."""

from latency_probe.probe import ProbeResult, run_probe

__all__ = ["ProbeResult", "run_probe"]
__version__ = "0.1.0"
