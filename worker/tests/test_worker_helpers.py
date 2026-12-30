"""Worker helper tests. The ffmpeg one only runs where ffmpeg is installed."""

import json
import shutil
import subprocess

import pytest

from wf_worker import ai, media
from wf_worker.main import blob_names, check_image
from wf_worker.settings import WorkerSettings


def test_scale_filter_handles_both_orientations():
    f = media.scale_filter(360)
    assert "if(gt(iw,ih),-2,360)" in f and "if(gt(iw,ih),360,-2)" in f


def test_mobile_copy_uses_higher_crf():
    args = media.rendition_args("in.mp4", "out.mp4", 360)
    assert args[args.index("-crf") + 1] == "28"
    assert "+faststart" in args


def test_poster_time_stays_inside_short_clips():
    assert media.poster_time(0) == 0.0
    assert media.poster_time(1.5) == 0.5
    assert media.poster_time(30) == 1.0


def test_pick_tags_threshold_order_and_dupes():
    raw = [
        {"name": "grass", "confidence": 0.75},
        {"name": "bird", "confidence": 0.98},
        {"name": "Bird", "confidence": 0.9},
        {"name": "outdoor", "confidence": 0.5},
        {"name": "water bird", "confidence": 0.8},
    ]
    assert ai.pick_tags(raw, 0.7) == ["#bird", "#waterbird", "#grass"]


def test_safety_threshold():
    cats = [{"category": "Violence", "severity": 2}, {"category": "Sexual", "severity": 0}]
    assert ai.unsafe_by_safety(cats, 4) is False
    cats.append({"category": "Hate", "severity": 4})
    assert ai.unsafe_by_safety(cats, 4) is True
    assert ai.unsafe_by_adult({"isGoryContent": True}) is True


def test_check_image_without_ai_keys_is_safe():
    assert check_image(WorkerSettings(), b"jpeg") == ([], True, "none")


def test_blob_names():
    assert blob_names("abc")["r720"] == "renditions/abc_720.mp4"


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_portrait_clip_transcodes_to_360_short_side(tmp_path):
    src = tmp_path / "src.mp4"
    # 2 second portrait test pattern with a tone
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=720x1280:rate=25:duration=2",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=2",
            "-shortest",
            "-c:v",
            "libx264",
            "-c:a",
            "aac",
            str(src),
        ],
        check=True,
    )
    out = tmp_path / "r360.mp4"
    took = media.run_timed(media.rendition_args(src, out, 360))
    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height",
            "-of",
            "json",
            str(out),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    size = json.loads(probe.stdout)["streams"][0]
    assert (size["width"], size["height"]) == (360, 640)
    assert took >= 0 and abs(media.probe_duration(out) - 2) < 0.3
