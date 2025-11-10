import os
import io
import time
import threading
from flask import Flask, request, send_from_directory, jsonify, Response
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder='static')
ROOT = os.path.dirname(__file__)
UPLOAD_DIR = os.path.join(ROOT, '..', 'results')
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Shared upload progress state: {upload_id: {'total':int, 'received':int, 'done':bool}}
upload_state = {}
state_lock = threading.Lock()

@app.route('/')
def index():
    return send_from_directory(os.path.join(ROOT, 'static'), 'index.html')

@app.route('/events/<upload_id>')
def events(upload_id):
    def event_stream():
        last = -1
        while True:
            with state_lock:
                st = upload_state.get(upload_id, None)
            if st is None:
                time.sleep(0.05)
                continue
            received = st.get('received', 0)
            total = st.get('total', 0) or 1
            percent = int(received / total * 100)
            if percent != last or st.get('done'):
                yield f'data: {{"progress": {percent}, "received": {received}, "total": {total}, "done": {str(st.get("done", False)).lower()}}}\n\n'
                last = percent
            if st.get('done'):
                break
            time.sleep(0.05)
    return Response(event_stream(), mimetype='text/event-stream')

@app.route('/state/<upload_id>')
def state(upload_id):
    with state_lock:
        st = upload_state.get(upload_id)
    if not st:
        return jsonify({'error': 'not_found'}), 404
    return jsonify(st)

@app.route('/upload', methods=['POST'])
def upload():
    # Server delta: supports reporting progress via /events/{upload_id} SSE endpoint.
    upload_id = request.args.get('upload_id', default=str(time.time()))
    throttle = request.args.get('throttle_ms', type=int, default=0)
    drop_after_percent = request.args.get('drop_after_percent', type=int)
    corrupt = request.args.get('corrupt', type=int, default=0)
    f = request.files.get('file')
    if not f:
        return jsonify({'status':'failure', 'error':'no_file'}), 400
    filename = secure_filename(f.filename or 'upload.bin')
    save_path = os.path.join(UPLOAD_DIR, filename)
    total = request.content_length or 0
    with state_lock:
        upload_state[upload_id] = {'total': total, 'received': 0, 'done': False}
    size = 0
    with open(save_path, 'wb') as out:
        chunk = f.stream.read(8192)
        while chunk:
            out.write(chunk)
            size += len(chunk)
            with state_lock:
                upload_state[upload_id]['received'] = size
            if corrupt and size > 1024 * 10:
                with state_lock:
                    upload_state[upload_id]['done'] = True
                return jsonify({'status':'failure','error':'corrupt_chunk'}), 400
            if drop_after_percent and total and (size / total * 100) >= drop_after_percent:
                with state_lock:
                    upload_state[upload_id]['done'] = True
                time.sleep(0.1)
                return jsonify({'status':'failure','error':'network_timeout'}), 500
            if throttle:
                time.sleep(throttle / 1000.0)
            chunk = f.stream.read(8192)
    with state_lock:
        upload_state[upload_id]['done'] = True
        upload_state[upload_id]['received'] = size
    return jsonify({'status':'success','url':f'/uploads/{filename}'})

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5002)
