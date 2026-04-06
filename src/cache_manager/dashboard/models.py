from pydantic import BaseModel

from cache_manager._stats import CacheStats


class EntryItem(BaseModel):
    key: str
    value: str  # repr() of the stored value


class CacheListItem(BaseModel):
    name: str
    cache_type: str
    stats: CacheStats


class CacheDetail(BaseModel):
    name: str
    cache_type: str
    stats: CacheStats
    entries: list[EntryItem]


class DeleteResult(BaseModel):
    deleted: bool
    key: str


class ClearResult(BaseModel):
    cleared: int  # number of items removed
