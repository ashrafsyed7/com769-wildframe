"""Upload link, clip metadata and the feed."""

import os
import uuid
from typing import Callable

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from . import feed_cache, store
from .auth import require_user
from .models import OK_TYPES, ClipCreate, ClipOut, FeedOut, UploadReq, UploadTicket, User
from .settings import get_settings

router = APIRouter(prefix="/api")

EXT_BY_TYPE = {"video/mp4": ".mp4", "video/quicktime": ".mov", "video/webm": ".webm"}


def check_upload(req: UploadReq, max_mb: int) -> str:
    """Returns the file extension to use, or raises 400/413."""
    if req.content_type not in OK_TYPES:
        raise HTTPException(status_code=400, detail="only mp4, mov or webm clips")
    if req.size_bytes > max_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"clip is over {max_mb} MB")
    ext = os.path.splitext(req.file_name)[1].lower()
    return ext if ext in EXT_BY_TYPE.values() else EXT_BY_TYPE[req.content_type]


def to_clip_out(doc: dict, url_for: Callable[[str | None], str | None]) -> ClipOut:
    return ClipOut(
        id=doc["id"],
        uploader_id=doc["uploaderId"],
        uploader_name=doc.get("uploaderName", "member"),
        title=doc.get("title", ""),
        credit=doc.get("credit", ""),
        note=doc.get("note", ""),
        status=doc.get("status", "processing"),
        tags=doc.get("tags") or [],
        likes=doc.get("likes", 0),
        comments=doc.get("comments", 0),
        created_at=doc.get("createdAt", ""),
        poster_url=url_for(doc.get("posterBlob")),
        url_360=url_for(doc.get("r360Blob")),
        url_720=url_for(doc.get("r720Blob")),
    )


@router.post("/upload-url", response_model=UploadTicket)
def upload_url(req: UploadReq, user: User = Depends(require_user)) -> UploadTicket:
    s = get_settings()
    ext = check_upload(req, s.max_mb)
    clip_id = uuid.uuid4().hex
    blob_name = f"raw/{clip_id}{ext}"
    return UploadTicket(
        clip_id=clip_id,
        blob_name=blob_name,
        upload_url=store.make_put_url(blob_name),
        expires_min=s.sas_mins,
    )


@router.post("/videos", response_model=ClipOut, status_code=202)
def create_clip(body: ClipCreate, user: User = Depends(require_user)) -> ClipOut:
    # blob name must match the ticket, stops pointing at someone else's file
    if not body.blob_name.startswith(f"raw/{body.clip_id}."):
        raise HTTPException(status_code=400, detail="blob name does not match clip id")
    doc = {
        "id": body.clip_id,
        "uploaderId": user.user_id,
        "uploaderName": user.name,
        "title": body.title.strip(),
        "credit": body.credit.strip(),
        "note": body.note.strip(),
        "rawBlob": body.blob_name,
        "status": "processing",
        "tags": [],
        "likes": 0,
        "comments": 0,
        "createdAt": store.now_iso(),
    }
    store.save_clip(doc)
    # new clip should show up straight away on this replica
    feed_cache.clear()
    # the worker job only needs these three to find everything
    store.enqueue_job({"clip_id": body.clip_id, "uploader_id": user.user_id, "blob_name": body.blob_name})
    return to_clip_out(doc, store.make_read_url)


@router.get("/feed", response_model=FeedOut)
def feed(
    response: Response,
    tag: str | None = Query(default=None, max_length=40),
    limit: int | None = Query(default=None, ge=1, le=60),
) -> FeedOut:
    s = get_settings()
    n = limit or s.feed_size
    # tags are stored with the # (worker adds it), the tag bar sends them bare
    clean_tag = "#" + tag.lower().lstrip("#") if tag else None
    # lambda so the store function is looked up at call time (tests swap it)
    docs, hit = feed_cache.get_feed(clean_tag, n, lambda t, k: store.list_feed(t, k), s.feed_cache_s)
    response.headers["x-feed-cache"] = "hit" if hit else "miss"
    clips = [to_clip_out(d, store.make_read_url) for d in docs]
    return FeedOut(count=len(clips), clips=clips)
