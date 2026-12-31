# WildFrame diagrams F01 to F05 as one .drawio file
# plumbing from drawio_page_lib.py, look set to Ashraf's own style (02 / 05 section 15)
# run: python wildframe_diagrams.py WildFrame_F01-F05.drawio

import sys
from xml.sax.saxutils import escape, quoteattr

FONT = "Century Gothic"
TEXT = "#22302A"
PAL = {
    "api": ("#E9F0E6", "#6E8F68"),
    "worker": ("#EEF2DE", "#8B9A4E"),
    "storage": ("#F6EFDF", "#B8954A"),
    "platform": ("#EFEEEA", "#8A877C"),
    "ai": ("#E3EFEC", "#5D8C84"),
    "ext": ("#FFFFFF", "#8A877C"),
}
ACCENT = "#D9A441"
LINE = "#3E5446"
ICON = "img/lib/azure2/"

# top-to-bottom flow, solid lanes with a header bar, rounded corners on connectors, open arrows
STYLE = {
    "box": "rounded=1;absoluteArcSize=1;arcSize=14;",
    "edge": "edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;",
    "end_arrow": "open",
}


class Page:
    def __init__(self, pid, name):
        self.pid, self.name, self.cells, self.n = pid, name, [], 0

    def nid(self):
        self.n += 1
        return f"{self.pid}c{self.n}"

    def add(self, cid, value, style, x, y, w, h, vertex=True):
        self.cells.append(
            f'<mxCell id="{cid}" value={quoteattr(value)} style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'
        )

    def box(self, x, y, w, h, html, kind="api", fs=11, icon=None, accent=False, align="center"):
        fill, stroke = PAL[kind]
        cid = self.nid()
        stroke = ACCENT if accent else stroke
        # icon sits top left, so the text moves right to make room
        pad = "spacingLeft=34;" if icon else ""
        style = (
            f"{STYLE['box']}whiteSpace=wrap;html=1;fontFamily={FONT};fontSize={fs};fontColor={TEXT};"
            f"fillColor={fill};strokeColor={stroke};strokeWidth={2.5 if accent else 1.5};"
            f"align={align};verticalAlign=middle;{pad}"
        )
        self.add(cid, html, style, x, y, w, h)
        if icon:
            self.icon(x + 8, y + 8, 26, icon)
        return cid

    def icon(self, x, y, s, path):
        cid = self.nid()
        style = f"image;aspect=fixed;html=1;points=[];image={ICON}{path};"
        self.add(cid, "", style, x, y, s, s)
        return cid

    def lane(self, x, y, w, h, label, kind="platform", fs=12):
        fill, stroke = PAL[kind]
        cid = self.nid()
        style = (
            f"swimlane;startSize=26;html=1;whiteSpace=wrap;fontFamily={FONT};fontSize={fs};fontStyle=1;"
            f"fontColor=#FFFFFF;fillColor=#1F3B2D;swimlaneFillColor={fill};strokeColor={stroke};"
            f"strokeWidth=1.5;align=left;spacingLeft=10;rounded=0;collapsible=0;"
        )
        self.add(cid, label, style, x, y, w, h)
        return cid

    def text(self, x, y, w, h, html, fs=11, align="left", extra=""):
        cid = self.nid()
        style = (
            f"text;html=1;whiteSpace=wrap;fontFamily={FONT};fontSize={fs};fontColor={TEXT};"
            f"align={align};verticalAlign=middle;{extra}"
        )
        self.add(cid, html, style, x, y, w, h)
        return cid

    def note(self, x, y, w, h, html, fs=10):
        cid = self.nid()
        style = (
            f"shape=note;size=12;whiteSpace=wrap;html=1;fontFamily={FONT};fontSize={fs};fontColor={TEXT};"
            f"fillColor=#FFFDF5;strokeColor={ACCENT};align=left;spacingLeft=8;verticalAlign=middle;"
        )
        self.add(cid, html, style, x, y, w, h)
        return cid

    def edge(
        self,
        src,
        tgt,
        label="",
        pts=(),
        exit=None,
        entry=None,
        dashed=False,
        color=LINE,
        lx=0,
        ly=0,
        fs=10,
        pos=0,
    ):
        cid = self.nid()
        style = (
            f"{STYLE['edge']}html=1;endArrow={STYLE['end_arrow']};endFill=0;endSize=8;strokeColor={color};"
            f"strokeWidth=1.4;fontFamily={FONT};fontSize={fs};fontColor={TEXT};labelBackgroundColor=#FFFFFF;"
            f"{'dashed=1;' if dashed else ''}"
        )
        if exit:
            style += f"exitX={exit[0]};exitY={exit[1]};exitDx=0;exitDy=0;"
        if entry:
            style += f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;"
        points = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in pts)
        arr = f'<Array as="points">{points}</Array>' if pts else ""
        off = f'<mxPoint x="{lx}" y="{ly}" as="offset"/>' if (lx or ly) else ""
        self.cells.append(
            f'<mxCell id="{cid}" value={quoteattr(label)} style="{style}" edge="1" parent="1" '
            f'source="{src}" target="{tgt}"><mxGeometry x="{pos}" relative="1" as="geometry">{arr}{off}'
            f"</mxGeometry></mxCell>"
        )
        return cid

    def line(
        self, x1, y1, x2, y2, label="", dashed=False, end="open", color=LINE, ly=-8, fs=10, width=1.4, pts=()
    ):
        """Free connector, used for sequence messages and lifelines."""
        cid = self.nid()
        style = (
            f"html=1;rounded=1;endArrow={end};endFill=0;endSize=8;strokeColor={color};strokeWidth={width};"
            f"fontFamily={FONT};fontSize={fs};fontColor={TEXT};{'dashed=1;' if dashed else ''}"
            f"labelBackgroundColor=none;verticalAlign=bottom;align=center;"
        )
        points = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in pts)
        arr = f'<Array as="points">{points}</Array>' if pts else ""
        self.cells.append(
            f'<mxCell id="{cid}" value={quoteattr(label)} style="{style}" edge="1" parent="1">'
            f'<mxGeometry relative="1" as="geometry"><mxPoint x="{x1}" y="{y1}" as="sourcePoint"/>'
            f'<mxPoint x="{x2}" y="{y2}" as="targetPoint"/>{arr}<mxPoint x="0" y="{ly}" as="offset"/>'
            f"</mxGeometry></mxCell>"
        )
        return cid

    def bar(self, x, y, h, kind="api"):
        """Activation bar on a lifeline."""
        fill, stroke = PAL[kind]
        cid = self.nid()
        style = f"rounded=0;html=1;fillColor={fill};strokeColor={stroke};strokeWidth=1.2;"
        self.add(cid, "", style, x - 5, y, 10, h)
        return cid

    def title(self, x, y, w, label):
        return self.text(x, y, w, 30, f"<b>{escape(label)}</b>", fs=16)

    def xml(self, w, h):
        body = "".join(self.cells)
        return (
            f'<diagram id="{self.pid}" name={quoteattr(self.name)}><mxGraphModel dx="1400" dy="900" grid="1" '
            f'gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
            f'pageWidth="{w}" pageHeight="{h}" background="#FFFFFF" math="0" shadow="0"><root><mxCell id="0"/>'
            f'<mxCell id="1" parent="0"/>{body}</root></mxGraphModel></diagram>'
        )


