"""py-cache-manager — thread-safe in-memory cache with multiple eviction policies.

Quickstart::

    from cache_manager import LRUCache

    cache = LRUCache(max_size=1000)
    cache.set("user:1", {"name": "Alice"})
    user = cache.get("user:1")
    print(cache.stats().model_dump_json(indent=2))

Available cache classes:

* :class:`LRUCache`  — Least Recently Used
* :class:`FIFOCache` — First In First Out
* :class:`LFUCache`  — Least Frequently Used
* :class:`TTLCache`  — Time-To-Live (expiry-based)

Web dashboard (requires ``pip install "py-cache-manager[dashboard]"``)::

    from cache_manager import CacheDashboard

    dashboard = CacheDashboard()
    dashboard.register("users", cache)
    dashboard.run(port=8080)         # open http://127.0.0.1:8080
"""

from cache_manager._fifo import FIFOCache
from cache_manager._lfu import LFUCache
from cache_manager._lru import LRUCache
from cache_manager._protocol import CacheProtocol
from cache_manager._stats import CacheStats
from cache_manager._ttl import TTLCache
from cache_manager.dashboard import CacheDashboard

__all__ = [
    "LRUCache",
    "FIFOCache",
    "LFUCache",
    "TTLCache",
    "CacheStats",
    "CacheProtocol",
    "CacheDashboard",
]
