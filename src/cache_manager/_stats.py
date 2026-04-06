from pydantic import BaseModel, computed_field


class CacheStats(BaseModel):
    """Snapshot of cache performance metrics. Immutable — produced by BaseCache.stats()."""

    model_config = {"frozen": True}

    hits: int = 0
    misses: int = 0
    evictions: int = 0
    current_items: int = 0
    current_memory_bytes: int = 0

    @computed_field
    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total else 0.0