def t(title, *lines, small=10):
    rest = "".join(f"<br><span style='font-size:{small}px'>{escape(x)}</span>" for x in lines)
    return f"<b>{escape(title)}</b>{rest}"


NAMES = {
    "api": "Web API / front end",
    "worker": "Worker job",
    "storage": "Storage",
    "platform": "Platform / environment",
    "ai": "AI services",
    "ext": "Outside Azure",
}


def legend(p, x, y, kinds, lines=True):
    rows = len(kinds) + (2 if lines else 0)
    p.add(
        p.nid(),
        "",
        f"rounded=0;html=1;fillColor=#FFFFFF;strokeColor=#8A877C;strokeWidth=1;",
        x,
        y,
        200,
        30 + rows * 22,
    )
    p.text(x + 10, y + 4, 180, 20, "<b>Legend</b>", fs=11)
    for i, k in enumerate(kinds):
        fill, stroke = PAL[k]
        p.add(
            p.nid(),
            "",
            f"rounded=1;arcSize=20;html=1;fillColor={fill};strokeColor={stroke};strokeWidth=1.5;",
            x + 10,
            y + 30 + i * 22,
            22,
            14,
        )
        p.text(x + 40, y + 27 + i * 22, 150, 20, escape(NAMES[k]), fs=10)
    if lines:
        yy = y + 30 + len(kinds) * 22
        p.line(x + 10, yy + 7, x + 34, yy + 7)
        p.text(x + 40, yy - 3, 150, 20, "call or data flow", fs=10)
        p.line(x + 10, yy + 29, x + 34, yy + 29, dashed=True)
        p.text(x + 40, yy + 19, 150, 20, "async, trigger or reply", fs=10)


