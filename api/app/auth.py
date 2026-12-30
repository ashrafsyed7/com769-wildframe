"""Reads the signed-in user from the Container Apps built-in auth headers."""

import base64
import json

from fastapi import HTTPException, Request

from .models import User
from .settings import get_settings

# github sign-in gives no name claim, the login sits under this one
GH_LOGIN = "urn:github:login"
NAME_CLAIMS = (GH_LOGIN, "name", "preferred_username")


def principal_to_user(raw: str, fallback_id: str = "", fallback_name: str = "") -> User | None:
    """Decodes the base64 x-ms-client-principal header into a User."""
    try:
        data = json.loads(base64.b64decode(raw))
    except (ValueError, TypeError):
        return None
    claims = {c.get("typ"): c.get("val") for c in data.get("claims", [])}
    name = next((claims[k] for k in NAME_CLAIMS if claims.get(k)), fallback_name)
    user_id = fallback_id or claims.get(
        "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/nameidentifier", ""
    )
    if not user_id:
        return None
    return User(user_id=user_id, name=name or "member")


def current_user(request: Request) -> User | None:
    raw = request.headers.get("x-ms-client-principal")
    if raw:
        return principal_to_user(
            raw,
            request.headers.get("x-ms-client-principal-id", ""),
            request.headers.get("x-ms-client-principal-name", ""),
        )
    # local testing only, header is ignored unless DEV_AUTH=1
    dev = request.headers.get("x-dev-user")
    if dev and get_settings().dev_auth:
        return User(user_id=f"dev-{dev}", name=dev)
    return None


def require_user(request: Request) -> User:
    user = current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="sign in first")
    return user
