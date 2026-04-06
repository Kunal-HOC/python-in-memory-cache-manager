import time
from unittest.mock import patch

from cache_manager import TTLCache


def test_basic_set_get(ttl):
    ttl.set("a", 1)
    assert ttl.get("a") == 1


def test_entry_expires_after_ttl():
    cache = TTLCache(max_size=10, default_ttl=0.1)
    cache.set("a", 1)
    time.sleep(0.15)
    assert cache.get("a") is None


def test_expired_entry_counted_as_miss():
    cache = TTLCache(max_size=10, default_ttl=0.1)
    cache.set("a", 1)
    assert cache.get("a") == 1  # hit
    time.sleep(0.15)
    cache.get("a")  # miss (expired)
    s = cache.stats()
    assert s.hits == 1
    assert s.misses == 1


def test_expired_entry_counted_as_eviction():
    cache = TTLCache(max_size=10, default_ttl=0.1)
    cache.set("a", 1)
    time.sleep(0.15)
    cache.get("a")  # triggers lazy expiry
    assert cache.stats().evictions == 1


def test_per_entry_ttl_override():
    cache = TTLCache(max_size=10, default_ttl=10.0)
    cache.set("short", "v", ttl=0.1)
    cache.set("long", "v", ttl=10.0)
    time.sleep(0.15)
    assert cache.get("short") is None
    assert cache.get("long") == "v"


def test_not_expired_before_ttl():
    cache = TTLCache(max_size=10, default_ttl=5.0)
    cache.set("a", 42)
    assert cache.get("a") == 42


def test_delete_removes_expiry():
    cache = TTLCache(max_size=10, default_ttl=5.0)
    cache.set("a", 1)
    cache.delete("a")
    assert "a" not in cache


def test_clear_removes_all_expiry_entries():
    cache = TTLCache(max_size=10, default_ttl=5.0)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.clear()
    assert len(cache) == 0


def test_sweep_removes_expired_entries():
    cache = TTLCache(max_size=10, default_ttl=0.1)
    cache.set("a", 1)
    cache.set("b", 2)
    time.sleep(0.15)
    # Manually trigger sweep
    cache._sweep()
    assert len(cache) == 0


def test_invalid_ttl_raises():
    import pytest
    with pytest.raises(ValueError):
        TTLCache(default_ttl=0)
    with pytest.raises(ValueError):
        TTLCache(default_ttl=-1)
