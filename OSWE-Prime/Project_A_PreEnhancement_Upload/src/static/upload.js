const fileInput = document.getElementById('file');
const uploadBtn = document.getElementById('upload');
const status = document.getElementById('status');

window.__status_history = window.__status_history || [];
function pushStatus(s) {
  try { window.__status_history.push({status:s, t:Date.now()}); } catch (_) {}
  status.textContent = s;
}

uploadBtn.addEventListener('click', async () => {
  const f = fileInput.files[0];
  if (!f) {
    status.textContent = 'No file selected';
    return;
  }
  pushStatus('Uploading...');
  const form = new FormData();
  form.append('file', f);
  try {
    const url = '/upload' + (window.location.search || '');
    const resp = await fetch(url, { method: 'POST', body: form });
    const j = await resp.json();
    if (j.status === 'success') {
      pushStatus('Upload completed (status: success)');
    } else {
      pushStatus('Upload failed: ' + (j.error || 'unknown'));
    }
  } catch (err) {
    pushStatus('Upload failed: ' + err.message);
  }
});
