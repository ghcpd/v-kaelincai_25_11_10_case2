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
        <h1>Enhanced Upload Page (Post-Enhancement)</h1>
        <input type="file" id="file" />
        <button id="upload">Upload</button>
        <div id="status"></div>
        <div id="progressContainer" style="width: 80%; background: #eee; height: 25px; margin-top:10px; display:none;">
            <div id="bar" style="height:100%; background:green; width:0%"></div>
        </div>
        <script>
        const btn=document.querySelector('#upload');
        let retries = 0;
        async function doUpload(file){
            return new Promise((resolve, reject)=>{
                const xhr = new XMLHttpRequest();
                const params = window.location.search || '';
                xhr.open('POST','/upload'+params);
                xhr.upload.onprogress = function(e){
                    if(e.lengthComputable){
                        const pct = Math.round((e.loaded / e.total) * 100);
                        document.querySelector('#status').innerText = pct + '%';
                        document.querySelector('#progressContainer').style.display = 'block';
                        document.querySelector('#bar').style.width = pct + '%';
                    } else {
                        document.querySelector('#status').innerText = 'Uploading...';
                    }
                }
                xhr.onload = function(){
                    if(xhr.status >=200 && xhr.status <300){
                        resolve(JSON.parse(xhr.responseText));
                    } else {
                        reject(xhr.responseText);
                    }
                }
                xhr.onerror = function(){reject('network error');}
                const form = new FormData();
                form.append('file', file);
                xhr.send(form);
            });
        }

        btn.addEventListener('click', async ()=>{
            const f = document.querySelector('#file').files[0];
            if(!f) { alert('choose a file'); return; }
            document.querySelector('#status').innerText = '0%';
            const maxRetries = 2;
            while(retries <= maxRetries){
                try {
                    const j = await doUpload(f);
                    if(j.status === 'success'){
                        document.querySelector('#status').innerText = 'Success';
                        return;
                    }
                    else {
                        throw new Error(j.error || 'server error');
                    }
                } catch (err){
                    retries++;
                    if(retries > maxRetries){
                        document.querySelector('#status').innerText = 'Failure: '+err;
                        return;
                    }
                    document.querySelector('#status').innerText = 'Retrying...'+retries;
                    await new Promise(r=>setTimeout(r, 500));
                }
            }
        });
        </script>
      </body>
    </html>
    """
    return HTMLResponse(html)

@app.post('/upload')
async def upload(request: Request, file: UploadFile = File(...)):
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
                    raise Exception('simulated network drop')
                if corrupt_at and bytes_written >= corrupt_at:
                    return JSONResponse({'status':'failure','error':'corrupted_chunk'}, status_code=400)
        # finalize
        return {'status':'success','url': '/uploads/'+file.filename}
    except Exception as e:
        if path.exists():
            try:
                path.unlink()
            except Exception:
                pass
        return JSONResponse({'status':'failure','error': str(e)}, status_code=500)
*** End Patch