import json
from pathlib import Path

from latency_probe.config import Config
from latency_probe.probe import run_probe

ENDPOINT = "https://example.test"


def test_first_run_establishes_baseline_no_degradation(tmp_path: Path):
    config = Config(endpoints=(ENDPOINT,), state_file=tmp_path / "state.json")
    result = run_probe(config, prober=lambda url, timeout: 100.0)
    check = result.checks[0]
    assert check.ok
    assert check.baseline_ms is None
    assert check.degraded is False
    assert result.outcome == "success"
    assert result.findings_summary is None


def test_second_run_similar_latency_not_degraded(tmp_path: Path):
    state_file = tmp_path / "state.json"
    config = Config(endpoints=(ENDPOINT,), state_file=state_file)
    run_probe(config, prober=lambda url, timeout: 100.0)
    second = run_probe(config, prober=lambda url, timeout: 110.0)
    assert second.checks[0].baseline_ms == 100.0
    assert second.checks[0].degraded is False
    assert second.outcome == "success"


def test_second_run_much_slower_is_degraded_but_still_success(tmp_path: Path):
    state_file = tmp_path / "state.json"
    config = Config(endpoints=(ENDPOINT,), state_file=state_file, degradation_multiplier=2.0)
    run_probe(config, prober=lambda url, timeout: 100.0)
    second = run_probe(config, prober=lambda url, timeout: 250.0)

    check = second.checks[0]
    assert check.degraded is True
    assert check.baseline_ms == 100.0
    # Detecting real degradation is a successful detection, not a tool failure.
    assert second.outcome == "success"
    assert second.findings_summary == (
        "found 1 degraded endpoint out of 1 endpoint -- e.g. https://example.test now 250ms (was ~100ms)"
    )
    assert second.technical_summary == "https://example.test (250ms vs baseline 100ms)"


def test_probe_failure_is_failure_outcome(tmp_path: Path):
    config = Config(endpoints=(ENDPOINT,), state_file=tmp_path / "state.json")

    def failing_prober(url, timeout):
        raise TimeoutError("connection timed out")

    result = run_probe(config, prober=failing_prober)
    assert not result.checks[0].ok
    assert result.has_errors
    assert result.outcome == "failure"


def test_history_is_capped_at_history_size(tmp_path: Path):
    state_file = tmp_path / "state.json"
    config = Config(endpoints=(ENDPOINT,), state_file=state_file, history_size=3)
    for i in range(5):
        run_probe(config, prober=lambda url, timeout, i=i: float(i))
    saved = json.loads(state_file.read_text())
    assert len(saved[ENDPOINT]) == 3
    assert saved[ENDPOINT] == [2.0, 3.0, 4.0]


def test_multiple_endpoints_are_independent(tmp_path: Path):
    config = Config(endpoints=("https://a.test", "https://b.test"), state_file=tmp_path / "state.json")

    def prober(url, timeout):
        return 50.0 if "a.test" in url else 200.0

    result = run_probe(config, prober=prober)
    assert len(result.checks) == 2
    by_endpoint = {c.endpoint: c for c in result.checks}
    assert by_endpoint["https://a.test"].latency_ms == 50.0
    assert by_endpoint["https://b.test"].latency_ms == 200.0
