# WildFrame worker: one Container Apps Job execution handles one queue message
# run with: python -m wf_worker.main

import json
import logging
import sys
import tempfile
from pathlib import Path

from azure.cosmos import CosmosClient
from azure.storage.blob import BlobServiceClient, ContentSettings
from azure.storage.queue import QueueClient

from . import ai, media
from .settings import WorkerSettings, load_settings

log = logging.getLogger("wf_worker")


def blob_names(clip_id: str) -> dict[str, str]:
    return {
        "r360": f"renditions/{clip_id}_360.mp4",
        "r720": f"renditions/{clip_id}_720.mp4",
        "poster": f"posters/{clip_id}.jpg",
    }


def check_image(cfg: WorkerSettings, img: bytes) -> tuple[list[str], bool, str]:
    """Returns (hashtags, is_safe, which check was used)."""
    tags: list[str] = []
    safe = True
    how = "none"
    if cfg.vision_endpoint and cfg.vision_key:
        res = ai.call_vision(cfg.vision_endpoint, cfg.vision_key, img)
        tags = ai.pick_tags(res.get("tags", []), cfg.tag_min)
        safe = not ai.unsafe_by_adult(res.get("adult", {}))
        how = "vision-adult"
    if cfg.safety_endpoint and cfg.safety_key:
        cats = ai.call_safety(cfg.safety_endpoint, cfg.safety_key, img)
        safe = safe and not ai.unsafe_by_safety(cats, cfg.safe_limit)
        how = "content-safety"
    return tags, safe, how


def process(cfg: WorkerSettings, job: dict, blobs: BlobServiceClient, clips) -> dict:
    clip_id = job["clip_id"]
    names = blob_names(clip_id)
    media_box = blobs.get_container_client(cfg.media_box)
    stats: dict = {}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        src = work / Path(job["blob_name"]).name
        with open(src, "wb") as fh:
            blobs.get_blob_client(cfg.raw_box, job["blob_name"]).download_blob().readinto(fh)
        stats["src_bytes"] = src.stat().st_size
        stats["dur_s"] = round(media.probe_duration(src), 2)

        for side, key in ((360, "r360"), (720, "r720")):
            out = work / f"{key}.mp4"
            stats[f"t{side}_s"] = media.run_timed(media.rendition_args(src, out, side))
            stats[f"{key}_bytes"] = out.stat().st_size
            with open(out, "rb") as fh:
                media_box.upload_blob(
                    names[key],
                    fh,
                    overwrite=True,
                    content_settings=ContentSettings(
                        content_type="video/mp4", cache_control="public, max-age=86400"
                    ),
                )

        poster = work / "poster.jpg"
        media.run_timed(media.poster_args(src, poster, media.poster_time(stats["dur_s"])))
        img = poster.read_bytes()
        media_box.upload_blob(
            names["poster"],
            img,
            overwrite=True,
            content_settings=ContentSettings(
                content_type="image/jpeg", cache_control="public, max-age=86400"
            ),
        )

    tags, safe, how = check_image(cfg, img)
    doc = clips.read_item(clip_id, partition_key=job["uploader_id"])
    doc.update(
        {
            "status": "ready" if safe else "hidden",
            "safe": safe,
            "moderation": how,
            "tags": tags,
            "posterBlob": names["poster"],
            "r360Blob": names["r360"],
            "r720Blob": names["r720"],
            "proc": stats,
        }
    )
    clips.replace_item(clip_id, doc)
    return stats


def mark_failed(clips, job: dict, reason: str) -> None:
    try:
        doc = clips.read_item(job["clip_id"], partition_key=job["uploader_id"])
        doc.update({"status": "failed", "error": reason[:300]})
        clips.replace_item(doc["id"], doc)
    except Exception:  # noqa: BLE001
        log.exception("could not mark clip as failed")


def run_once() -> int:
    """Takes one message off the queue and processes it. Exit code for the job."""
    cfg = load_settings()
    q = QueueClient.from_connection_string(cfg.storage_conn, cfg.job_q)
    # 15 min hides the message for the whole replica timeout
    msg = q.receive_message(visibility_timeout=900)
    if msg is None:
        log.info("queue empty, nothing to do")
        return 0

    job = json.loads(msg.content)
    blobs = BlobServiceClient.from_connection_string(cfg.storage_conn)
    clips = (
        CosmosClient.from_connection_string(cfg.cosmos_conn)
        .get_database_client(cfg.db_name)
        .get_container_client("clips")
    )
    log.info("clip %s, attempt %s", job.get("clip_id"), msg.dequeue_count)
    try:
        stats = process(cfg, job, blobs, clips)
    except Exception as err:  # noqa: BLE001
        log.exception("processing failed")
        if msg.dequeue_count >= cfg.max_tries:
            # give up so a bad file does not loop forever
            mark_failed(clips, job, str(err))
            q.delete_message(msg)
        return 1
    q.delete_message(msg)
    log.info("done %s %s", job["clip_id"], json.dumps(stats))
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    sys.exit(run_once())
