"""Vision tags and Content Safety checks on the poster frame."""

import base64
import re

import httpx

# vision v3.2 works on F0 in every region, 4.0 does not
VISION_PATH = "/vision/v3.2/analyze?visualFeatures=Tags,Adult"
SAFETY_PATH = "/contentsafety/image:analyze?api-version=2024-09-01"


def to_hashtag(name: str) -> str:
    return "#" + re.sub(r"[^a-z0-9]", "", name.lower())


def pick_tags(tags: list[dict], min_conf: float, top: int = 6) -> list[str]:
    """Turns vision tags into up to `top` unique hashtags above min_conf."""
    good = sorted(
        (t for t in tags if t.get("confidence", 0) >= min_conf),
        key=lambda t: t["confidence"],
        reverse=True,
    )
    out: list[str] = []
    for t in good:
        tag = to_hashtag(t.get("name", ""))
        if len(tag) > 1 and tag not in out:
            out.append(tag)
    return out[:top]


def unsafe_by_safety(categories: list[dict], limit: int) -> bool:
    return any(c.get("severity", 0) >= limit for c in categories)


def unsafe_by_adult(adult: dict) -> bool:
    # fallback rung when content safety is not available
    return bool(adult.get("isAdultContent") or adult.get("isGoryContent"))


def call_vision(endpoint: str, key: str, img: bytes) -> dict:
    r = httpx.post(
        endpoint + VISION_PATH,
        content=img,
        headers={"Ocp-Apim-Subscription-Key": key, "Content-Type": "application/octet-stream"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def call_safety(endpoint: str, key: str, img: bytes) -> list[dict]:
    r = httpx.post(
        endpoint + SAFETY_PATH,
        json={"image": {"content": base64.b64encode(img).decode()}},
        headers={"Ocp-Apim-Subscription-Key": key},
        timeout=30,
    )
    r.raise_for_status()
    return r.json().get("categoriesAnalysis", [])
