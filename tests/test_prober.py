from latency_probe.prober import probe_url


def test_probe_url_returns_elapsed_ms_via_injected_urlopen(monkeypatch):
    import latency_probe.prober as prober_mod

    class _FakeResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(prober_mod.urllib.request, "urlopen", lambda req, timeout: _FakeResponse())
    elapsed = probe_url("https://example.test", timeout=5.0)
    assert isinstance(elapsed, float)
    assert elapsed >= 0


def test_probe_url_raises_on_error_status(monkeypatch):
    import latency_probe.prober as prober_mod

    class _FakeResponse:
        status = 503

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(prober_mod.urllib.request, "urlopen", lambda req, timeout: _FakeResponse())
    try:
        probe_url("https://example.test", timeout=5.0)
        assert False, "expected ValueError"
    except ValueError as exc:
        assert "503" in str(exc)