def f01():
    p = Page("f01", "F01 System architecture")
    p.title(30, 14, 700, "F01  WildFrame system architecture (web, queue, worker)")
    legend(p, 950, 14, ["api", "worker", "storage", "ai", "platform", "ext"])

    p.lane(30, 60, 900, 120, "Outside Azure")
    user = p.box(60, 100, 240, 64, t("Browser", "masonry gallery, upload page, lightbox 360p/720p"), "ext")
    gh = p.box(640, 100, 260, 64, t("GitHub", "OAuth app (sign-in), Actions CI/CD, ghcr.io images"), "ext")

    p.lane(30, 210, 900, 190, "Container Apps environment cae-wildframe  (norwayeast, Consumption profile)")
    api = p.box(
        60,
        260,
        360,
        120,
        t(
            "wildframe-api  (container app)",
            "FastAPI + Jinja, built-in GitHub auth",
            "HTTP rule 20 concurrent, 0 to 5 replicas",
            "multiple revisions: blue / green",
            "feed cache-aside 10 s, gzip, telemetry",
        ),
        "api",
        icon="other/Worker_Container_App.svg",
    )
    job = p.box(
        520,
        260,
        380,
        120,
        t(
            "wildframe-worker  (Container Apps Job)",
            "Event trigger, KEDA azure-queue, queueLength 1",
            "0 to 5 executions, 1 vCPU / 2 GiB, 900 s timeout",
            "FFmpeg: 360p, 720p, poster",
        ),
        "worker",
        icon="other/Worker_Container_App.svg",
    )

    p.lane(30, 430, 900, 220, "Data, AI and monitoring")
    q = p.box(50, 480, 140, 90, t("Queue", "transcode-jobs"), "storage", icon="general/Storage_Queue.svg")
    cos = p.box(
        204,
        480,
        190,
        90,
        t("Cosmos DB, free tier", "germanywestcentral", "appdb 1,000 RU/s", "clips · comments"),
        "storage",
        icon="databases/Azure_Cosmos_DB.svg",
    )
    blob = p.box(
        430,
        480,
        140,
        90,
        t("Blob storage", "videos/raw", "media/renditions"),
        "storage",
        icon="general/Blob_Block.svg",
    )
    ai = p.box(
        584,
        480,
        150,
        90,
        t("Vision F0", "Content Safety F0", "canadacentral"),
        "ai",
        icon="ai_machine_learning/Computer_Vision.svg",
    )
    mon = p.box(
        750,
        480,
        150,
        90,
        t("App Insights", "Log Analytics", "0.1 GB/day cap"),
        "platform",
        icon="management_governance/Application_Insights.svg",
    )
    p.text(50, 590, 300, 20, "Queue and Blob: storage account stwildframenoe (norwayeast)", fs=9)

    p.edge(user, api, "pages, feed, likes, comments", exit=(0.5, 1), entry=(0.3333, 0), pos=-0.6)
    p.edge(
        user,
        blob,
        "PUT clip, 15 min SAS (valet key)",
        exit=(0.9, 1),
        entry=(0.3214, 0),
        pts=((276, 195), (475, 195)),
        pos=-0.49,
    )
    p.edge(gh, job, "job image", exit=(0.6231, 1), entry=(0.7395, 0), dashed=True, pos=-0.6)
    p.edge(
        gh,
        api,
        "sign-in, new revision",
        exit=(0.1500, 1),
        entry=(0.9167, 0),
        pts=((679, 245), (390, 245)),
        dashed=True,
        pos=0.17,
    )
    p.edge(api, q, "send job", exit=(0.1667, 1), entry=(0.5, 0), pos=-0.5)
    p.edge(api, cos, "feed, clip, like, comment", exit=(0.75, 1), entry=(0.6632, 0), pos=-0.5)
    p.edge(
        q,
        job,
        "KEDA polls queue length every 30 s",
        exit=(0.5, 1),
        entry=(0.15, 1),
        pts=((120, 625), (577, 625)),
        dashed=True,
        pos=-0.1,
    )
    p.edge(job, blob, "renditions", exit=(0.0526, 1), entry=(0.7857, 0), pos=-0.5)
    p.edge(job, ai, "tags, safety", exit=(0.3658, 1), entry=(0.5, 0), pos=-0.5)
    p.edge(job, cos, "", exit=(0, 0.875), entry=(0.9263, 0), pts=((500, 365), (500, 420), (380, 420)))
    p.edge(
        job,
        mon,
        "telemetry",
        exit=(1, 0.5),
        entry=(0.5, 0),
        pts=((915, 320), (915, 465), (825, 465)),
        dashed=True,
        pos=0.55,
    )
    return p.xml(1180, 680)


