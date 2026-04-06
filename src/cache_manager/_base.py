import sys
import threading
from typing import Any, Self

from cache_manager._stats import CacheStats


class BaseCache:
    """Shared implementation for all cache classes.

    Subclasses must override ``_evict()`` and ``get()`` / ``set()``.
    All public methods are thread-safe via a single ``threading.RLock``.
    """

    def __init__(
        self,
        max_size: int = 128,
        max_memory_bytes: int | None = None,
    ) -> None:
        if max_size < 1:
            raise ValueError("max_size must be >= 1")
        if max_memory_bytes is not None and max_memory_bytes < 1:
            raise ValueError("max_memory_bytes must be >= 1")

        self.max_size = max_size
        self.max_memory_bytes = max_memory_bytes

        self._lock = threading.RLock()
        self._hits: int = 0
        self._misses: int = 0
        self._evictions: int = 0
        self._memory_bytes: int = 0
        self._store: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # Internal helpers (must be called with lock held)
    # ------------------------------------------------------------------

    def _item_size(self, key: str, value: Any) -> int:
        return sys.getsizeof(key) + sys.getsizeof(value)

    def _should_evict(self) -> bool:
        if len(self._store) >= self.max_size:
            return True
        if self.max_memory_bytes is not None and self._memory_bytes >= self.max_memory_bytes:
            return True
        return False

    def _evict(self) -> None:
        raise NotImplementedError

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get(self, key: str, default: Any = None) -> Any:
        raise NotImplementedError

    def set(self, key: str, value: Any) -> None:
        raise NotImplementedError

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

    def stats(self) -> CacheStats:
        with self._lock:
            return CacheStats(
                hits=self._hits,
                misses=self._misses,
                evictions=self._evictions,
                current_items=len(self._store),
                current_memory_bytes=self._memory_bytes,
            )

    def keys(self) -> list[str]:
        with self._lock:
            return list(self._store.keys())

    def items(self) -> list[tuple[str, Any]]:
        with self._lock:
            return list(self._store.items())

    def __len__(self) -> int:
        with self._lock:
            return len(self._store)

    def __contains__(self, key: object) -> bool:
        with self._lock:
            return key in self._store

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}("
            f"max_size={self.max_size}, "
            f"max_memory_bytes={self.max_memory_bytes}, "
            f"current_items={len(self)})"
        )
