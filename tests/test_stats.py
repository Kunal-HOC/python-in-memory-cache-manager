from cache_manager import LRUCache


def test_initial_stats_are_zero():
    cache = LRUCache(max_size=10)
    s = cache.stats()
    assert s.hits == 0
    assert s.misses == 0
    assert s.evictions == 0
    assert s.current_items == 0
    assert s.current_memory_bytes == 0
    assert s.hit_rate == 0.0


def test_hit_increments():
    cache = LRUCache(max_size=10)
    cache.set("a", 1)
    cache.get("a")
    assert cache.stats().hits == 1


def test_miss_increments():
    cache = LRUCache(max_size=10)
    cache.get("nonexistent")
    assert cache.stats().misses == 1


def test_hit_rate_calculation():
    cache = LRUCache(max_size=10)
    cache.set("a", 1)
    cache.get("a")   # hit
    cache.get("a")   # hit
    cache.get("b")   # miss
    s = cache.stats()
    assert s.hits == 2
    assert s.misses == 1
    assert abs(s.hit_rate - 2 / 3) < 1e-9


def test_eviction_increments():
    cache = LRUCache(max_size=2)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)  # evicts "a"
    assert cache.stats().evictions == 1


def test_current_items_tracks_correctly():
    cache = LRUCache(max_size=10)
    cache.set("a", 1)
    cache.set("b", 2)
    assert cache.stats().current_items == 2
    cache.delete("a")
    assert cache.stats().current_items == 1
    cache.clear()
    assert cache.stats().current_items == 0


def test_memory_bytes_positive_after_set():
    cache = LRUCache(max_size=10)
    cache.set("hello", "world")
    assert cache.stats().current_memory_bytes > 0


def test_memory_bytes_decreases_after_delete():
    cache = LRUCache(max_size=10)
    cache.set("a", "value")
    mem_before = cache.stats().current_memory_bytes
    cache.delete("a")
    assert cache.stats().current_memory_bytes < mem_before


def test_memory_bytes_zero_after_clear():
    cache = LRUCache(max_size=10)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.clear()
    assert cache.stats().current_memory_bytes == 0


def test_stats_is_immutable():
    cache = LRUCache(max_size=10)
    s = cache.stats()
    import pytest
    with pytest.raises(Exception):
        s.hits = 999  # frozen Pydantic model should raise
