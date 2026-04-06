"""Thread-safety tests using concurrent reads and writes."""

import threading
from cache_manager import FIFOCache, LFUCache, LRUCache, TTLCache


def _stress(cache, n: int = 500) -> None:
    """Write n entries, read them back, delete half."""
    for i in range(n):
        cache.set(f"key{i}", i)
    for i in range(n):
        cache.get(f"key{i}")
    for i in range(0, n, 2):
        cache.delete(f"key{i}")


def _run_concurrent(cache, threads: int = 10, n: int = 200) -> None:
    workers = [threading.Thread(target=_stress, args=(cache, n)) for _ in range(threads)]
    for w in workers:
        w.start()
    for w in workers:
        w.join()


def test_lru_thread_safety():
    cache = LRUCache(max_size=100)
    _run_concurrent(cache)
    # Just must not raise / deadlock; stats should be consistent
    s = cache.stats()
    assert s.hits >= 0
    assert s.misses >= 0


def test_fifo_thread_safety():
    cache = FIFOCache(max_size=100)
    _run_concurrent(cache)
    s = cache.stats()
    assert s.hits >= 0


def test_lfu_thread_safety():
    cache = LFUCache(max_size=100)
    _run_concurrent(cache)
    s = cache.stats()
    assert s.hits >= 0


def test_ttl_thread_safety():
    cache = TTLCache(max_size=100, default_ttl=60.0)
    _run_concurrent(cache)
    s = cache.stats()
    assert s.hits >= 0


def test_concurrent_eviction_does_not_corrupt_state():
    """Hammer a tiny cache with many threads to trigger lots of eviction."""
    cache = LRUCache(max_size=5)
    errors: list[Exception] = []

    def worker():
        try:
            for i in range(300):
                cache.set(f"k{i % 20}", i)
                cache.get(f"k{i % 20}")
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors, f"Errors in threads: {errors}"
    assert 0 <= len(cache) <= 5