def f02():
    p = Page("f02", "F02 Upload and transcode sequence")
    p.title(30, 14, 800, "F02  Upload and transcode sequence (one clip)")
    cols = [
        ("Browser", "ext"),
        ("wildframe-api", "api"),
        ("Blob storage", "storage"),
        ("Queue", "storage"),
        ("KEDA + job", "platform"),
        ("Worker execution", "worker"),
        ("Vision + Safety", "ai"),
        ("Cosmos DB", "storage"),
    ]
    xs = [85 + i * 150 for i in range(len(cols))]
    top, bottom = 60, 770
    for (name, kind), x in zip(cols, xs):
        p.box(x - 58, top, 116, 40, f"<b>{escape(name)}</b>", kind, fs=10)
        p.line(x, top + 40, x, bottom, end="none", dashed=True, color="#8A877C", width=1)
    B, A, S, Q, K, W, V, C = xs
    y = 130
    # activation bars first so the arrows sit on top
    p.bar(A, y - 6, 36, "api")
    p.bar(A, y + 104, 90, "api")
    p.bar(K, y + 254, 26, "platform")
    p.bar(W, y + 290, 340, "worker")

    def msg(a, b, label, yy, dashed=False):
        off = 5 if b > a else -5
        p.line(a + (5 if a in (A, W, K) and b > a else 0), yy, b - off, yy, label, dashed=dashed)

    msg(B, A, "1  POST /api/upload-url", y)
    msg(A, B, "2  SAS link (15 min)", y + 28, dashed=True)
    msg(B, S, "3  PUT raw/{clip_id}.mp4 (201)", y + 70)
    msg(B, A, "4  POST /api/videos (202)", y + 110)
    msg(A, C, "5  create clip, status processing", y + 140)
    msg(A, Q, "6  send job message", y + 170)
    msg(K, Q, "7  poll queue length (30 s)", y + 230, dashed=True)
    msg(K, W, "8  start execution", y + 270)
    msg(W, Q, "9  receive, hidden for 900 s", y + 310)
    msg(W, S, "10  download raw clip", y + 350)
    # self call for the transcode
    p.line(W + 5, y + 385, W + 5, y + 425, "", pts=((W + 60, y + 385), (W + 60, y + 425)))
    p.text(W + 66, y + 390, 160, 34, "11  FFmpeg 360p, 720p, poster", fs=10)
    msg(W, S, "12  upload renditions + poster", y + 460)
    msg(W, V, "13  tags + image check (poster)", y + 500)
    msg(W, C, "14  ready or hidden, tags, proc stats", y + 540)
    msg(W, Q, "15  delete message", y + 580)
    msg(W, K, "16  execution Succeeded", y + 620, dashed=True)
    p.note(
        40,
        790,
        600,
        44,
        "<b>Measured:</b> first clip (12 s, 4.0 MB) finished in 53 s inside the job. "
        "Encode per minute of video: 360p about 9 s, 720p about 43 s (E1-6, E2-3).",
    )
    p.note(
        660,
        790,
        520,
        44,
        "<b>On failure:</b> message returns after 900 s; after 3 attempts the clip is marked failed and the message deleted.",
    )
    return p.xml(1220, 860)


