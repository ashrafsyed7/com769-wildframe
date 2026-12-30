"""Request and response models for the WildFrame api."""

from pydantic import BaseModel, Field

OK_TYPES = {"video/mp4", "video/quicktime", "video/webm"}


class User(BaseModel):
    user_id: str
    name: str


class Me(BaseModel):
    signed_in: bool
    user_id: str | None = None
    name: str | None = None


class UploadReq(BaseModel):
    file_name: str = Field(min_length=1, max_length=200)
    content_type: str
    size_bytes: int = Field(gt=0)


class UploadTicket(BaseModel):
    clip_id: str
    blob_name: str
    upload_url: str
    expires_min: int


class ClipCreate(BaseModel):
    # clip ids are uuid4 hex made by /api/upload-url
    clip_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    blob_name: str = Field(min_length=5, max_length=120)
    title: str = Field(min_length=1, max_length=80)
    credit: str = Field(default="", max_length=120)
    note: str = Field(default="", max_length=300)


class ClipOut(BaseModel):
    id: str
    uploader_id: str
    uploader_name: str
    title: str
    credit: str = ""
    note: str = ""
    status: str
    tags: list[str] = []
    likes: int = 0
    comments: int = 0
    created_at: str
    poster_url: str | None = None
    url_360: str | None = None
    url_720: str | None = None


class FeedOut(BaseModel):
    count: int
    clips: list[ClipOut]


class LikeReq(BaseModel):
    uploader_id: str = Field(min_length=1, max_length=100)


class LikeOut(BaseModel):
    clip_id: str
    likes: int
    already: bool


class CommentReq(BaseModel):
    uploader_id: str = Field(min_length=1, max_length=100)
    text: str = Field(min_length=1, max_length=280)


class CommentOut(BaseModel):
    id: str
    clip_id: str
    author: str
    text: str
    created_at: str


class CommentList(BaseModel):
    comments: list[CommentOut]
