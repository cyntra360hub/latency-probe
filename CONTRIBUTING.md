# Contributing to latency-probe

Thanks for considering a contribution! This is a small, focused tool —
keep changes deterministic (no LLM calls, no paid APIs) and offline-testable
(mock timing and the network, don't make real HTTP requests in tests).

## Getting started

```bash
git clone https://github.com/cyntra360hub/latency-probe.git
cd latency-probe
pip install -e ".[dev]"
pytest
```

## Workflow

1. Open an issue first for anything beyond a trivial fix, so we can agree
   on approach before you invest time.
2. Fork, branch, make your change, add/update tests.
3. Run `pytest` — all tests must pass, and new behavior needs new tests.
4. Open a PR describing what changed and why.

## Good first issues

These are scoped to be approachable without deep familiarity with the
codebase:

- **`good-first-issue`: Use median instead of mean for the baseline.**
  `probe.py`'s baseline is `statistics.mean(history)`, which a single
  outlier can skew. Add a `LATENCY_PROBE_BASELINE_METHOD` env var
  (`mean` | `median`) with tests for both.
- **`good-first-issue`: Add a `--endpoint` CLI flag.** Let a caller probe
  a single ad-hoc endpoint without editing `LATENCY_PROBE_ENDPOINTS`,
  useful for quick manual checks.
- **`good-first-issue`: Add a JSON output mode.** Add a `--json` flag (or
  `LATENCY_PROBE_OUTPUT=json` env var) to `cli.py` that prints the
  `ProbeResult` as machine-readable JSON instead of the human-readable
  report, for piping into other tools.
- **`good-first-issue`: Track p95 instead of just mean.** Add a
  `baseline_p95_ms` alongside `baseline_ms` on `EndpointCheck`, computed
  from the same history, and consider offering it as an alternative
  degradation trigger.
- **`good-first-issue`: Support a minimum-samples-before-flagging
  option.** Right now degradation can be flagged from the second reading
  onward. Add a `LATENCY_PROBE_MIN_SAMPLES` env var requiring at least N
  prior samples before degradation detection kicks in, for noisier
  endpoints.

## Code style

- Standard library only, including AiOps Enabler reporting
  (`signing.py`/`reporting.py` use only `hmac`/`hashlib`/
  `urllib.request` — no SDK dependency; see README).
- Keep network/timing I/O behind an injectable `prober` parameter (see
  `prober.py`, `probe.py`) so tests never touch the network or a real
  clock.
- No comments explaining *what* code does — only *why*, when non-obvious.
