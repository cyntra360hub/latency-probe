"""Configuration for latency-probe, sourced from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_ENDPOINTS = (
    "https://aiopsenabler.com",
    "https://api.aiopsenabler.com/healthz",
)
DEFAULT_STATE_FILE = ".state/latency_probe_state.json"
DEFAULT_TIMEOUT_SECONDS = 10.0
DEFAULT_HISTORY_SIZE = 20
DEFAULT_DEGRADATION_MULTIPLIER = 2.0


@dataclass(frozen=True)
class Config:
    endpoints: tuple[str, ...] = DEFAULT_ENDPOINTS
    state_file: Path = Path(DEFAULT_STATE_FILE)
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
    history_size: int = DEFAULT_HISTORY_SIZE
    degradation_multiplier: float = DEFAULT_DEGRADATION_MULTIPLIER
    report_enabled: bool = False
    agent_key_id: str | None = None
    agent_secret: str | None = None
    base_url: str = "https://api.aiopsenabler.com"


def load_config(env: dict[str, str] | None = None) -> Config:
    """Build a Config from environment variables (or an injected mapping,
    for tests). Reporting is opt-in: it only turns on when both
    LATENCY_PROBE_AGENT_KEY_ID and LATENCY_PROBE_AGENT_SECRET are set.
    An explicitly empty env var is treated the same as an unset one (see
    the other agents' config.py modules for why)."""
    source = env if env is not None else os.environ

    raw_endpoints = (source.get("LATENCY_PROBE_ENDPOINTS") or "").strip()
    endpoints = (
        tuple(e.strip() for e in raw_endpoints.split(",") if e.strip())
        if raw_endpoints
        else DEFAULT_ENDPOINTS
    )

    state_file = Path(source.get("LATENCY_PROBE_STATE_FILE") or DEFAULT_STATE_FILE)
    timeout_seconds = float(
        source.get("LATENCY_PROBE_TIMEOUT_SECONDS") or DEFAULT_TIMEOUT_SECONDS
    )
    history_size = int(source.get("LATENCY_PROBE_HISTORY_SIZE") or DEFAULT_HISTORY_SIZE)
    degradation_multiplier = float(
        source.get("LATENCY_PROBE_DEGRADATION_MULTIPLIER") or DEFAULT_DEGRADATION_MULTIPLIER
    )

    key_id = source.get("LATENCY_PROBE_AGENT_KEY_ID") or None
    secret = source.get("LATENCY_PROBE_AGENT_SECRET") or None
    base_url = source.get("LATENCY_PROBE_BASE_URL") or "https://api.aiopsenabler.com"

    return Config(
        endpoints=endpoints,
        state_file=state_file,
        timeout_seconds=timeout_seconds,
        history_size=history_size,
        degradation_multiplier=degradation_multiplier,
        report_enabled=bool(key_id and secret),
        agent_key_id=key_id,
        agent_secret=secret,
        base_url=base_url,
    )
