from flask import Flask, request, jsonify, send_from_directory, render_template_string, Response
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
    <title>Post-Enhancement Upload</title>
    <style>
      #bar{width:400px;background:#eee;height:24px;border:1px solid #ccc}
      #inner{height:24px;background:#4caf50;width:0%}
    </style>
  </head>
  <body>
    <h1>Upload (Post-Enhancement)</h1>
    <input id="file" type="file" />
    <button id="btn">Upload</button>
    <div id="bar"><div id="inner"></div></div>
    <div id="percent">0%</div>
    <div id="status"></div>
    <script>
      document.getElementById('btn').onclick = function(){
        const f = document.getElementById('file').files[0];
        if(!f) return alert('pick file');
        const xhr = new XMLHttpRequest();
        xhr.open('POST','/upload');
        xhr.upload.onprogress = function(e){
          if(e.lengthComputable){
            const p = Math.round((e.loaded / e.total) * 100);
            document.getElementById('inner').style.width = p + '%';
            document.getElementById('percent').innerText = p + '%';
          }
        };
        xhr.onload = function(){
          try{ var j = JSON.parse(xhr.responseText); if(j.status=='success'){ document.getElementById('status').innerText='Success: '+j.url } else { document.getElementById('status').innerText='Failure: '+j.error } }catch(e){ document.getElementById('status').innerText = xhr.responseText }
        };
        xhr.onerror = function(){ document.getElementById('status').innerText = 'Failure: network error' };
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
    f = request.files.get('file')
    if not f:
        return jsonify({'status':'failure','error':'no_file'}), 400
    filename = f.filename or f"upload_{int(time.time())}"
    out_path = os.path.join(UPLOAD_DIR, filename)
    # Save in chunks to simulate streaming and allow progress
    try:
        with open(out_path, 'wb') as out:
            chunk = f.stream.read(8192)
            while chunk:
                out.write(chunk)
                chunk = f.stream.read(8192)
        return jsonify({'status':'success','url': f'/data/uploads/{filename}'})
    except Exception as e:
        return jsonify({'status':'failure','error': str(e)}), 500


if __name__ == '__main__':
    app.run(port=9000)
