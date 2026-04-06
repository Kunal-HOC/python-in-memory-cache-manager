from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from cache_manager._protocol import CacheProtocol
from cache_manager.dashboard.models import (
    CacheDetail,
    CacheListItem,
    ClearResult,
    DeleteResult,
    EntryItem,
)

_TEMPLATES_DIR = Path(__file__).parent / "templates"


def build_app(registry: dict[str, CacheProtocol]) -> FastAPI:
    """Create and return the FastAPI dashboard application.

    Args:
        registry: Mapping of cache name → cache instance to expose.
    """
    app = FastAPI(
        title="Cache Manager Dashboard",
        description="Inspect and manage in-memory caches at runtime.",
        version="0.1.0",
    )

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(str(_TEMPLATES_DIR / "index.html"))

    # ------------------------------------------------------------------
    # API — list
    # ------------------------------------------------------------------

    @app.get("/api/caches", response_model=list[CacheListItem], tags=["caches"])
    async def list_caches() -> list[CacheListItem]:
        """Return all registered caches with their current statistics."""
        return [
            CacheListItem(
                name=name,
                cache_type=type(cache).__name__,
                stats=cache.stats(),
            )
            for name, cache in registry.items()
        ]

    # ------------------------------------------------------------------
    # API — detail
    # ------------------------------------------------------------------

    @app.get("/api/caches/{name}", response_model=CacheDetail, tags=["caches"])
    async def get_cache(name: str) -> CacheDetail:
        """Return statistics and all entries for a specific cache."""
        cache = _get_or_404(registry, name)
        entries = [EntryItem(key=k, value=repr(v)) for k, v in cache.items()]
        return CacheDetail(
            name=name,
            cache_type=type(cache).__name__,
            stats=cache.stats(),
            entries=entries,
        )

    # ------------------------------------------------------------------
    # API — delete entry
    # ------------------------------------------------------------------

    @app.delete(
        "/api/caches/{name}/entries/{key}",
        response_model=DeleteResult,
        tags=["caches"],
    )
    async def delete_entry(name: str, key: str) -> DeleteResult:
        """Remove a single key from the cache."""
        cache = _get_or_404(registry, name)
        deleted = cache.delete(key)
        return DeleteResult(deleted=deleted, key=key)

    # ------------------------------------------------------------------
    # API — clear cache
    # ------------------------------------------------------------------

    @app.delete("/api/caches/{name}", response_model=ClearResult, tags=["caches"])
    async def clear_cache(name: str) -> ClearResult:
        """Flush all entries from the cache."""
        cache = _get_or_404(registry, name)
        count = len(cache)
        cache.clear()
        return ClearResult(cleared=count)

    return app


def _get_or_404(registry: dict[str, CacheProtocol], name: str) -> CacheProtocol:
    if name not in registry:
        raise HTTPException(status_code=404, detail=f"Cache '{name}' not found")
    return registry[name]