def f03():
    p = Page("f03", "F03 CI/CD with blue/green")
    p.title(30, 14, 800, "F03  CI/CD pipeline with a blue/green rollout")
    legend(p, 950, 14, ["api", "worker", "platform", "ext"])
    p.lane(30, 60, 400, 600, "GitHub Actions  ci-cd.yml")
    trg = p.box(
        60,
        100,
        340,
        56,
        t("Push to main, manual, nightly 01:30 UTC, PR", "PR and nightly: GitHub-hosted runner only"),
        "ext",
    )
    test = p.box(
        60, 190, 340, 70, t("test", "Black check, 26 pytest tests (real FFmpeg)", "run #3: 33 s"), "platform"
    )
    build = p.box(
        60,
        295,
        340,
        70,
        t("build", "api + worker images to ghcr.io, tag = commit", "run #3: 47 s"),
        "platform",
    )
    login = p.box(
        60,
        400,
        340,
        60,
        t(
            "deploy: OIDC login, then az containerapp",
            "user-assigned identity, Contributor on rg-wildframe only",
        ),
        "platform",
        icon="identity/Managed_Identities.svg",
    )
    note = p.note(
        60,
        490,
        340,
        150,
        "<b>Runner</b><br>Push runs use the self-hosted runner in the Codespace "
        "(fallback while GitHub's hosted runners were held up on 30 Dec). Fork pull requests never reach it.<br><br>"
        "<b>Rollback</b>: set weights back to blue 100.",
    )

    p.lane(470, 60, 450, 600, "Azure Container Apps  wildframe-api")
    g0 = p.box(
        500, 100, 390, 60, t("1  green revision at 0%", "pin blue by name, update image, label green"), "api"
    )
    smoke = p.box(
        500,
        195,
        390,
        60,
        t("2  smoke test on the green label URL", "/api/health + x-wildframe-version, /api/feed"),
        "api",
    )
    c20 = p.box(500, 290, 390, 60, t("3  canary: blue 80 / green 20", "held for 120 s"), "api", accent=True)
    full = p.box(
        500, 385, 390, 60, t("4  promote: green 100 / blue 0", "old revision keeps the blue label"), "api"
    )
    wk = p.box(500, 480, 390, 56, t("5  worker job on the same image tag"), "worker")
    res = p.note(
        500,
        565,
        390,
        80,
        "<b>Measured, runs #3 and #5 (31 Dec):</b> a probe at about 1.4 req/s saw "
        "<b>0 errors while traffic moved</b>; green took about 17% during 80/20 (E2-8).",
    )

    p.edge(trg, test, "", exit=(0.5, 1), entry=(0.5, 0))
    p.edge(test, build, "pass", exit=(0.5, 1), entry=(0.5, 0))
    p.edge(build, login, "push or manual", exit=(0.5, 1), entry=(0.5, 0))
    p.edge(login, g0, "", exit=(1, 0.5), entry=(0, 0.5), pts=((450, 430), (450, 130)))
    p.edge(g0, smoke, "", exit=(0.5, 1), entry=(0.5, 0))
    p.edge(smoke, c20, "healthy", exit=(0.5, 1), entry=(0.5, 0))
    p.edge(c20, full, "120 s", exit=(0.5, 1), entry=(0.5, 0))
    p.edge(full, wk, "", exit=(0.5, 1), entry=(0.5, 0))
    return p.xml(1180, 690)


