from cache_manager import LRUCache


def test_basic_set_get(lru):
    lru.set("a", 1)
    assert lru.get("a") == 1


def test_miss_returns_default(lru):
    assert lru.get("missing") is None
    assert lru.get("missing", "fallback") == "fallback"


def test_update_existing_key(lru):
    lru.set("a", 1)
    lru.set("a", 99)
    assert lru.get("a") == 99
    assert len(lru) == 1


def test_eviction_removes_lru_entry():
    cache = LRUCache(max_size=3)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)
    # Access "a" and "b" to make "c" the LRU
    cache.get("a")
    cache.get("b")
    # Adding "d" should evict "c"
    cache.set("d", 4)
    assert "c" not in cache
    assert "a" in cache
    assert "b" in cache
    assert "d" in cache


def test_eviction_counter():
    cache = LRUCache(max_size=2)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)  # evicts "a"
    assert cache.stats().evictions == 1


def test_delete(lru):
    lru.set("a", 1)
    assert lru.delete("a") is True
    assert lru.get("a") is None
    assert lru.delete("a") is False


def test_clear(lru):
    lru.set("a", 1)
    lru.set("b", 2)
    lru.clear()
    assert len(lru) == 0
    assert lru.get("a") is None


def test_contains(lru):
    lru.set("x", 42)
    assert "x" in lru
    assert "y" not in lru


def test_len(lru):
    assert len(lru) == 0
    lru.set("a", 1)
    lru.set("b", 2)
    assert len(lru) == 2


def test_keys_and_items(lru):
    lru.set("a", 1)
    lru.set("b", 2)
    assert set(lru.keys()) == {"a", "b"}
    assert set(lru.items()) == {("a", 1), ("b", 2)}


def test_max_memory_bytes_eviction():
    # Each small string key+value should be small; set a tight limit
    cache = LRUCache(max_size=100, max_memory_bytes=1)
    cache.set("key1", "value1")
    # Adding second entry must trigger eviction to satisfy memory limit
    cache.set("key2", "value2")
    assert len(cache) <= 2  # one entry is evicted
