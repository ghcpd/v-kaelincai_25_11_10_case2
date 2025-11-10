from fastapi import FastAPI, UploadFile, File, Request
from fastapi.responses import HTMLResponse, JSONResponse
import asyncio
import os
from pathlib import Path

app = FastAPI()
UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@app.get("/", response_class=HTMLResponse)
async def index():
    html = """
    <!doctype html>
    <html>
      <body>
        <h1>Baseline Upload Page (Pre-Enhancement)</h1>
        <input type="file" id="file" />
        <button id="upload">Upload</button>
        <div id="status"></div>
        <script>
        const btn=document.querySelector('#upload');
        btn.addEventListener('click', async ()=>{
            const f = document.querySelector('#file').files[0];
            if(!f) { alert('choose a file'); return; }
            const form = new FormData();
            form.append('file', f);
            document.querySelector('#status').innerText = '正在上传...';
            try {
                    // pass through URL query params to allow simulate flags
                    const params = window.location.search || '';
                    const resp = await fetch('/upload'+params, {method: 'POST', body: form});
                const json = await resp.json();
                if(json.status==='success') document.querySelector('#status').innerText = 'Upload complete';
                else document.querySelector('#status').innerText = 'Upload failed: '+json.error;
            } catch(e) {
                document.querySelector('#status').innerText = 'Upload failed: '+e.message;
            }
        });
        </script>
      </body>
    </html>
    """
    return HTMLResponse(html)

@app.post('/upload')
async def upload(request: Request, file: UploadFile = File(...)):
    # Accept query params for simulation
    params = request.query_params
    delay_ms = int(params.get('delay', '0'))
    drop_at = int(params.get('drop_at', '0'))
    corrupt_at = int(params.get('corrupt_at', '0'))
    path = UPLOAD_DIR / file.filename
    bytes_written = 0
    try:
        with open(path, 'wb') as f:
            while True:
                chunk = await file.read(1024*64)
                if not chunk:
                    break
                f.write(chunk)
                bytes_written += len(chunk)
                if delay_ms:
                    await asyncio.sleep(delay_ms / 1000.0)
                if drop_at and bytes_written >= drop_at:
                    # simulate abrupt disconnect
                    raise Exception('simulated network drop')
                if corrupt_at and bytes_written >= corrupt_at:
                    # simulate server rejection
                    return JSONResponse({'status':'failure','error':'corrupted_chunk'}, status_code=400)
        return {'status':'success','url': '/uploads/'+file.filename}
    except Exception as e:
        if path.exists():
            try:
                path.unlink()
            except Exception:
                pass
        return JSONResponse({'status':'failure','error': str(e)}, status_code=500)

@app.get('/uploads/{name}')
async def get_upload(name: str):
    p = UPLOAD_DIR / name
    if not p.exists():
        return JSONResponse({'status':'failure','error':'not_found'}, status_code=404)
    return JSONResponse({'status':'success','size': p.stat().st_size})