def f04():
    p = Page("f04", "F04 Scaling topology")
    p.title(30, 14, 800, "F04  Two scaling paths: HTTP rule for the API, queue scaler for the worker")
    legend(p, 950, 14, ["api", "worker", "storage", "platform", "ext"])
    p.lane(30, 60, 430, 620, "Read path (viewers)")
    req = p.box(
        60,
        100,
        370,
        56,
        t("Viewers: feed, tag filter, comments", "Locust 20 users (baseline) and 100 users (burst)"),
        "ext",
    )
    ing = p.box(
        60, 190, 370, 56, t("Container Apps ingress", "HTTPS, traffic weights per revision"), "platform"
    )
    rule = p.box(
        60,
        280,
        370,
        66,
        t("HTTP scale rule", "20 concurrent requests per replica, min 0, max 5"),
        "platform",
        accent=True,
    )
    reps = p.box(
        60,
        380,
        370,
        70,
        t(
            "wildframe-api replicas (0.5 vCPU, 1 GiB)",
            "20 users: 1 replica   ·   100 users: 5 (cap) in under 25 s",
            "from zero: first request 10.7 s (cold start)",
        ),
        "api",
    )
    cos = p.box(
        60,
        485,
        370,
        80,
        t(
            "Cosmos DB 1,000 RU/s (free tier)",
            "burst before cache: 95 req/s, peak 80% RU, p95 3.3 s",
            "after cache-aside: 302 req/s, peak 42% RU, p95 0.89 s",
        ),
        "storage",
        icon="databases/Azure_Cosmos_DB.svg",
    )
    p.text(
        60,
        580,
        370,
        80,
        "<i>The cache took about 3.3 RU per request down to about 0.6, so the same five replicas carried three times the load (E2-6, E2-9).</i>",
        fs=10,
    )

    p.lane(500, 60, 420, 620, "Write path (uploads)")
    up = p.box(530, 100, 360, 56, t("Uploads", "10 jobs queued at once (replay, E2-10)"), "ext")
    q = p.box(
        530,
        190,
        360,
        56,
        t("Queue transcode-jobs", "absorbs the burst (queue-based load levelling)"),
        "storage",
        icon="general/Storage_Queue.svg",
    )
    keda = p.box(
        530,
        280,
        360,
        66,
        t("KEDA azure-queue scaler", "queueLength 1, polling every 30 s, max 5 executions"),
        "platform",
        accent=True,
    )
    exe = p.box(
        530,
        380,
        360,
        70,
        t(
            "Job executions (1 vCPU, 2 GiB, one message each)",
            "5 running 17 s after the burst",
            "freed slots refilled only on the next 30 s poll",
        ),
        "worker",
    )
    done = p.box(
        530,
        485,
        360,
        80,
        t(
            "Result",
            "10 clips done in 3 min 41 s (605 s of job time)",
            "about 2.7x faster than one at a time",
        ),
        "worker",
    )

    for a, b, lab in (
        (req, ing, ""),
        (ing, rule, "concurrency"),
        (rule, reps, "add or remove replicas"),
        (reps, cos, "queries"),
    ):
        p.edge(a, b, lab, exit=(0.5, 1), entry=(0.5, 0))
    for a, b, lab in (
        (up, q, "send"),
        (q, keda, "queue length"),
        (keda, exe, "start executions"),
        (exe, done, ""),
    ):
        p.edge(a, b, lab, exit=(0.5, 1), entry=(0.5, 0), dashed=(lab == "queue length"))
    return p.xml(1180, 700)


