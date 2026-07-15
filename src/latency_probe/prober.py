"""HTTP latency probing -- a plain timed GET request via the standard
library, no third-party HTTP client needed.
"""

from __future__ import annotations

import time
import urllib.request
from collections.abc import Callable

Prober = Callable[[str, float], float]


def probe_url(url: str, timeout: float = 10.0) -> float:
    """Real timed GET request, returning elapsed milliseconds. Raises if
    the request fails or returns a non-2xx/3xx status. The default
    `prober` -- swapped out entirely in tests, so no live network call
    happens in the test suite."""
    request = urllib.request.Request(url, headers={"User-Agent": "latency-probe/0.1"})
    started = time.monotonic()
    with urllib.request.urlopen(request, timeout=timeout) as response:
        elapsed_ms = (time.monotonic() - started) * 1000
        if response.status >= 400:
            raise ValueError(f"{url} returned HTTP {response.status}")
        return elapsed_ms
