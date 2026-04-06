import threading

from cache_manager._protocol import CacheProtocol
from cache_manager.dashboard.server import build_app


class CacheDashboard:
    """Web dashboard for inspecting and managing registered cache instances.

    Usage::

        from cache_manager import LRUCache, CacheDashboard

        cache = LRUCache(max_size=1000)
        dashboard = CacheDashboard()
        dashboard.register("my_cache", cache)
        dashboard.run(port=8080)          # blocking
        dashboard.run(port=8080, background=True)  # daemon thread

    The dashboard exposes:

    * ``GET  /``                                — Browser UI
    * ``GET  /api/caches``                      — List all caches + stats
    * ``GET  /api/caches/{name}``               — Entries + stats for one cache
    * ``DELETE /api/caches/{name}/entries/{key}`` — Remove a single key
    * ``DELETE /api/caches/{name}``             — Flush entire cache
    * ``GET  /docs``                            — Interactive Swagger UI

    Requires the ``dashboard`` optional dependency group::

        pip install "py-cache-manager[dashboard]"
    """

    def __init__(self) -> None:
        self._registry: dict[str, CacheProtocol] = {}

    def register(self, name: str, cache: CacheProtocol) -> None:
        """Register a cache instance under the given name.

        Args:
            name:  Display name shown in the dashboard.
            cache: Any object satisfying :class:`~cache_manager.CacheProtocol`.
        """
        self._registry[name] = cache

    def unregister(self, name: str) -> None:
        """Remove a previously registered cache from the dashboard."""
        self._registry.pop(name, None)

    def run(
        self,
        host: str = "127.0.0.1",
        port: int = 8080,
        background: bool = False,
    ) -> None:
        """Start the dashboard web server.

        Args:
            host:       Bind address (default ``"127.0.0.1"``).
            port:       Port number (default ``8080``).
            background: When ``True``, run in a daemon thread and return
                        immediately. When ``False`` (default), block until
                        the server is stopped.
        """
        try:
            import uvicorn
        except ImportError as exc:
            raise ImportError(
                "The dashboard requires uvicorn. "
                'Install it with: pip install "py-cache-manager[dashboard]"'
            ) from exc

        app = build_app(self._registry)
        config = uvicorn.Config(app, host=host, port=port, log_level="info")
        server = uvicorn.Server(config)

        if background:
            t = threading.Thread(target=server.run, daemon=True, name="cache-dashboard")
            t.start()
        else:
            server.run()
