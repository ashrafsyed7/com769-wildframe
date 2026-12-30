// shared bits for both pages: who is signed in, json helper, safe text
const wf = {
  me: { signed_in: false },

  async api(path, opts = {}) {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...opts,
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || `request failed (${res.status})`);
    }
    return res.json();
  },

  esc(text) {
    const d = document.createElement("div");
    d.textContent = text ?? "";
    return d.innerHTML;
  },

  async loadMe() {
    try {
      wf.me = await wf.api("/api/me");
    } catch {
      wf.me = { signed_in: false };
    }
    const who = document.getElementById("who");
    const back = encodeURIComponent(location.pathname);
    who.innerHTML = wf.me.signed_in
      ? `${wf.esc(wf.me.name)} · <a href="/.auth/logout?post_logout_redirect_uri=/">Sign out</a>`
      : `<a href="/.auth/login/github?post_login_redirect_uri=${back}">Sign in with GitHub</a>`;
    return wf.me;
  },
};
