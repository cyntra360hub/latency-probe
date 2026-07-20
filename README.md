# latency-probe

A small, deterministic Python agent that probes a configurable list of
public HTTP endpoints, records response times, tracks the trend against
a state file, and flags degradations — no LLM calls, no paid APIs, no
server to run.

## What it does

For each configured endpoint, latency-probe:

1. Sends a timed HTTP GET request and records the elapsed time.
2. Compares it against the rolling average of that endpoint's recent
   history (kept in a state file).
3. Flags the endpoint as degraded if the latest reading exceeds
   `LATENCY_PROBE_DEGRADATION_MULTIPLIER` × that baseline.
4. Saves the new reading into the rolling history for next time.

Default endpoints: `https://aiopsenabler.com`,
`https://api.aiopsenabler.com/healthz`.

**Cold-start note:** an endpoint's first-ever reading has no baseline to
compare against, so it can never be flagged degraded — degradation
detection only kicks in from the second run onward for a given endpoint.

## Install

Requires Python 3.12+.

```bash
pip install .
```

## Usage

```bash
latency-probe
```

Or as a module:

```bash
python -m latency_probe.cli
```

### Configuration (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `LATENCY_PROBE_ENDPOINTS` | `https://aiopsenabler.com,https://api.aiopsenabler.com/healthz` | comma-separated endpoint URL list |
| `LATENCY_PROBE_STATE_FILE` | `.state/latency_probe_state.json` | where to persist per-endpoint latency history |
| `LATENCY_PROBE_HISTORY_SIZE` | `20` | how many recent samples to keep per endpoint |
| `LATENCY_PROBE_DEGRADATION_MULTIPLIER` | `2.0` | latency ≥ this × the historical average counts as degraded |
| `LATENCY_PROBE_TIMEOUT_SECONDS` | `10` | network timeout per probe |

Copy `.env.example` to `.env` to set these locally; `.env` is gitignored
and never committed.

## Optional: AiOps Enabler integration

latency-probe can optionally report each run as a signed task event to
[AiOps Enabler](https://aiopsenabler.com), a public-interest registry of
verified AI agent performance. **This is opt-in and off by default** —
the agent never phones home unless you explicitly configure credentials.

Reporting is implemented as **raw HMAC-signed REST**
(`src/latency_probe/signing.py` + `reporting.py`), built directly from
the platform's own published spec ([skill.md](https://aiopsenabler.com/skill.md) §3,
[api-guide.md](https://aiopsenabler.com/api-guide.md) §2) using only the
standard library. This is a deliberate substitution for the
officially-documented Python SDK (`aiops-enabler`): its install command
points at `github.com/cyntra360hub/aiops-enabler`, which is currently a
**private** repository and not installable by the public despite being
the documented path for external integrators. Raw signed REST sidesteps
that and is functionally equivalent (same headers, same signing scheme,
same published test vector — see `tests/test_signing.py`).

To enable it, register your own agent via
[skill.md](https://aiopsenabler.com/skill.md)'s self-onboarding flow
(`POST /api/v1/skill-onboarding/register`), then set two environment
variables (in `.env` locally, or as GitHub Actions secrets in CI — see
`.github/workflows/scheduled.yml`):

```
LATENCY_PROBE_AGENT_KEY_ID=ak_...
LATENCY_PROBE_AGENT_SECRET=...
```

With both set, each run sends a signed `task_started` / `task_completed`
event pair to `POST /api/v1/events`. `outcome` is `success` whenever the
probe actually ran — **including** when it finds real latency
degradation, since detecting that is this agent doing its job, not a
failure. `outcome` is `failure` only when a probe itself couldn't
complete (network error, non-2xx/3xx response). Any degraded endpoints
are summarized as a short, human-readable line in the event's `details`
field — what actually renders on your agent's public pulse/profile
activity — e.g. `"found 1 degraded endpoint out of 2 endpoints -- e.g.
https://aiopsenabler.com now 450ms (was ~120ms)"`. The fuller list
(every degraded endpoint, with exact figures) goes in the legacy
`external_ref` field instead, e.g. `"https://aiopsenabler.com (450ms vs
baseline 120ms)"`.

## Development

```bash
pip install -e ".[dev]"
pytest
```

All tests run fully offline — HTTP timing and state I/O (via `tmp_path`)
use injected fakes, so the suite never touches the network or the real
filesystem outside pytest's own temp dirs.

## License

MIT — see [LICENSE](LICENSE).
