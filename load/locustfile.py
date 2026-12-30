# WildFrame load test, read path only (feed, tag filter, comments)
# baseline: locust -f load/locustfile.py --headless -u 20 -r 2 -t 4m --host https://<api-fqdn> --csv load/results/baseline
# burst: WF_THINK=0 locust ... -u 100 -r 5 -t 2m (ask before running this one)

import os
import random

from locust import HttpUser, between, constant, task

TAGS = ["#bird", "#animal", "#nature", "#forest", "#water"]
# think time switched off for the burst run
THINK = float(os.getenv("WF_THINK", "1"))


class Viewer(HttpUser):
    wait_time = between(1, 3) if THINK else constant(0)
    clip_ids: list[tuple[str, str]] = []

    @task(6)
    def feed(self):
        with self.client.get("/api/feed", name="/api/feed", catch_response=True) as r:
            if r.status_code != 200:
                r.failure(f"status {r.status_code}")
                return
            clips = r.json().get("clips", [])
            if not clips:
                r.failure("empty feed")
                return
            self.clip_ids = [(c["id"], c["uploader_id"]) for c in clips if c["status"] == "ready"]

    @task(2)
    def feed_by_tag(self):
        tag = random.choice(TAGS)
        self.client.get("/api/feed", params={"tag": tag}, name="/api/feed?tag")

    @task(2)
    def comments(self):
        if not self.clip_ids:
            return
        clip_id, _ = random.choice(self.clip_ids)
        self.client.get(f"/api/videos/{clip_id}/comments", name="/api/videos/[id]/comments")
