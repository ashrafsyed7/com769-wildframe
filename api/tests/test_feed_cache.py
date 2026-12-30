"""Feed cache-aside: unit checks plus the x-feed-cache header on the route."""

import base64
import json

import pytest
from fastapi.testclient import TestClient

from app import feed_cache, store
from app.main import app
from app.settings import get_settings


@pytest.fixture(autouse=True)
def empty_cache():
    feed_cache.clear()
    yield
    feed_cache.clear()


def counting_loader(calls: list):
    def load(tag, n):
        calls.append((tag, n))
        return [{"id": f"c{len(calls)}"}]

    return load


def test_second_call_is_a_hit():
    calls = []
    load = counting_loader(calls)
    rows1, hit1 = feed_cache.get_feed("bird", 5, load, ttl=30)
    rows2, hit2 = feed_cache.get_feed("bird", 5, load, ttl=30)
    assert (hit1, hit2) == (False, True)
    assert rows1 == rows2
    assert len(calls) == 1


def test_tag_and_limit_are_separate_keys():
    calls = []
    load = counting_loader(calls)
    feed_cache.get_feed("bird", 5, load, ttl=30)
    feed_cache.get_feed("deer", 5, load, ttl=30)
    feed_cache.get_feed("bird", 10, load, ttl=30)
    assert len(calls) == 3


def test_zero_ttl_always_loads():
    calls = []
    load = counting_loader(calls)
    for _ in range(3):
        _, hit = feed_cache.get_feed(None, 30, load, ttl=0)
        assert hit is False
    assert len(calls) == 3


def test_expired_rows_reload(monkeypatch):
    calls = []
    load = counting_loader(calls)
    clock = [100.0]
    monkeypatch.setattr(feed_cache.time, "monotonic", lambda: clock[0])
    feed_cache.get_feed(None, 30, load, ttl=10)
    clock[0] += 11
    _, hit = feed_cache.get_feed(None, 30, load, ttl=10)
    assert hit is False and len(calls) == 2


def test_key_count_is_capped(monkeypatch):
    monkeypatch.setattr(feed_cache, "MAX_KEYS", 3)
    load = counting_loader([])
    for t in ["a", "b", "c", "d"]:
        feed_cache.get_feed(t, 5, load, ttl=30)
    assert len(feed_cache._rows) == 3


def test_route_header_and_clear_on_new_clip(monkeypatch):
    calls = []
    monkeypatch.setattr(store, "make_read_url", lambda name: None)
    monkeypatch.setattr(store, "save_clip", lambda doc: None)
    monkeypatch.setattr(store, "enqueue_job", lambda msg: None)
    monkeypatch.setattr(get_settings(), "feed_cache_s", 30.0)
    c = TestClient(app)
    # ClipOut needs an uploader id as well as the clip id
    monkeypatch.setattr(
        store, "list_feed", lambda t, n: calls.append(t) or [{"id": "a1", "uploaderId": "u1"}]
    )
    assert c.get("/api/feed").headers["x-feed-cache"] == "miss"
    assert c.get("/api/feed").headers["x-feed-cache"] == "hit"
    raw = {"auth_typ": "github", "claims": [{"typ": "urn:github:login", "val": "ashraf-test"}]}
    who = {
        "x-ms-client-principal": base64.b64encode(json.dumps(raw).encode()).decode(),
        "x-ms-client-principal-id": "gh-1",
    }
    cid = "a" * 32
    r = c.post(
        "/api/videos", json={"clip_id": cid, "blob_name": f"raw/{cid}.mp4", "title": "Owl"}, headers=who
    )
    assert r.status_code == 202
    assert c.get("/api/feed").headers["x-feed-cache"] == "miss"
