from cache_manager import FIFOCache


def test_basic_set_get(fifo):
    fifo.set("a", 1)
    assert fifo.get("a") == 1


def test_miss_returns_default(fifo):
    assert fifo.get("missing") is None
    assert fifo.get("missing", 0) == 0


def test_eviction_removes_first_inserted():
    cache = FIFOCache(max_size=3)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)
    # Access "a" — should NOT affect eviction order (FIFO ignores access)
    cache.get("a")
    cache.get("a")
    # Adding "d" should evict "a" (first inserted)
    cache.set("d", 4)
    assert "a" not in cache
    assert "b" in cache
    assert "c" in cache
    assert "d" in cache


def test_fifo_vs_lru_differ():
    """FIFO evicts first-inserted; LRU would evict least-recently-used."""
    from cache_manager import LRUCache
    fifo = FIFOCache(max_size=3)
    lru = LRUCache(max_size=3)
    for c in ("a", "b", "c"):
        fifo.set(c, c)
        lru.set(c, c)
    # Access "a" heavily — LRU will keep "a", FIFO will still evict "a"
    for _ in range(5):
        fifo.get("a")
        lru.get("a")
    fifo.set("d", "d")
    lru.set("d", "d")
    assert "a" not in fifo   # FIFO evicts first-inserted regardless
    assert "a" in lru         # LRU keeps "a" because it was recently used


def test_update_does_not_change_eviction_order():
    cache = FIFOCache(max_size=3)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)
    cache.set("a", 99)  # update "a" — should NOT move it to end
    cache.set("d", 4)   # evicts first-inserted = "a"
    assert "a" not in cache


def test_delete_and_clear(fifo):
    fifo.set("a", 1)
    fifo.set("b", 2)
    assert fifo.delete("a") is True
    assert len(fifo) == 1
    fifo.clear()
    assert len(fifo) == 0