def f05():
    p = Page("f05", "F05 Cosmos document model")
    p.title(30, 14, 800, "F05  Cosmos DB document model (database appdb)")
    db = p.box(
        330,
        60,
        440,
        64,
        t(
            "appdb  ·  1,000 RU/s shared across containers",
            "free tier, Session consistency, germanywestcentral",
        ),
        "storage",
        icon="databases/Azure_Cosmos_DB.svg",
        accent=True,
    )
    mono = "<div style='text-align:left;font-family:Consolas,monospace;font-size:10px'>"
    lc = p.lane(30, 160, 520, 400, "Container clips  ·  partition key /uploaderId", kind="storage")
    p.text(40, 192, 500, 18, "<i>example document (first seeded clip)</i>", fs=10)
    p.box(
        55,
        214,
        470,
        200,
        mono + '{<br>&nbsp; "id": "8f3c...e1",  "uploaderId": "375320918",<br>'
        '&nbsp; "uploaderName": "ashrafsyed7",<br>'
        '&nbsp; "title": "Deer grazing at the forest edge",  "status": "ready",<br>'
        '&nbsp; "tags": ["#outdoor", "#deer", "#grass"],<br>'
        '&nbsp; "likes": 1,  "comments": 1,  "createdAt": "2026-12-30T...Z",<br>'
        '&nbsp; "rawBlob", "posterBlob", "r360Blob", "r720Blob",<br>'
        '&nbsp; "safe": true,  "moderation": {...},<br>'
        '&nbsp; "proc": {"dur_s", "t360_s", "t720_s", "r360_bytes", "r720_bytes"}<br>}</div>',
        "storage",
    )
    p.text(
        55,
        424,
        470,
        126,
        "<b>Tags</b> are stored as hashtags (#deer); the tag bar sends them bare and the API adds the # back.<br>"
        "<b>Feed query</b> (cross-partition): status in (processing, ready), optional ARRAY_CONTAINS tag, "
        "ORDER BY createdAt DESC, LIMIT 30. Needs a query-plan round trip, so each replica caches it for 10 s.<br>"
        "<b>Counters:</b> likes and comments use a patch incr on this document.",
        fs=10,
    )

    lm = p.lane(580, 160, 510, 400, "Container comments  ·  partition key /clipId", kind="storage")
    p.text(590, 192, 490, 18, "<i>example documents</i>", fs=10)
    p.box(
        605,
        214,
        460,
        100,
        mono + '{ "id": "c71a...",  "clipId": "8f3c...e1",  "type": "comment",<br>'
        '&nbsp; "authorId": "375320918",  "author": "ashrafsyed7",<br>'
        '&nbsp; "text": "...",  "createdAt": "..." }</div>',
        "storage",
    )
    p.box(
        605,
        330,
        460,
        84,
        mono + '{ "id": "like-375320918",  "clipId": "8f3c...e1",<br>'
        '&nbsp; "type": "like",  "userId": "375320918" }</div>',
        "storage",
    )
    p.text(
        605,
        424,
        460,
        126,
        "<b>One like per user:</b> the id is fixed per user, so a second like is rejected (409) "
        "and the count does not change.<br><b>Comments query</b> stays in one partition (clipId), the cheapest kind of query.",
        fs=10,
    )
    p.edge(db, lc, "", exit=(0.25, 1), entry=(0.85, 0))
    p.edge(db, lm, "", exit=(0.75, 1), entry=(0.85, 0))
    return p.xml(1180, 590)


pages = [f01(), f02(), f03(), f04(), f05()]
out = (
    '<mxfile host="app.diagrams.net" agent="wildframe_diagrams.py" version="24.0.0" type="device">'
    + "".join(pages)
    + "</mxfile>"
)
open(sys.argv[1], "w", encoding="utf-8").write(out)
print("pages", len(pages), "bytes", len(out))
