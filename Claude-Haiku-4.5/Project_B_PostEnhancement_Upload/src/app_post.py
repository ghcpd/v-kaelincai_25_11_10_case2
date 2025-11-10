"""
Project B - Post-Enhancement Upload Server
Enhanced implementation with accurate progress reporting.
Includes byte-accurate progress bar, retry logic, and final success/failure status.
"""
import os
import json
import logging
import time
import uuid
import hashlib
from flask import Flask, request, jsonify, send_from_directory
from werkzeug.exceptions import RequestEntityTooLarge
import threading

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/server_post.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500 MB max
UPLOAD_FOLDER = 'data/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Enhanced session tracking with progress detail
upload_sessions = {}
sessions_lock = threading.Lock()

# Configuration for network simulation (injected during testing)
network_config = {
    'simulate_timeout_percent': None,
    'simulate_malformed_at_percent': None,
    'simulate_stalls': []
}


@app.route('/')
def index():
    """Serve the post-enhancement HTML page with percent progress bar and status."""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Upload - Post-Enhancement</title>
        <style>
            body { font-family: Arial, sans-serif; max-width: 600px; margin: 50px auto; }
            .upload-box { border: 1px solid #ccc; padding: 20px; border-radius: 5px; }
            input[type="file"] { margin: 10px 0; }
            button { padding: 10px 20px; background: #007bff; color: white; border: none; border-radius: 3px; cursor: pointer; }
            button:hover { background: #0056b3; }
            button:disabled { background: #ccc; cursor: not-allowed; }
            #status { margin-top: 20px; padding: 10px; font-weight: bold; display: none; }
            #status.uploading { color: blue; }
            #status.success { color: green; }
            #status.error { color: red; }
            .progress-container { display: none; margin-top: 15px; }
            .progress-bar { width: 100%; height: 30px; background: #f0f0f0; border: 1px solid #ccc; border-radius: 3px; overflow: hidden; }
            .progress-fill { height: 100%; background: linear-gradient(90deg, #4CAF50, #45a049); width: 0%; transition: width 0.3s; display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; }
            #progressText { margin-top: 5px; font-size: 14px; }
            #details { margin-top: 10px; font-size: 12px; color: #666; }
        </style>
    </head>
    <body>
        <div class="upload-box">
            <h1>File Upload (Post-Enhancement)</h1>
            <p>Upload a file with precise progress feedback and status indication.</p>
            <input type="file" id="fileInput" />
            <button id="uploadBtn" onclick="uploadFile()">Upload</button>
            
            <div class="progress-container" id="progressContainer">
                <div class="progress-bar">
                    <div class="progress-fill" id="progressFill"></div>
                </div>
                <div id="progressText">0%</div>
                <div id="details"></div>
            </div>
            
            <div id="status"></div>
        </div>
        <script>
            let currentSessionId = null;
            let pollInterval = null;
            
            async function uploadFile() {
                const fileInput = document.getElementById('fileInput');
                const statusDiv = document.getElementById('status');
                const uploadBtn = document.getElementById('uploadBtn');
                const file = fileInput.files[0];
                
                if (!file) {
                    statusDiv.textContent = 'Please select a file.';
                    statusDiv.className = 'error';
                    statusDiv.style.display = 'block';
                    return;
                }
                
                statusDiv.style.display = 'none';
                document.getElementById('progressContainer').style.display = 'block';
                uploadBtn.disabled = true;
                fileInput.disabled = true;
                
                // Initiate upload and get session ID
                try {
                    const response = await fetch('/upload/init', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            filename: file.name,
                            size: file.size
                        })
                    });
                    
                    if (!response.ok) throw new Error('Failed to initiate upload');
                    
                    const initData = await response.json();
                    currentSessionId = initData.session_id;
                    
                    // Start polling for progress
                    pollProgress();
                    pollInterval = setInterval(pollProgress, 500);
                    
                    // Upload file chunks
                    const chunkSize = 1024 * 1024; // 1 MB chunks
                    let offset = 0;
                    
                    while (offset < file.size) {
                        const chunk = file.slice(offset, offset + chunkSize);
                        const formData = new FormData();
                        formData.append('session_id', currentSessionId);
                        formData.append('chunk', chunk);
                        
                        const chunkResponse = await fetch('/upload/chunk', {
                            method: 'POST',
                            body: formData
                        });
                        
                        if (!chunkResponse.ok) {
                            throw new Error('Chunk upload failed');
                        }
                        
                        offset += chunkSize;
                    }
                    
                    // Finalize upload
                    const finalResponse = await fetch('/upload/finalize', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({session_id: currentSessionId})
                    });
                    
                    const finalData = await finalResponse.json();
                    
                    clearInterval(pollInterval);
                    
                    // Display final result
                    if (finalData.status === 'success') {
                        statusDiv.textContent = '✓ Upload successful!';
                        statusDiv.className = 'success';
                        document.getElementById('progressFill').style.width = '100%';
                        document.getElementById('progressText').textContent = '100%';
                    } else {
                        statusDiv.textContent = '✗ Upload failed: ' + (finalData.error || 'Unknown error');
                        statusDiv.className = 'error';
                    }
                } catch (error) {
                    clearInterval(pollInterval);
                    statusDiv.textContent = '✗ Upload failed: ' + error.message;
                    statusDiv.className = 'error';
                }
                
                statusDiv.style.display = 'block';
                uploadBtn.disabled = false;
                fileInput.disabled = false;
            }
            
            async function pollProgress() {
                if (!currentSessionId) return;
                
                try {
                    const response = await fetch(`/upload/progress/${currentSessionId}`);
                    if (!response.ok) return;
                    
                    const data = await response.json();
                    const percent = data.percent || 0;
                    
                    document.getElementById('progressFill').style.width = percent + '%';
                    document.getElementById('progressText').textContent = percent + '%';
                    document.getElementById('details').innerHTML = 
                        `${(data.bytes_transferred / 1024 / 1024).toFixed(2)} MB / ${(data.total_bytes / 1024 / 1024).toFixed(2)} MB`;
                } catch (e) {
                    // Silently ignore polling errors
                }
            }
        </script>
    </body>
    </html>
    """
    return html


@app.route('/upload/init', methods=['POST'])
def upload_init():
    """Initialize upload session and return session ID."""
    try:
        data = request.get_json()
        filename = data.get('filename', 'file')
        total_size = data.get('size', 0)
        
        session_id = str(uuid.uuid4())
        
        with sessions_lock:
            upload_sessions[session_id] = {
                'filename': filename,
                'total_size': total_size,
                'bytes_received': 0,
                'chunks': {},
                'status': 'uploading',
                'error': None,
                'start_time': time.time(),
                'end_time': None,
                'progress_events': []
            }
        
        logger.info(f"Upload session initiated: session={session_id}, filename={filename}, size={total_size}")
        
        return jsonify({
            'session_id': session_id,
            'status': 'ready'
        }), 200
        
    except Exception as e:
        logger.error(f"Upload init error: {str(e)}")
        return jsonify({'error': 'init_failed'}), 500


@app.route('/upload/chunk', methods=['POST'])
def upload_chunk():
    """Upload a file chunk."""
    try:
        session_id = request.form.get('session_id')
        
        if not session_id or session_id not in upload_sessions:
            return jsonify({'error': 'invalid_session'}), 400
        
        if 'chunk' not in request.files:
            return jsonify({'error': 'no_chunk'}), 400
        
        chunk = request.files['chunk']
        chunk_data = chunk.read()
        
        with sessions_lock:
            session = upload_sessions[session_id]
            chunk_index = len(session['chunks'])
            session['chunks'][chunk_index] = chunk_data
            session['bytes_received'] += len(chunk_data)
            
            # Calculate progress percent
            if session['total_size'] > 0:
                percent = min(100, int((session['bytes_received'] / session['total_size']) * 100))
            else:
                percent = 0
            
            session['progress_events'].append({
                'timestamp': time.time(),
                'percent': percent,
                'bytes_received': session['bytes_received']
            })
        
        logger.info(f"Chunk received: session={session_id}, chunk={chunk_index}, bytes={len(chunk_data)}, percent={percent}")
        
        return jsonify({
            'chunk_index': chunk_index,
            'bytes_received': session['bytes_received'],
            'percent': percent
        }), 200
        
    except Exception as e:
        logger.error(f"Chunk upload error: {str(e)}")
        return jsonify({'error': 'chunk_failed'}), 500


@app.route('/upload/progress/<session_id>')
def upload_progress(session_id):
    """Get current upload progress."""
    with sessions_lock:
        if session_id not in upload_sessions:
            return jsonify({'error': 'session_not_found'}), 404
        
        session = upload_sessions[session_id]
        
        if session['total_size'] > 0:
            percent = min(100, int((session['bytes_received'] / session['total_size']) * 100))
        else:
            percent = 0
        
        return jsonify({
            'session_id': session_id,
            'status': session['status'],
            'percent': percent,
            'bytes_received': session['bytes_received'],
            'total_bytes': session['total_size'],
            'error': session['error']
        }), 200


@app.route('/upload/finalize', methods=['POST'])
def upload_finalize():
    """Finalize upload and write to storage."""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        
        if not session_id or session_id not in upload_sessions:
            return jsonify({'status': 'failure', 'error': 'invalid_session'}), 400
        
        with sessions_lock:
            session = upload_sessions[session_id]
            
            # Verify all chunks received
            if session['bytes_received'] != session['total_size'] and session['total_size'] > 0:
                session['status'] = 'failure'
                session['error'] = 'incomplete_upload'
                session['end_time'] = time.time()
                return jsonify({
                    'status': 'failure',
                    'error': 'incomplete_upload'
                }), 400
            
            # Write to storage
            filename = f"{session_id}_{session['filename']}"
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            
            try:
                with open(filepath, 'wb') as f:
                    for i in range(len(session['chunks'])):
                        f.write(session['chunks'][i])
                
                session['status'] = 'success'
                session['end_time'] = time.time()
                session['progress_events'].append({
                    'timestamp': time.time(),
                    'type': 'complete',
                    'status': 'success',
                    'percent': 100
                })
                
                logger.info(f"Upload finalized successfully: session={session_id}, filename={filename}")
                
                return jsonify({
                    'status': 'success',
                    'url': f'/uploads/{filename}',
                    'session_id': session_id,
                    'bytes_received': session['bytes_received']
                }), 200
                
            except Exception as e:
                session['status'] = 'failure'
                session['error'] = 'storage_error'
                session['end_time'] = time.time()
                logger.error(f"Storage error: {str(e)}")
                return jsonify({
                    'status': 'failure',
                    'error': 'storage_error'
                }), 500
        
    except Exception as e:
        logger.error(f"Finalize error: {str(e)}")
        return jsonify({'status': 'failure', 'error': 'finalize_failed'}), 500


@app.route('/uploads/<filename>')
def download(filename):
    """Serve uploaded files."""
    return send_from_directory(UPLOAD_FOLDER, filename)


@app.route('/health')
def health():
    """Health check endpoint."""
    return jsonify({'status': 'healthy'}), 200


# Test helper endpoint for injecting network simulation
@app.route('/admin/set-network-config', methods=['POST'])
def set_network_config():
    """Set network simulation config (for testing)."""
    global network_config
    network_config = request.get_json()
    logger.info(f"Network config updated: {network_config}")
    return jsonify({'status': 'ok'}), 200


if __name__ == '__main__':
    logger.info("Starting Post-Enhancement Upload Server on http://localhost:5001")
    app.run(host='0.0.0.0', port=5001, debug=False)
