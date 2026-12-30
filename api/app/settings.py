# WildFrame api settings
# values come from env vars, in azure they are container app secrets

import os
from functools import lru_cache

from pydantic import BaseModel


class Settings(BaseModel):
    cosmos_conn: str = ""
    storage_conn: str = ""
    db_name: str = "appdb"
    raw_box: str = "videos"
    media_box: str = "media"
    job_q: str = "transcode-jobs"
    # pexels clips are well under this at 1080p
    max_mb: int = 100
    sas_mins: int = 15
    feed_size: int = 30
    dev_auth: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings(
        cosmos_conn=os.getenv("COSMOS_CONN", ""),
        storage_conn=os.getenv("STORAGE_CONN", ""),
        db_name=os.getenv("COSMOS_DB", "appdb"),
        job_q=os.getenv("JOB_QUEUE", "transcode-jobs"),
        max_mb=int(os.getenv("MAX_UPLOAD_MB", "100")),
        # only for running in the codespace, never set in azure
        dev_auth=os.getenv("DEV_AUTH", "0") == "1",
    )
