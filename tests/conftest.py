import pytest

from cache_manager import FIFOCache, LFUCache, LRUCache, TTLCache


@pytest.fixture
def lru():
    return LRUCache(max_size=3)


@pytest.fixture
def fifo():
    return FIFOCache(max_size=3)


@pytest.fixture
def lfu():
    return LFUCache(max_size=3)


@pytest.fixture
def ttl():
    return TTLCache(max_size=3, default_ttl=10.0)
