from pathlib import Path

from latency_probe.state import load_state, save_state


def test_load_state_missing_file_returns_empty(tmp_path: Path):
    assert load_state(tmp_path / "nope.json") == {}


def test_save_then_load_roundtrips(tmp_path: Path):
    path = tmp_path / "state.json"
    state = {"https://example.test": [120.5, 130.2]}
    save_state(path, state)
    assert load_state(path) == state


def test_save_creates_parent_directories(tmp_path: Path):
    path = tmp_path / "nested" / "dir" / "state.json"
    save_state(path, {"https://example.test": [100.0]})
    assert path.exists()
