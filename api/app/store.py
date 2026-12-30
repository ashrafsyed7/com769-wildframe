"""Blob, queue and Cosmos access for the api."""

import json
import uuid
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from azure.cosmos import CosmosClient
from azure.cosmos.exceptions import CosmosResourceExistsError
from azure.storage.blob import BlobSasPermissions, BlobServiceClient, generate_blob_sas
from azure.storage.queue import QueueClient

from .settings import get_settings

FEED_FIELDS = (
    "c.id, c.uploaderId, c.uploaderName, c.title, c.credit, c.note, c.status, "
    "c.tags, c.likes, c.comments, c.createdAt, c.posterBlob, c.r360Blob, c.r720Blob"
)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@lru_cache
def blob_svc() -> BlobServiceClient:
    return BlobServiceClient.from_connection_string(get_settings().storage_conn)


@lru_cache
def job_queue() -> QueueClient:
    s = get_settings()
    return QueueClient.from_connection_string(s.storage_conn, s.job_q)


@lru_cache
def cosmos_db():
    s = get_settings()
    return CosmosClient.from_connection_string(s.cosmos_conn).get_database_client(s.db_name)


def clips_box():
    return cosmos_db().get_container_client("clips")


def comments_box():
    return cosmos_db().get_container_client("comments")


def _sas(box: str, blob_name: str, perm: BlobSasPermissions, mins: int) -> str:
    svc = blob_svc()
    token = generate_blob_sas(
        account_name=svc.account_name,
        container_name=box,
        blob_name=blob_name,
        account_key=svc.credential.account_key,
        permission=perm,
        # small back-dating so clock skew does not break fresh links
        start=datetime.now(timezone.utc) - timedelta(minutes=2),
        expiry=datetime.now(timezone.utc) + timedelta(minutes=mins),
    )
    return f"{svc.url}{box}/{blob_name}?{token}"


def make_put_url(blob_name: str) -> str:
    """Write-only link for one raw upload (valet key)."""
    s = get_settings()
    return _sas(s.raw_box, blob_name, BlobSasPermissions(create=True, write=True), s.sas_mins)


def make_read_url(blob_name: str | None) -> str | None:
    if not blob_name:
        return None
    # read links made fresh per request, never cached
    return _sas(get_settings().media_box, blob_name, BlobSasPermissions(read=True), 60)


def save_clip(doc: dict) -> None:
    clips_box().create_item(doc)


def enqueue_job(msg: dict) -> None:
    job_queue().send_message(json.dumps(msg))


def list_feed(tag: str | None, limit: int) -> list[dict]:
    where = "c.status IN ('processing', 'ready')"
    params = [{"name": "@n", "value": limit}]
    if tag:
        where += " AND ARRAY_CONTAINS(c.tags, @tag)"
        params.append({"name": "@tag", "value": tag})
    sql = f"SELECT {FEED_FIELDS} FROM c WHERE {where} ORDER BY c.createdAt DESC OFFSET 0 LIMIT @n"
    return list(clips_box().query_items(sql, parameters=params, enable_cross_partition_query=True))


def add_like(clip_id: str, uploader_id: str, user_id: str) -> tuple[int, bool]:
    """Stores one like per user, returns (likes, already_liked)."""
    try:
        comments_box().create_item(
            {"id": f"like-{user_id}", "clipId": clip_id, "type": "like", "userId": user_id}
        )
    except CosmosResourceExistsError:
        clip = clips_box().read_item(clip_id, partition_key=uploader_id)
        return clip.get("likes", 0), True
    clip = clips_box().patch_item(
        clip_id, partition_key=uploader_id, patch_operations=[{"op": "incr", "path": "/likes", "value": 1}]
    )
    return clip["likes"], False


def add_comment(clip_id: str, uploader_id: str, author: str, author_id: str, text: str) -> dict:
    doc = {
        "id": uuid.uuid4().hex,
        "clipId": clip_id,
        "type": "comment",
        "authorId": author_id,
        "author": author,
        "text": text,
        "createdAt": now_iso(),
    }
    comments_box().create_item(doc)
    clips_box().patch_item(
        clip_id, partition_key=uploader_id, patch_operations=[{"op": "incr", "path": "/comments", "value": 1}]
    )
    return doc


def list_comments(clip_id: str, limit: int = 50) -> list[dict]:
    # single partition query, cheap on RU
    sql = (
        "SELECT c.id, c.clipId, c.author, c.text, c.createdAt FROM c "
        "WHERE c.type = 'comment' ORDER BY c.createdAt DESC OFFSET 0 LIMIT @n"
    )
    return list(
        comments_box().query_items(sql, parameters=[{"name": "@n", "value": limit}], partition_key=clip_id)
    )
