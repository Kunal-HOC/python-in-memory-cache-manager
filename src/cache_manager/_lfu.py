from collections import OrderedDict
from typing import Any

from cache_manager._base import BaseCache


class LFUCache(BaseCache):
    """Least-Frequently-Used cache.

    On capacity overflow the entry with the lowest access frequency is evicted.
    Ties are broken by insertion/access order (oldest first).
    All operations are O(1) using three coordinated data structures:

    * ``_store``    — key → value
    * ``_freq``     — key → access frequency
    * ``_freq_map`` — frequency → ordered set of keys (insertion order = tie-breaker)
    * ``_min_freq`` — current minimum frequency for O(1) eviction lookup
    """

    def __init__(
        self,
        max_size: int = 128,
        max_memory_bytes: int | None = None,
    ) -> None:
        super().__init__(max_size, max_memory_bytes)
        self._freq: dict[str, int] = {}
        self._freq_map: dict[int, OrderedDict[str, None]] = {}
        self._min_freq: int = 0

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _increment_freq(self, key: str) -> None:
        f = self._freq[key]
        self._freq[key] = f + 1
        self._freq_map[f].pop(key)
        if not self._freq_map[f]:
            del self._freq_map[f]
            if self._min_freq == f:
                self._min_freq = f + 1
        self._freq_map.setdefault(f + 1, OrderedDict())[key] = None

    def _evict(self) -> None:
        if not self._store:
            return
        bucket = self._freq_map.get(self._min_freq)
        if not bucket:
            return
        evicted_key, _ = next(iter(bucket.items()))
        bucket.pop(evicted_key)
        if not bucket:
            del self._freq_map[self._min_freq]
        evicted_value = self._store.pop(evicted_key)
        del self._freq[evicted_key]
        self._memory_bytes -= self._item_size(evicted_key, evicted_value)
        self._evictions += 1

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            if key not in self._store:
                self._misses += 1
                return default
            self._increment_freq(key)
            self._hits += 1
            return self._store[key]

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            if key in self._store:
                old_value = self._store[key]
                self._memory_bytes -= self._item_size(key, old_value)
                self._store[key] = value
                self._memory_bytes += self._item_size(key, value)
                self._increment_freq(key)
            else:
                while self._should_evict():
                    self._evict()
                self._store[key] = value
                self._freq[key] = 1
                self._freq_map.setdefault(1, OrderedDict())[key] = None
                self._min_freq = 1
                self._memory_bytes += self._item_size(key, value)

    def delete(self, key: str) -> bool:
        with self._lock:
            if key not in self._store:
                return False
            value = self._store.pop(key)
            f = self._freq.pop(key)
            self._freq_map[f].pop(key)
            if not self._freq_map[f]:
                del self._freq_map[f]
            self._memory_bytes -= self._item_size(key, value)
            return True

    def clear(self) -> None:
        with self._lock:
            self._store.clear()
            self._freq.clear()
            self._freq_map.clear()
            self._min_freq = 0
            self._memory_bytes = 0
