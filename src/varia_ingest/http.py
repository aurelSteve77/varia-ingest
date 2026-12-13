"""A polite HTTP client: declared User-Agent, rate limiting, retries and an on-disk cache."""

from __future__ import annotations

import hashlib
import threading
import time
from pathlib import Path

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential


class RateLimiter:
    """Allow at most ``rate`` calls per second across threads."""

    def __init__(self, rate: float) -> None:
        if rate <= 0:
            raise ValueError("rate must be positive")
        self.min_interval = 1.0 / rate
        self._last = 0.0
        self._lock = threading.Lock()

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            delay = self._last + self.min_interval - now
            if delay > 0:
                time.sleep(delay)
            self._last = time.monotonic()


class PoliteClient:
    def __init__(
        self,
        user_agent: str,
        cache_dir: Path,
        rate: float = 8.0,
        timeout: float = 60.0,
    ) -> None:
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.limiter = RateLimiter(rate)
        self.client = httpx.Client(
            headers={"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"},
            timeout=timeout,
            follow_redirects=True,
        )

    def _cache_path(self, url: str) -> Path:
        return self.cache_dir / hashlib.sha256(url.encode()).hexdigest()

    @retry(
        retry=retry_if_exception_type(httpx.HTTPError),
        wait=wait_exponential(multiplier=1, max=60),
        stop=stop_after_attempt(5),
        reraise=True,
    )
    def _fetch(self, url: str) -> bytes:
        self.limiter.wait()
        response = self.client.get(url)
        response.raise_for_status()
        return response.content

    def get_bytes(self, url: str, *, use_cache: bool = True) -> bytes:
        """Return the body of ``url``, from the cache when available."""
        path = self._cache_path(url)
        if use_cache and path.exists():
            return path.read_bytes()
        content = self._fetch(url)
        path.write_bytes(content)
        return content

    def close(self) -> None:
        self.client.close()
