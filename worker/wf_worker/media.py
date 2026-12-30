"""FFmpeg helpers: renditions at a given short side, plus a poster frame."""

import json
import subprocess
import time
from pathlib import Path

# crf per quality, mobile copy squeezed harder
CRF_BY_SIDE = {360: 28, 720: 23}


def scale_filter(short_side: int) -> str:
    """Scales so the shorter edge is short_side, works for portrait and landscape."""
    # -2 keeps the other edge even, libx264 needs that
    return f"scale='if(gt(iw,ih),-2,{short_side})':'if(gt(iw,ih),{short_side},-2)'"


def rendition_args(src: Path, dst: Path, short_side: int) -> list[str]:
    crf = CRF_BY_SIDE.get(short_side, 26)
    return [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(src),
        "-vf",
        scale_filter(short_side),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        str(crf),
        "-c:a",
        "aac",
        "-b:a",
        "96k" if short_side <= 360 else "128k",
        "-movflags",
        "+faststart",
        str(dst),
    ]


def poster_args(src: Path, dst: Path, at_s: float) -> list[str]:
    return [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{at_s:.2f}",
        "-i",
        str(src),
        "-frames:v",
        "1",
        "-vf",
        scale_filter(480),
        "-q:v",
        "3",
        str(dst),
    ]


def poster_time(duration_s: float) -> float:
    # one second in, first frame is often black or a fade
    if duration_s <= 0:
        return 0.0
    return min(1.0, duration_s / 3)


def probe_duration(src: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(src)],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(json.loads(out.stdout)["format"].get("duration", 0) or 0)


def run_timed(args: list[str]) -> float:
    """Runs ffmpeg and returns how long it took in seconds."""
    t0 = time.perf_counter()
    subprocess.run(args, check=True, capture_output=True)
    return round(time.perf_counter() - t0, 2)
