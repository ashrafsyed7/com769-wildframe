// gallery page: masonry feed, tag filter and the lightbox player
const grid = document.getElementById("grid");
const tagbar = document.getElementById("tagbar");
const viewer = new bootstrap.Modal(document.getElementById("viewer"));
let clips = [];
let openClip = null;
let activeTag = new URLSearchParams(location.search).get("tag");
let pollTimer = null;

function cardHtml(c) {
  const top = c.poster_url
    ? `<img src="${c.poster_url}" alt="${wf.esc(c.title)}" loading="lazy">`
    : `<div class="wf-wait"><span class="badge wf-badge">processing</span></div>`;
  const tags = c.tags.slice(0, 4).map((t) => `<span class="wf-chip">${wf.esc(t)}</span>`).join(" ");
  return `<article class="wf-card" data-id="${c.id}">
      ${top}
      <div class="wf-cap">
        <h3>${wf.esc(c.title)}</h3>
        <div class="d-flex flex-wrap gap-1 mb-1">${tags}</div>
        <div class="small text-muted">${wf.esc(c.uploader_name)} · ${c.likes} likes · ${c.comments} comments</div>
      </div>
    </article>`;
}

function drawTags() {
  const seen = new Set();
  clips.forEach((c) => c.tags.forEach((t) => seen.add(t)));
  if (activeTag) seen.add("#" + activeTag);
  const chips = [...seen].slice(0, 14).map((t) => {
    const bare = t.replace(/^#/, "");
    const on = bare === activeTag ? " on" : "";
    return `<button class="wf-chip${on}" data-tag="${wf.esc(bare)}">${wf.esc(t)}</button>`;
  });
  tagbar.innerHTML = chips.join("");
}

async function loadFeed() {
  const q = activeTag ? `?tag=${encodeURIComponent(activeTag)}` : "";
  const data = await wf.api(`/api/feed${q}`);
  clips = data.clips;
  grid.innerHTML = clips.map(cardHtml).join("");
  document.getElementById("empty").classList.toggle("d-none", clips.length > 0);
  drawTags();
  // keep checking while something is still transcoding
  clearTimeout(pollTimer);
  if (clips.some((c) => c.status === "processing")) {
    pollTimer = setTimeout(loadFeed, 15000);
  }
}

function setQuality(q) {
  const player = document.getElementById("v-player");
  const src = q === "720" ? openClip.url_720 : openClip.url_360;
  if (!src) return;
  // keep the position when swapping quality
  const at = player.currentTime;
  const playing = !player.paused;
  player.src = src;
  player.currentTime = at;
  if (playing) player.play();
  document.querySelectorAll("[data-q]").forEach((b) => b.classList.toggle("on", b.dataset.q === q));
}

async function loadComments() {
  const data = await wf.api(`/api/videos/${openClip.id}/comments`);
  document.getElementById("v-comments").innerHTML = data.comments
    .map((m) => `<li class="mb-1"><strong>${wf.esc(m.author)}</strong> ${wf.esc(m.text)}</li>`)
    .join("") || `<li class="text-muted">No comments yet.</li>`;
}

function openViewer(id) {
  openClip = clips.find((c) => c.id === id);
  if (!openClip) return;
  document.getElementById("v-title").textContent = openClip.title;
  document.getElementById("v-likes").textContent = openClip.likes;
  document.getElementById("v-credit").textContent = openClip.credit;
  document.getElementById("v-note").textContent = openClip.note;
  document.getElementById("v-tags").innerHTML = openClip.tags
    .map((t) => `<span class="wf-chip">${wf.esc(t)}</span>`).join(" ");
  const player = document.getElementById("v-player");
  player.poster = openClip.poster_url || "";
  player.removeAttribute("src");
  // phones start on the small file, wider screens on 720p
  setQuality(window.innerWidth < 768 ? "360" : "720");
  loadComments();
  viewer.show();
}

grid.addEventListener("click", (e) => {
  const card = e.target.closest(".wf-card");
  if (!card) return;
  const clip = clips.find((c) => c.id === card.dataset.id);
  if (clip && clip.status === "ready") openViewer(clip.id);
});

tagbar.addEventListener("click", (e) => {
  const chip = e.target.closest("[data-tag]");
  if (!chip) return;
  activeTag = chip.dataset.tag === activeTag ? null : chip.dataset.tag;
  history.replaceState(null, "", activeTag ? `/?tag=${encodeURIComponent(activeTag)}` : "/");
  loadFeed();
});

document.querySelectorAll("[data-q]").forEach((b) => b.addEventListener("click", () => setQuality(b.dataset.q)));

document.getElementById("viewer").addEventListener("hidden.bs.modal", () => {
  document.getElementById("v-player").pause();
});

function needLogin() {
  if (wf.me.signed_in) return false;
  location.href = `/.auth/login/github?post_login_redirect_uri=/`;
  return true;
}

document.getElementById("v-like").addEventListener("click", async (e) => {
  if (needLogin()) return;
  const res = await wf.api(`/api/videos/${openClip.id}/like`, {
    method: "POST",
    body: JSON.stringify({ uploader_id: openClip.uploader_id }),
  });
  openClip.likes = res.likes;
  document.getElementById("v-likes").textContent = res.likes;
  e.currentTarget.classList.add("liked");
});

document.getElementById("v-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  if (needLogin()) return;
  const box = document.getElementById("v-text");
  await wf.api(`/api/videos/${openClip.id}/comments`, {
    method: "POST",
    body: JSON.stringify({ uploader_id: openClip.uploader_id, text: box.value }),
  });
  box.value = "";
  openClip.comments += 1;
  loadComments();
});

wf.loadMe();
loadFeed().catch((err) => {
  grid.innerHTML = `<p class="text-danger">Could not load the feed: ${wf.esc(err.message)}</p>`;
});
