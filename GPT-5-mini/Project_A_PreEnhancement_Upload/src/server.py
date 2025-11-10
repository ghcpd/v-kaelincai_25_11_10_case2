from flask import Flask, request, jsonify, send_from_directory, render_template_string
import os
import time

app = Flask(__name__, static_folder='static')

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), '..', 'data', 'uploads')
os.makedirs(UPLOAD_DIR, exist_ok=True)

INDEX_HTML = """
<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>Pre-Enhancement Upload</title>
  </head>
  <body>
    <h1>Upload (Pre-Enhancement)</h1>
    <input id="file" type="file" />
    <button id="btn">Upload</button>
    <div id="status">正在上传... (Uploading...)</div>
    <script>
      document.getElementById('btn').onclick = function(){
        const f = document.getElementById('file').files[0];
        if(!f) return alert('pick file');
        const xhr = new XMLHttpRequest();
        xhr.open('POST','/upload');
        xhr.onload = function(){ document.getElementById('status').innerText = xhr.responseText; };
        const fd = new FormData(); fd.append('file', f);
        xhr.send(fd);
      };
    </script>
  </body>
</html>
"""


@app.route('/')
def index():
    return render_template_string(INDEX_HTML)


@app.route('/upload', methods=['POST'])
def upload():
    # baseline: accepts file and replies when done; client shows vague message
    f = request.files.get('file')
    if not f:
        return 'no file', 400
    filename = f.filename or f"upload_{int(time.time())}"
    out_path = os.path.join(UPLOAD_DIR, filename)
    # save naively
    f.save(out_path)
    return jsonify({'status': 'ok', 'path': f'/data/uploads/{filename}'})


if __name__ == '__main__':
    app.run(port=8000)
