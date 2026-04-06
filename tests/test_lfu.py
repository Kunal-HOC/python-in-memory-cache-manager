from cache_manager import LFUCache


def test_basic_set_get(lfu):
    lfu.set("a", 1)
    assert lfu.get("a") == 1


def test_miss_returns_default(lfu):
    assert lfu.get("x") is None
    assert lfu.get("x", "def") == "def"


def test_eviction_removes_least_frequent():
    cache = LFUCache(max_size=3)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)
    # Access "a" twice, "b" once → "c" has lowest freq (1 set, 0 gets)
    # Actually "b" and "c" both have freq 1; "b" was accessed first so "b" is evicted
    # wait — all three were set once, "a" was accessed 0 extra times
    # Let's make it explicit:
    cache.get("a")  # freq(a)=2
    cache.get("a")  # freq(a)=3
    cache.get("b")  # freq(b)=2
    # freq(c)=1 — lowest
    cache.set("d", 4)  # evicts "c"
    assert "c" not in cache
    assert "a" in cache
    assert "b" in cache
    assert "d" in cache


def test_tie_broken_by_insertion_order():
    cache = LFUCache(max_size=3)
    cache.set("a", 1)  # freq=1
    cache.set("b", 2)  # freq=1
    cache.set("c", 3)  # freq=1
    # all have freq=1 — "a" was inserted first → evicted first
    cache.set("d", 4)
    assert "a" not in cache


def test_update_increments_frequency():
    cache = LFUCache(max_size=2)
    cache.set("a", 1)   # freq(a)=1
    cache.set("b", 2)   # freq(b)=1
    cache.set("a", 99)  # freq(a)=2  (update counts as access)
    cache.set("c", 3)   # evicts "b" (freq=1, not "a" freq=2)
    assert "b" not in cache
    assert cache.get("a") == 99


def test_delete(lfu):
    lfu.set("x", 10)
    assert lfu.delete("x") is True
    assert "x" not in lfu
    assert lfu.delete("x") is False


def test_clear(lfu):
    lfu.set("a", 1)
    lfu.set("b", 2)
    lfu.clear()
    assert len(lfu) == 0
    # Internal freq structures also cleared
    lfu.set("a", 1)  # should work normally after clear
    assert lfu.get("a") == 1
