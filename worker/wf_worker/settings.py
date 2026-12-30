# worker settings, same env var names as the api where they overlap

import os

from pydantic import BaseModel


class WorkerSettings(BaseModel):
    cosmos_conn: str = ""
    storage_conn: str = ""
    db_name: str = "appdb"
    raw_box: str = "videos"
    media_box: str = "media"
    job_q: str = "transcode-jobs"
    vision_endpoint: str = ""
    vision_key: str = ""
    safety_endpoint: str = ""
    safety_key: str = ""
    # content safety image severity comes back as 0, 2, 4 or 6
    safe_limit: int = 4
    tag_min: float = 0.7
    max_tries: int = 3


def load_settings() -> WorkerSettings:
    return WorkerSettings(
        cosmos_conn=os.getenv("COSMOS_CONN", ""),
        storage_conn=os.getenv("STORAGE_CONN", ""),
        db_name=os.getenv("COSMOS_DB", "appdb"),
        job_q=os.getenv("JOB_QUEUE", "transcode-jobs"),
        vision_endpoint=os.getenv("VISION_ENDPOINT", "").rstrip("/"),
        vision_key=os.getenv("VISION_KEY", ""),
        safety_endpoint=os.getenv("SAFETY_ENDPOINT", "").rstrip("/"),
        safety_key=os.getenv("SAFETY_KEY", ""),
    )
