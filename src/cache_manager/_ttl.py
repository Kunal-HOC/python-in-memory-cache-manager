import threading
import time
from typing import Any

from cache_manager._lru import LRUCache


class TTLCache(LRUCache):
    """Time-To-Live cache built on top of LRU ordering.

    Entries automatically expire after ``default_ttl`` seconds (measured with
    ``time.monotonic()``). Expiry is checked lazily on every ``get`` call.
    An optional background sweeper daemon thread can be enabled to eagerly
    reclaim expired entries even if they are never accessed again.

    Args:
        max_size:        Maximum number of entries (default 128).
        max_memory_bytes: Maximum total memory in bytes (optional).
        default_ttl:     Seconds until an entry expires (default 300).
        ttl_sweep:       Start a background sweeper thread (default False).
        sweep_interval:  How often the sweeper runs in seconds (default 60).
    """

    def __init__(
        self,
        max_size: int = 128,
        max_memory_bytes: int | None = None,
        default_ttl: float = 300.0,
        ttl_sweep: bool = False,
        sweep_interval: float = 60.0,
    ) -> None:
        if default_ttl <= 0:
            raise ValueError("default_ttl must be > 0")
        super().__init__(max_size, max_memory_bytes)
        self.default_ttl = default_ttl
        self._expiry: dict[str, float] = {}

        if ttl_sweep:
            t = threading.Thread(
                target=self._sweep_loop,
                args=(sweep_interval,),
                daemon=True,
                name="cache-ttl-sweeper",
            )
            t.start()

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _sweep_loop(self, interval: float) -> None:
        while True:
            time.sleep(interval)
            self._sweep()

    def _sweep(self) -> None:
        now = time.monotonic()
        with self._lock:
            expired = [k for k, exp in self._expiry.items() if now >= exp]
            for key in expired:
                self._expire_key(key)

    def _expire_key(self, key: str) -> None:
        """Remove an expired entry. Must be called with ``self._lock`` held."""
        if key in self._store:
            value = self._store.pop(key)
            self._memory_bytes -= self._item_size(key, value)
            self._expiry.pop(key, None)
            self._evictions += 1

    def _evict(self) -> None:
        """LRU eviction — also cleans up the expiry dict."""
        if self._store:
            evicted_key, evicted_value = self._store.popitem(last=False)
            self._memory_bytes -= self._item_size(evicted_key, evicted_value)
            self._expiry.pop(evicted_key, None)
            self._evictions += 1

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            # Lazy expiry check before serving the value
            if key in self._expiry and time.monotonic() >= self._expiry[key]:
                self._expire_key(key)
            if key not in self._store:
                self._misses += 1
                return default
            self._store.move_to_end(key)
            self._hits += 1
            return self._store[key]

    def set(self, key: str, value: Any, ttl: float | None = None) -> None:
        """Store a value with an optional per-entry TTL override.

        Args:
            key:   Cache key.
            value: Value to store.
            ttl:   Seconds until expiry. Falls back to ``default_ttl`` if omitted.
        """
        effective_ttl = ttl if ttl is not None else self.default_ttl
        with self._lock:
            super().set(key, value)
            self._expiry[key] = time.monotonic() + effective_ttl

    def delete(self, key: str) -> bool:
        with self._lock:
            self._expiry.pop(key, None)
            return super().delete(key)

    def clear(self) -> None:
        with self._lock:
            super().clear()
            self._expiry.clear()
