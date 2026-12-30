# WildFrame api: FastAPI app serving the html pages and the json api
# run locally with: uvicorn app.main:app --reload --port 8000

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles

# telemetry has to be set up before the app object exists
if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
    from azure.monitor.opentelemetry import configure_azure_monitor

    configure_azure_monitor()

from . import routes_clips, routes_pages, routes_social  # noqa: E402
from .settings import get_settings  # noqa: E402

app = FastAPI(title="WildFrame", version=os.getenv("APP_VERSION", "dev"))
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
app.include_router(routes_pages.router)
app.include_router(routes_clips.router)
app.include_router(routes_social.router)

# second optimisation, off unless GZIP_MIN_BYTES is set
if get_settings().gzip_min_bytes > 0:
    app.add_middleware(GZipMiddleware, minimum_size=get_settings().gzip_min_bytes)


@app.middleware("http")
async def add_version(request, call_next):
    resp = await call_next(request)
    # handy for the blue/green test, shows which revision answered
    resp.headers["x-wildframe-version"] = app.version
    return resp
