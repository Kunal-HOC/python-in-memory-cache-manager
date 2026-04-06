"""Dashboard API tests using FastAPI TestClient (requires httpx)."""

import pytest
from fastapi.testclient import TestClient

from cache_manager import LRUCache
from cache_manager.dashboard.server import build_app


@pytest.fixture
def cache():
    c = LRUCache(max_size=10)
    c.set("foo", "bar")
    c.set("num", 42)
    return c


@pytest.fixture
def client(cache):
    app = build_app({"test_cache": cache})
    return TestClient(app)


# ── List caches ──────────────────────────────────────────────────────

def test_list_caches(client):
    res = client.get("/api/caches")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["name"] == "test_cache"
    assert data[0]["cache_type"] == "LRUCache"


def test_list_caches_includes_stats(client):
    res = client.get("/api/caches")
    stats = res.json()[0]["stats"]
    assert "hits" in stats
    assert "hit_rate" in stats
    assert stats["current_items"] == 2


# ── Get cache detail ─────────────────────────────────────────────────

def test_get_cache_detail(client):
    res = client.get("/api/caches/test_cache")
    assert res.status_code == 200
    data = res.json()
    assert data["name"] == "test_cache"
    assert len(data["entries"]) == 2
    keys = {e["key"] for e in data["entries"]}
    assert keys == {"foo", "num"}


def test_get_cache_404(client):
    res = client.get("/api/caches/nonexistent")
    assert res.status_code == 404


# ── Delete entry ─────────────────────────────────────────────────────

def test_delete_entry(client, cache):
    res = client.delete("/api/caches/test_cache/entries/foo")
    assert res.status_code == 200
    assert res.json()["deleted"] is True
    assert "foo" not in cache


def test_delete_nonexistent_entry(client):
    res = client.delete("/api/caches/test_cache/entries/does_not_exist")
    assert res.status_code == 200
    assert res.json()["deleted"] is False


def test_delete_entry_from_missing_cache(client):
    res = client.delete("/api/caches/ghost/entries/foo")
    assert res.status_code == 404


# ── Clear cache ───────────────────────────────────────────────────────

def test_clear_cache(client, cache):
    res = client.delete("/api/caches/test_cache")
    assert res.status_code == 200
    assert res.json()["cleared"] == 2
    assert len(cache) == 0


def test_clear_missing_cache(client):
    res = client.delete("/api/caches/ghost")
    assert res.status_code == 404


# ── UI ────────────────────────────────────────────────────────────────

def test_index_returns_html(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.headers["content-type"]
    assert "Cache Manager" in res.text


# ── Multiple caches registered ────────────────────────────────────────

def test_multiple_caches():
    from cache_manager import FIFOCache
    c1 = LRUCache(max_size=5)
    c2 = FIFOCache(max_size=5)
    c1.set("x", 1)
    c2.set("y", 2)
    app = build_app({"lru": c1, "fifo": c2})
    client = TestClient(app)
    res = client.get("/api/caches")
    names = {c["name"] for c in res.json()}
    assert names == {"lru", "fifo"}
