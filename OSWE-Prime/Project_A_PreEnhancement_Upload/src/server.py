import os
import io
import time
from flask import Flask, request, send_from_directory, jsonify
from werkzeug.utils import secure_filename

app = Flask(__name__, static_folder='static')
ROOT = os.path.dirname(__file__)
UPLOAD_DIR = os.path.join(ROOT, '..', 'results')
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.route('/')
def index():
    return send_from_directory(os.path.join(ROOT, 'static'), 'index.html')

@app.route('/upload', methods=['POST'])
def upload():
    # Simple upload handler that saves the file and returns success/failure.
    # Supports simulated network drops via query params for testing.
    f = request.files.get('file')
    if not f:
        return jsonify({'status':'failure', 'error':'no_file'}), 400
    filename = secure_filename(f.filename or 'upload.bin')
    save_path = os.path.join(UPLOAD_DIR, filename)
    # Simulation flags
    drop_after_percent = request.args.get('drop_after_percent', type=int)
    corrupt = request.args.get('corrupt', type=int, default=0)
    size = 0
    content = f.stream
    # Write in chunks and simulate drop/corrupt
    with open(save_path, 'wb') as out:
        chunk = content.read(8192)
        while chunk:
            out.write(chunk)
            size += len(chunk)
            # If corrupt: pretend server detects corruption and aborts
            if corrupt and size > 1024 * 10:
                return jsonify({'status':'failure','error':'corrupt_chunk'}), 400
            # If drop_after_percent specified, we need file length to decide; simulate by size
            if drop_after_percent and size > 0:
                # Use request.content_length when available to compute percent
                total = request.content_length or 0
                if total and (size / total * 100) >= drop_after_percent:
                    time.sleep(0.1)
                    return jsonify({'status':'failure','error':'network_timeout'}), 500
            time.sleep(0.001)
            chunk = content.read(8192)
    return jsonify({'status':'success','url':f'/uploads/{filename}'})

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5001)
