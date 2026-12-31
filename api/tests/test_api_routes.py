"""Route tests, the store module is swapped for fakes so no azure is needed."""

import base64
import json

import pytest
from fastapi.testclient import TestClient

from app import feed_cache, store
from app.auth import principal_to_user
from app.main import app


def principal(login="ashraf-test", uid="gh-123"):
    raw = {"auth_typ": "github", "claims": [{"typ": "urn:github:login", "val": login}]}
    return {
        "x-ms-client-principal": base64.b64encode(json.dumps(raw).encode()).decode(),
        "x-ms-client-principal-id": uid,
    }


@pytest.fixture
def client(monkeypatch):
    # cached rows from an earlier test would hide the fakes
    feed_cache.clear()
    calls = {"saved": [], "queued": []}
    monkeypatch.setattr(store, "make_put_url", lambda name: f"https://st.example/videos/{name}?sig=x")
    monkeypatch.setattr(
        store, "make_read_url", lambda name: f"https://st.example/media/{name}" if name else None
    )
    monkeypatch.setattr(store, "save_clip", lambda doc: calls["saved"].append(doc))
    monkeypatch.setattr(store, "enqueue_job", lambda msg: calls["queued"].append(msg))
    c = TestClient(app)
    c.calls = calls
    return c


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_pages_render(client):
    assert "WildFrame" in client.get("/").text
    assert "up-form" in client.get("/upload").text


def test_feed_maps_docs_and_cleans_tag(client, monkeypatch):
    seen = {}

    def fake_feed(tag, limit):
        seen.update(tag=tag, limit=limit)
        return [
            {
                "id": "a1",
                "uploaderId": "u1",
                "title": "Heron",
                "status": "ready",
                "tags": ["#bird"],
                "createdAt": "2026-12-31T00:00:00+00:00",
                "posterBlob": "posters/a1.jpg",
                "r360Blob": "renditions/a1_360.mp4",
                "r720Blob": "renditions/a1_720.mp4",
            },
            {
                "id": "b2",
                "uploaderId": "u2",
                "title": "Fox",
                "status": "processing",
                "createdAt": "2026-12-30T00:00:00+00:00",
            },
        ]

    monkeypatch.setattr(store, "list_feed", fake_feed)
    body = client.get("/api/feed?tag=%23Bird&limit=5").json()
    assert seen == {"tag": "#bird", "limit": 5}
    assert body["count"] == 2
    assert body["clips"][0]["url_720"].endswith("a1_720.mp4")
    # processing clip has no poster yet
    assert body["clips"][1]["poster_url"] is None


def test_upload_url_needs_sign_in(client):
    r = client.post(
        "/api/upload-url", json={"file_name": "a.mp4", "content_type": "video/mp4", "size_bytes": 10}
    )
    assert r.status_code == 401


@pytest.mark.parametrize(
    "ctype,size,code",
    [("image/png", 10, 400), ("video/mp4", 101 * 1024 * 1024, 413)],
)
def test_upload_url_rejects_bad_files(client, ctype, size, code):
    r = client.post(
        "/api/upload-url",
        json={"file_name": "a.mp4", "content_type": ctype, "size_bytes": size},
        headers=principal(),
    )
    assert r.status_code == code


def test_upload_url_gives_write_link(client):
    r = client.post(
        "/api/upload-url",
        json={"file_name": "Deer Walk.MOV", "content_type": "video/quicktime", "size_bytes": 5000},
        headers=principal(),
    )
    body = r.json()
    assert r.status_code == 200
    assert body["blob_name"] == f"raw/{body['clip_id']}.mov"
    assert body["upload_url"].startswith("https://st.example/videos/raw/")


def test_create_clip_saves_and_queues(client):
    cid = "0" * 32
    r = client.post(
        "/api/videos",
        json={
            "clip_id": cid,
            "blob_name": f"raw/{cid}.mp4",
            "title": "  Otters ",
            "credit": "Video by X on Pexels",
        },
        headers=principal(),
    )
    assert r.status_code == 202
    doc = client.calls["saved"][0]
    assert doc["status"] == "processing" and doc["title"] == "Otters"
    assert doc["uploaderId"] == "gh-123" and doc["uploaderName"] == "ashraf-test"
    assert client.calls["queued"] == [
        {"clip_id": cid, "uploader_id": "gh-123", "blob_name": f"raw/{cid}.mp4"}
    ]


def test_create_clip_blocks_mismatched_blob(client):
    cid = "1" * 32
    r = client.post(
        "/api/videos",
        json={"clip_id": cid, "blob_name": f"raw/{'2' * 32}.mp4", "title": "x"},
        headers=principal(),
    )
    assert r.status_code == 400
    assert client.calls["queued"] == []


def test_like_and_repeat_like(client, monkeypatch):
    liked = set()

    def fake_like(clip_id, uploader_id, user_id):
        already = (clip_id, user_id) in liked
        liked.add((clip_id, user_id))
        return 1, already

    monkeypatch.setattr(store, "add_like", fake_like)
    first = client.post("/api/videos/c1/like", json={"uploader_id": "u1"}, headers=principal()).json()
    again = client.post("/api/videos/c1/like", json={"uploader_id": "u1"}, headers=principal()).json()
    assert first == {"clip_id": "c1", "likes": 1, "already": False}
    assert again["already"] is True


def test_empty_comment_rejected(client):
    r = client.post("/api/videos/c1/comments", json={"uploader_id": "u1", "text": ""}, headers=principal())
    assert r.status_code == 422


def test_principal_reads_github_login():
    user = principal_to_user(principal()["x-ms-client-principal"], "gh-9")
    assert user.name == "ashraf-test" and user.user_id == "gh-9"
    assert principal_to_user("not base64 at all") is None
