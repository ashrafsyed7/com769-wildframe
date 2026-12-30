"""Likes and comments on a clip."""

from azure.cosmos.exceptions import CosmosResourceNotFoundError
from fastapi import APIRouter, Depends, HTTPException

from . import store
from .auth import require_user
from .models import CommentList, CommentOut, CommentReq, LikeOut, LikeReq, User

router = APIRouter(prefix="/api/videos")


@router.post("/{clip_id}/like", response_model=LikeOut)
def like_clip(clip_id: str, body: LikeReq, user: User = Depends(require_user)) -> LikeOut:
    try:
        likes, already = store.add_like(clip_id, body.uploader_id, user.user_id)
    except CosmosResourceNotFoundError:
        raise HTTPException(status_code=404, detail="clip not found")
    return LikeOut(clip_id=clip_id, likes=likes, already=already)


@router.post("/{clip_id}/comments", response_model=CommentOut, status_code=201)
def post_comment(clip_id: str, body: CommentReq, user: User = Depends(require_user)) -> CommentOut:
    try:
        doc = store.add_comment(clip_id, body.uploader_id, user.name, user.user_id, body.text.strip())
    except CosmosResourceNotFoundError:
        raise HTTPException(status_code=404, detail="clip not found")
    return CommentOut(
        id=doc["id"], clip_id=clip_id, author=doc["author"], text=doc["text"], created_at=doc["createdAt"]
    )


@router.get("/{clip_id}/comments", response_model=CommentList)
def get_comments(clip_id: str) -> CommentList:
    rows = store.list_comments(clip_id)
    return CommentList(
        comments=[
            CommentOut(
                id=r["id"], clip_id=r["clipId"], author=r["author"], text=r["text"], created_at=r["createdAt"]
            )
            for r in rows
        ]
    )
