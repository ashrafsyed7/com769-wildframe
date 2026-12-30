# WildFrame

Wildlife clip sharing site for COM769 coursework 2 (Ulster University), by Mohamood Ashraf Syed.

A signed-in user uploads a nature clip straight to Blob storage through a short-lived SAS link. A queue message starts an event-driven Container Apps Job that makes a 360p copy, a 720p copy and a poster with FFmpeg, adds hashtags from Azure AI Vision and holds back anything Content Safety flags. The feed, likes and comments are served by a FastAPI container app backed by Cosmos DB.

| Part | Where |
|---|---|
| API and pages (FastAPI, Jinja, Bootstrap) | `api/` |
| Transcode worker (Container Apps Job) | `worker/` |
| Tests (pytest) | `api/tests`, `worker/tests` |
| Cloud Shell names | `scripts/env.sh` |

Run the tests: `pip install -r requirements-dev.txt && pytest`

Run the API locally: `cd api && DEV_AUTH=1 uvicorn app.main:app --reload --port 8000`

Clips used for seeding come from Pexels contributors under the Pexels licence and are credited on each clip.
