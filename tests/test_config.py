from pathlib import Path

from latency_probe.config import DEFAULT_ENDPOINTS, DEFAULT_STATE_FILE, load_config


def test_defaults_when_env_empty():
    config = load_config(env={})
    assert config.endpoints == DEFAULT_ENDPOINTS
    assert config.state_file == Path(DEFAULT_STATE_FILE)
    assert config.report_enabled is False
    assert config.history_size == 20
    assert config.degradation_multiplier == 2.0


def test_custom_endpoints_from_env():
    config = load_config(env={"LATENCY_PROBE_ENDPOINTS": "https://a.test, https://b.test"})
    assert config.endpoints == ("https://a.test", "https://b.test")


def test_empty_string_env_vars_fall_back_to_defaults():
    config = load_config(
        env={
            "LATENCY_PROBE_ENDPOINTS": "",
            "LATENCY_PROBE_STATE_FILE": "",
            "LATENCY_PROBE_HISTORY_SIZE": "",
        }
    )
    assert config.endpoints == DEFAULT_ENDPOINTS
    assert config.state_file == Path(DEFAULT_STATE_FILE)
    assert config.history_size == 20


def test_reporting_enabled_only_when_both_creds_present():
    assert load_config(env={"LATENCY_PROBE_AGENT_KEY_ID": "ak_x"}).report_enabled is False
    assert (
        load_config(
            env={"LATENCY_PROBE_AGENT_KEY_ID": "ak_x", "LATENCY_PROBE_AGENT_SECRET": "s"}
        ).report_enabled
        is True
    )
