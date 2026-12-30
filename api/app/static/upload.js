// upload page: ask for a SAS link, PUT straight to blob, then save the details
const form = document.getElementById("up-form");
const statusLine = document.getElementById("up-status");
const bar = document.getElementById("up-bar");

function putToBlob(url, file) {
  // XHR rather than fetch, fetch has no upload progress events
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", url);
    xhr.setRequestHeader("x-ms-blob-type", "BlockBlob");
    xhr.setRequestHeader("Content-Type", file.type);
    xhr.upload.onprogress = (e) => {
      if (!e.lengthComputable) return;
      const pct = Math.round((e.loaded / e.total) * 100);
      bar.style.width = `${pct}%`;
      bar.textContent = `${pct}%`;
    };
    xhr.onload = () => (xhr.status < 300 ? resolve() : reject(new Error(`blob upload failed (${xhr.status})`)));
    xhr.onerror = () => reject(new Error("blob upload failed, network or CORS"));
    xhr.send(file);
  });
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const file = document.getElementById("up-file").files[0];
  if (!file) return;
  const go = document.getElementById("up-go");
  go.disabled = true;
  document.getElementById("up-bar-wrap").classList.remove("d-none");
  try {
    statusLine.textContent = "Getting an upload link...";
    const ticket = await wf.api("/api/upload-url", {
      method: "POST",
      body: JSON.stringify({ file_name: file.name, content_type: file.type, size_bytes: file.size }),
    });
    statusLine.textContent = "Uploading to storage...";
    await putToBlob(ticket.upload_url, file);
    statusLine.textContent = "Saving details...";
    await wf.api("/api/videos", {
      method: "POST",
      body: JSON.stringify({
        clip_id: ticket.clip_id,
        blob_name: ticket.blob_name,
        title: document.getElementById("up-title").value,
        credit: document.getElementById("up-credit").value,
        note: document.getElementById("up-note").value,
      }),
    });
    statusLine.textContent = "Uploaded. The worker is making the 360p and 720p versions now.";
    setTimeout(() => (location.href = "/"), 1500);
  } catch (err) {
    statusLine.textContent = err.message;
    go.disabled = false;
  }
});

wf.loadMe().then((me) => {
  if (!me.signed_in) {
    document.getElementById("need-login").classList.remove("d-none");
    document.getElementById("up-go").disabled = true;
  }
});
