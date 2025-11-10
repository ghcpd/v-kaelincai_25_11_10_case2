const fileInput = document.getElementById('file');
const uploadBtn = document.getElementById('upload');
const status = document.getElementById('status');
const barInner = document.getElementById('bar_inner');

window.__progress_history = window.__progress_history || [];
function pushProgress(p) {
  try { window.__progress_history.push({progress: p.progress, received: p.received, total: p.total, t: Date.now(), done: p.done}); } catch (_) {}
  barInner.style.width = p.progress + '%';
  status.textContent = `Uploading... ${p.progress}%`;
}
function pushStatus(s){
  try { window.__progress_history.push({event: s, t: Date.now()}); } catch (_){ }
  status.textContent = s;
}

async function startUpload(withRetry=true) {
  const f = fileInput.files[0];
  if (!f) {
    pushStatus('No file selected');
    return;
  }
  // Use an upload id for matching SSE
  const upload_id = 'u' + (Date.now());
  const eventsUrl = `/events/${upload_id}` + window.location.search;
  const uploadUrl = `/upload?upload_id=${upload_id}` + window.location.search;

  const evt = new EventSource(eventsUrl);
  evt.onmessage = (ev) => {
    try { const d = JSON.parse(ev.data); pushProgress(d); if (d.done) { pushStatus('Upload completed (status: success)'); evt.close(); } } catch(e) {}
  };
  evt.onerror = () => {
    pushStatus('EventSource error');
  };

  const form = new FormData();
  form.append('file', f);
  let attempt = 0;
  while (true) {
    try {
      attempt++;
      pushStatus('Uploading...');
      const resp = await fetch(uploadUrl, {method: 'POST', body: form});
      const j = await resp.json();
      if (j.status === 'success') {
        // Server will have updated SSE to 100% and d.done true; we still set final status
        pushStatus('Upload completed (status: success)');
        break;
      } else {
        pushStatus('Upload failed: ' + (j.error || 'unknown'));
        if (!withRetry || attempt >= 3) break;
      }
    } catch (err) {
      pushStatus('Upload failed: ' + err.message);
      if (!withRetry || attempt >= 3) break;
      await new Promise(r => setTimeout(r, 1000 * attempt));
    }
  }
}

uploadBtn.addEventListener('click', () => startUpload(true));
