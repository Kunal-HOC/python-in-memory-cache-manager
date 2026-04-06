from collections import OrderedDict
from typing import Any

from cache_manager._base import BaseCache


class LRUCache(BaseCache):
    """Least-Recently-Used cache.

    On capacity overflow the entry that was accessed least recently is evicted.
    Both ``get`` and ``set`` count as accesses and refresh recency.
    All operations are O(1) via ``collections.OrderedDict``.
    """

    def __init__(
        self,
        max_size: int = 128,
        max_memory_bytes: int | None = None,
    ) -> None:
        super().__init__(max_size, max_memory_bytes)
        self._store: OrderedDict[str, Any] = OrderedDict()

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _evict(self) -> None:
        if self._store:
            evicted_key, evicted_value = self._store.popitem(last=False)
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
            self._store.move_to_end(key)
            self._hits += 1
            return self._store[key]

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            if key in self._store:
                old_value = self._store[key]
                self._memory_bytes -= self._item_size(key, old_value)
            else:
                while self._should_evict():
                    self._evict()
            self._store[key] = value
            self._store.move_to_end(key)
            self._memory_bytes += self._item_size(key, value)

    def delete(self, key: str) -> bool:
        with self._lock:
            if key not in self._store:
                return False
            value = self._store.pop(key)
            self._memory_bytes -= self._item_size(key, value)
            return True

    def clear(self) -> None:
        with self._lock:
            self._store.clear()
            self._memory_bytes = 0

    def items(self) -> list[tuple[str, Any]]:
        with self._lock:
            return list(self._store.items())
