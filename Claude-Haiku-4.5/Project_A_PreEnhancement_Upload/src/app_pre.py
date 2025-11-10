"""
Project A - Pre-Enhancement Upload Server
Baseline implementation with vague "Uploading..." message.
No progress reporting or final status feedback.
"""
import os
import json
import logging
import time
import uuid
from flask import Flask, request, jsonify, send_from_directory
from werkzeug.exceptions import RequestEntityTooLarge
import threading

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/server_pre.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500 MB max
UPLOAD_FOLDER = 'data/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Simple in-memory session tracking
upload_sessions = {}
sessions_lock = threading.Lock()


@app.route('/')
def index():
    """Serve the pre-enhancement HTML page with vague "Uploading..." message."""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Upload - Pre-Enhancement</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 600px; margin: 50px auto; }
            .upload-box { border: 1px solid #ccc; padding: 20px; border-radius: 5px; }
            input[type="file"] { margin: 10px 0; }
            button { padding: 10px 20px; background: #007bff; color: white; border: none; border-radius: 3px; cursor: pointer; }
            button:hover { background: #0056b3; }
            #status { margin-top: 20px; padding: 10px; font-weight: bold; display: none; }
            #status.uploading { color: blue; }
            #status.success { color: green; }
            #status.error { color: red; }
        </style>
    </head>
    <body>
        <div class="upload-box">
            <h1>File Upload (Pre-Enhancement)</h1>
            <p>Upload a file to demonstrate baseline vague progress feedback.</p>
            <input type="file" id="fileInput" />
            <button onclick="uploadFile()">Upload</button>
            <div id="status"></div>
        </div>
        <script>
            async function uploadFile() {
                const fileInput = document.getElementById('fileInput');
                const statusDiv = document.getElementById('status');
                const file = fileInput.files[0];
                
                if (!file) {
                    statusDiv.textContent = 'Please select a file.';
                    statusDiv.className = 'error';
                    statusDiv.style.display = 'block';
                    return;
                }
                
                const formData = new FormData();
                formData.append('file', file);
                
                statusDiv.textContent = '正在上传…';
                statusDiv.className = 'uploading';
                statusDiv.style.display = 'block';
                
                try {
                    const response = await fetch('/upload', {
                        method: 'POST',
                        body: formData
                    });
                    
                    const result = await response.json();
                    
                    if (response.ok) {
                        statusDiv.textContent = '上传成功';
                        statusDiv.className = 'success';
                    } else {
                        statusDiv.textContent = '上传失败：' + result.error;
                        statusDiv.className = 'error';
                    }
                } catch (error) {
                    statusDiv.textContent = '上传失败：' + error.message;
                    statusDiv.className = 'error';
                }
            }
        </script>
    </body>
    </html>
    """
    return html


@app.route('/upload', methods=['POST'])
def upload():
    """Handle file upload with vague progress feedback (no detailed reporting)."""
    try:
        if 'file' not in request.files:
            return jsonify({'status': 'failure', 'error': 'no_file_provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'status': 'failure', 'error': 'empty_filename'}), 400
        
        # Generate unique filename and session
        session_id = str(uuid.uuid4())
        filename = f"{session_id}_{file.filename}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        
        # Track upload session
        with sessions_lock:
            upload_sessions[session_id] = {
                'filename': filename,
                'status': 'uploading',
                'bytes_received': 0,
                'total_bytes': None,
                'start_time': time.time()
            }
        
        logger.info(f"Upload started: session={session_id}, filename={file.filename}")
        
        # Save file - no progress reporting
        file.save(filepath)
        bytes_received = os.path.getsize(filepath)
        
        # Mark as complete
        with sessions_lock:
            upload_sessions[session_id]['status'] = 'success'
            upload_sessions[session_id]['bytes_received'] = bytes_received
            upload_sessions[session_id]['end_time'] = time.time()
        
        logger.info(f"Upload completed: session={session_id}, bytes={bytes_received}")
        
        return jsonify({
            'status': 'success',
            'url': f'/uploads/{filename}',
            'session_id': session_id,
            'bytes_received': bytes_received
        }), 200
        
    except RequestEntityTooLarge:
        logger.error("Upload rejected: file too large")
        return jsonify({
            'status': 'failure',
            'error': 'file_too_large'
        }), 413
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        return jsonify({
            'status': 'failure',
            'error': 'server_error'
        }), 500


@app.route('/uploads/<filename>')
def download(filename):
    """Serve uploaded files."""
    return send_from_directory(UPLOAD_FOLDER, filename)


@app.route('/status/<session_id>')
def status(session_id):
    """Query upload session status (minimal info, no progress)."""
    with sessions_lock:
        session = upload_sessions.get(session_id)
    
    if not session:
        return jsonify({'error': 'session_not_found'}), 404
    
    return jsonify({
        'session_id': session_id,
        'status': session['status'],
        'bytes_received': session['bytes_received']
    }), 200


@app.route('/health')
def health():
    """Health check endpoint."""
    return jsonify({'status': 'healthy'}), 200


if __name__ == '__main__':
    logger.info("Starting Pre-Enhancement Upload Server on http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=False)
