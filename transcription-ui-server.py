#!/usr/bin/env python3
"""
Standalone transcription UI server with file selection and real-time progress
"""

import os
import subprocess
import json
import threading
import time
from pathlib import Path
from datetime import datetime
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
import mimetypes

# Global state
transcription_state = {
    "status": "idle",
    "current_file": "",
    "progress": 0,
    "total": 0,
    "completed": [],
    "errors": [],
    "start_time": None,
    "eta": None,
    "current_output": [],
    "files": []  # List of {name, status, progress}
}

class TranscriptionHandler(SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urlparse(self.path)

        if parsed_path.path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            self.wfile.write(self.get_html().encode())

        elif parsed_path.path == '/api/browse':
            query = parse_qs(parsed_path.query)
            path = query.get('path', [os.path.expanduser('~')])[0]
            self.send_json(self.browse_directory(path))

        elif parsed_path.path == '/api/status':
            self.send_json(transcription_state)

        else:
            super().do_GET()

    def do_POST(self):
        if self.path == '/api/transcribe':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode())

            # Start transcription in background thread
            thread = threading.Thread(target=self.run_transcription, args=(data,))
            thread.daemon = True
            thread.start()

            self.send_json({"status": "started"})

        elif self.path == '/api/stop':
            # Stop transcription
            transcription_state["status"] = "stopped"
            self.send_json({"status": "stopped"})

    def send_json(self, data):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def browse_directory(self, path):
        try:
            path = os.path.expanduser(path)
            if not os.path.exists(path):
                return {"error": "Path does not exist"}

            items = []

            # Add parent directory
            parent = os.path.dirname(path)
            if parent != path:
                items.append({
                    "name": "..",
                    "path": parent,
                    "type": "directory",
                    "size": 0
                })

            # List directory contents
            for item in sorted(os.listdir(path)):
                if item.startswith('.'):
                    continue

                item_path = os.path.join(path, item)
                is_dir = os.path.isdir(item_path)
                size = 0

                if not is_dir:
                    try:
                        size = os.path.getsize(item_path)
                    except:
                        size = 0

                items.append({
                    "name": item,
                    "path": item_path,
                    "type": "directory" if is_dir else "file",
                    "size": size,
                    "is_video": item.lower().endswith(('.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv'))
                })

            return {
                "current_path": path,
                "items": items
            }
        except Exception as e:
            return {"error": str(e)}

    def run_transcription(self, config):
        video_files = config['files']
        output_dir = config['output_dir']
        model = config.get('model', 'base')
        language = config.get('language', 'en')

        # Reset state and initialize file tracking
        file_list = []
        for video_file in video_files:
            file_list.append({
                "name": os.path.basename(video_file),
                "path": video_file,
                "status": "pending",
                "progress": 0
            })

        transcription_state.update({
            "status": "running",
            "progress": 0,
            "total": len(video_files),
            "completed": [],
            "errors": [],
            "start_time": time.time(),
            "current_output": [],
            "files": file_list
        })

        os.makedirs(output_dir, exist_ok=True)
        processing_times = []

        for idx, video_file in enumerate(video_files):
            if transcription_state["status"] == "stopped":
                break

            # Update file status to "processing"
            transcription_state["files"][idx]["status"] = "processing"
            transcription_state["files"][idx]["progress"] = 0
            transcription_state["current_file"] = os.path.basename(video_file)
            transcription_state["progress"] = idx

            # Calculate ETA
            if processing_times:
                avg_time = sum(processing_times) / len(processing_times)
                remaining = len(video_files) - idx
                eta_seconds = avg_time * remaining
                transcription_state["eta"] = int(eta_seconds)

            start_time = time.time()

            try:
                cmd = [
                    "python3", "-m", "whisper",
                    video_file,
                    "--model", model,
                    "--language", language,
                    "--output_format", "srt",
                    "--output_dir", output_dir
                ]

                process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )

                # Read output in real-time
                while True:
                    if transcription_state["status"] == "stopped":
                        process.kill()
                        break

                    output = process.stderr.readline()
                    if output == '' and process.poll() is not None:
                        break
                    if output:
                        transcription_state["current_output"].append(output.strip())
                        if len(transcription_state["current_output"]) > 50:
                            transcription_state["current_output"].pop(0)

                if process.returncode == 0 or process.returncode is None:
                    elapsed = time.time() - start_time
                    processing_times.append(elapsed)
                    transcription_state["completed"].append(os.path.basename(video_file))
                    transcription_state["files"][idx]["status"] = "completed"
                    transcription_state["files"][idx]["progress"] = 100
                else:
                    transcription_state["errors"].append({
                        "file": os.path.basename(video_file),
                        "error": "Process failed"
                    })
                    transcription_state["files"][idx]["status"] = "error"

            except Exception as e:
                transcription_state["errors"].append({
                    "file": os.path.basename(video_file),
                    "error": str(e)
                })
                transcription_state["files"][idx]["status"] = "error"

        transcription_state["status"] = "completed"
        transcription_state["progress"] = len(video_files)

    def get_html(self):
        return '''<!DOCTYPE html>
<html>
<head>
    <title>Video Transcription Tool</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #1a1a1a;
            color: #e0e0e0;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        h1 {
            color: #fff;
            margin-bottom: 30px;
            font-size: 28px;
        }
        .panel {
            background: #2a2a2a;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
        }
        .panel h2 {
            color: #fff;
            font-size: 18px;
            margin-bottom: 15px;
        }
        .file-browser {
            height: 400px;
            overflow-y: auto;
            background: #1a1a1a;
            border-radius: 4px;
            padding: 10px;
        }
        .file-item {
            padding: 10px;
            margin: 5px 0;
            background: #333;
            border-radius: 4px;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .file-item:hover {
            background: #404040;
        }
        .file-item.selected {
            background: #0066cc;
        }
        .file-icon {
            width: 20px;
            text-align: center;
        }
        .file-name {
            flex: 1;
        }
        .file-size {
            color: #888;
            font-size: 12px;
        }
        .path-bar {
            background: #333;
            padding: 10px;
            border-radius: 4px;
            margin-bottom: 10px;
            font-family: monospace;
            font-size: 14px;
        }
        .selected-files {
            max-height: 200px;
            overflow-y: auto;
            background: #1a1a1a;
            border-radius: 4px;
            padding: 10px;
            margin: 10px 0;
        }
        .selected-file {
            padding: 5px 10px;
            background: #333;
            border-radius: 4px;
            margin: 5px 0;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .remove-btn {
            background: #cc0000;
            color: white;
            border: none;
            padding: 5px 10px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 12px;
        }
        .remove-btn:hover {
            background: #ff0000;
        }
        input[type="text"] {
            width: 100%;
            padding: 10px;
            background: #333;
            border: 1px solid #555;
            border-radius: 4px;
            color: #fff;
            font-size: 14px;
        }
        select {
            padding: 10px;
            background: #333;
            border: 1px solid #555;
            border-radius: 4px;
            color: #fff;
            font-size: 14px;
            margin-right: 10px;
        }
        button {
            padding: 12px 24px;
            background: #0066cc;
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 16px;
            font-weight: 600;
        }
        button:hover {
            background: #0052a3;
        }
        button:disabled {
            background: #555;
            cursor: not-allowed;
        }
        .progress-container {
            margin: 20px 0;
        }
        .progress-bar {
            width: 100%;
            height: 30px;
            background: #333;
            border-radius: 15px;
            overflow: hidden;
            margin: 10px 0;
        }
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #0066cc, #00aaff);
            transition: width 0.3s;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: 600;
        }
        .file-progress-list {
            margin: 20px 0;
        }
        .file-progress-item {
            background: #1a1a1a;
            padding: 15px;
            margin: 10px 0;
            border-radius: 8px;
            border-left: 4px solid #555;
        }
        .file-progress-item.pending {
            border-left-color: #888;
        }
        .file-progress-item.processing {
            border-left-color: #00aaff;
            background: #1a2a3a;
        }
        .file-progress-item.completed {
            border-left-color: #00aa00;
            background: #1a2a1a;
        }
        .file-progress-item.error {
            border-left-color: #aa0000;
            background: #2a1a1a;
        }
        .file-progress-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }
        .file-progress-name {
            font-weight: 600;
            color: #fff;
        }
        .file-progress-status {
            font-size: 12px;
            padding: 4px 8px;
            border-radius: 4px;
            background: #333;
        }
        .file-progress-status.pending { color: #888; }
        .file-progress-status.processing { color: #00aaff; }
        .file-progress-status.completed { color: #00ff00; }
        .file-progress-status.error { color: #ff0000; }
        .file-progress-bar {
            width: 100%;
            height: 8px;
            background: #333;
            border-radius: 4px;
            overflow: hidden;
        }
        .file-progress-bar-fill {
            height: 100%;
            background: linear-gradient(90deg, #0066cc, #00aaff);
            transition: width 0.3s;
        }
        .file-progress-bar-fill.completed {
            background: linear-gradient(90deg, #00aa00, #00ff00);
        }
        .file-progress-bar-fill.error {
            background: linear-gradient(90deg, #aa0000, #ff0000);
        }
        .status-text {
            color: #aaa;
            margin: 10px 0;
        }
        .output-log {
            background: #1a1a1a;
            border-radius: 4px;
            padding: 10px;
            max-height: 200px;
            overflow-y: auto;
            font-family: monospace;
            font-size: 12px;
            color: #0f0;
        }
        .completed-list {
            max-height: 150px;
            overflow-y: auto;
        }
        .completed-item {
            padding: 5px 10px;
            background: #1a4d1a;
            border-radius: 4px;
            margin: 5px 0;
            color: #0f0;
        }
        .error-item {
            padding: 5px 10px;
            background: #4d1a1a;
            border-radius: 4px;
            margin: 5px 0;
            color: #f00;
        }
        .controls {
            display: flex;
            gap: 10px;
            align-items: center;
            flex-wrap: wrap;
        }
        .label {
            color: #aaa;
            font-size: 14px;
            margin-bottom: 5px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎬 Video Transcription Tool</h1>

        <div class="panel">
            <h2>1. Select Videos</h2>
            <div class="path-bar" id="currentPath"></div>
            <div class="file-browser" id="fileBrowser"></div>
            <div class="selected-files" id="selectedFiles"></div>
        </div>

        <div class="panel">
            <h2>2. Configure Settings</h2>
            <div class="label">Output Directory:</div>
            <input type="text" id="outputDir" placeholder="/path/to/output/folder">
            <br><br>
            <div class="controls">
                <div>
                    <div class="label">Model:</div>
                    <select id="model">
                        <option value="tiny">Tiny (Fastest)</option>
                        <option value="base" selected>Base (Recommended)</option>
                        <option value="small">Small (Accurate)</option>
                        <option value="medium">Medium (Very Accurate)</option>
                        <option value="large">Large (Most Accurate)</option>
                    </select>
                </div>
                <div>
                    <div class="label">Language:</div>
                    <select id="language">
                        <option value="en" selected>English</option>
                        <option value="zh">Chinese</option>
                        <option value="es">Spanish</option>
                        <option value="fr">French</option>
                        <option value="de">German</option>
                        <option value="ja">Japanese</option>
                        <option value="ko">Korean</option>
                    </select>
                </div>
                <button id="startBtn" onclick="startTranscription()">Start Transcription</button>
                <button id="stopBtn" onclick="stopTranscription()" style="background: #cc0000; display: none;">Stop</button>
            </div>
        </div>

        <div class="panel" id="progressPanel" style="display: none;">
            <h2>3. Progress</h2>
            <div class="progress-container">
                <div class="progress-bar">
                    <div class="progress-fill" id="progressFill">0%</div>
                </div>
                <div class="status-text" id="statusText"></div>
            </div>
            <div class="file-progress-list" id="fileProgressList"></div>
            <div class="output-log" id="outputLog"></div>
        </div>
    </div>

    <script>
        let currentPath = '';
        let selectedFiles = new Set();
        let statusInterval = null;

        // Initialize
        browseTo(localStorage.getItem('lastPath') || '~');
        document.getElementById('outputDir').value = localStorage.getItem('lastOutputDir') || '';

        async function browseTo(path) {
            const response = await fetch(`/api/browse?path=${encodeURIComponent(path)}`);
            const data = await response.json();

            if (data.error) {
                alert(data.error);
                return;
            }

            currentPath = data.current_path;
            document.getElementById('currentPath').textContent = currentPath;
            localStorage.setItem('lastPath', currentPath);

            const browser = document.getElementById('fileBrowser');
            browser.innerHTML = '';

            data.items.forEach(item => {
                const div = document.createElement('div');
                div.className = 'file-item';
                if (selectedFiles.has(item.path)) {
                    div.classList.add('selected');
                }

                const icon = item.type === 'directory' ? '📁' : (item.is_video ? '🎬' : '📄');
                const size = item.size > 0 ? formatSize(item.size) : '';

                div.innerHTML = `
                    <div class="file-icon">${icon}</div>
                    <div class="file-name">${item.name}</div>
                    <div class="file-size">${size}</div>
                `;

                div.onclick = () => {
                    if (item.type === 'directory') {
                        browseTo(item.path);
                    } else if (item.is_video) {
                        toggleFile(item.path);
                    }
                };

                browser.appendChild(div);
            });
        }

        function toggleFile(path) {
            if (selectedFiles.has(path)) {
                selectedFiles.delete(path);
            } else {
                selectedFiles.add(path);
            }
            updateSelectedFiles();
            browseTo(currentPath); // Refresh to update selection
        }

        function updateSelectedFiles() {
            const container = document.getElementById('selectedFiles');
            container.innerHTML = '';

            if (selectedFiles.size === 0) {
                container.innerHTML = '<div style="color: #888; padding: 10px;">No files selected</div>';
                return;
            }

            selectedFiles.forEach(path => {
                const div = document.createElement('div');
                div.className = 'selected-file';
                div.innerHTML = `
                    <span>${path.split('/').pop()}</span>
                    <button class="remove-btn" onclick="removeFile('${path}')">Remove</button>
                `;
                container.appendChild(div);
            });
        }

        function removeFile(path) {
            selectedFiles.delete(path);
            updateSelectedFiles();
            browseTo(currentPath);
        }

        async function startTranscription() {
            if (selectedFiles.size === 0) {
                alert('Please select at least one video file');
                return;
            }

            const outputDir = document.getElementById('outputDir').value;
            if (!outputDir) {
                alert('Please specify an output directory');
                return;
            }

            localStorage.setItem('lastOutputDir', outputDir);

            const config = {
                files: Array.from(selectedFiles),
                output_dir: outputDir,
                model: document.getElementById('model').value,
                language: document.getElementById('language').value
            };

            await fetch('/api/transcribe', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(config)
            });

            document.getElementById('startBtn').style.display = 'none';
            document.getElementById('stopBtn').style.display = 'inline-block';
            document.getElementById('progressPanel').style.display = 'block';

            statusInterval = setInterval(updateStatus, 1000);
        }

        async function stopTranscription() {
            await fetch('/api/stop', {method: 'POST'});
            clearInterval(statusInterval);
            document.getElementById('startBtn').style.display = 'inline-block';
            document.getElementById('stopBtn').style.display = 'none';
        }

        async function updateStatus() {
            const response = await fetch('/api/status');
            const data = await response.json();

            const progress = data.total > 0 ? Math.round((data.progress / data.total) * 100) : 0;
            document.getElementById('progressFill').style.width = progress + '%';
            document.getElementById('progressFill').textContent = progress + '%';

            let statusText = `Processing: ${data.current_file}<br>`;
            statusText += `Completed: ${data.completed.length} / ${data.total}<br>`;
            if (data.eta) {
                const minutes = Math.floor(data.eta / 60);
                const seconds = Math.floor(data.eta % 60);
                statusText += `ETA: ${minutes}m ${seconds}s`;
            }
            document.getElementById('statusText').innerHTML = statusText;

            // Update individual file progress bars
            const fileProgressList = document.getElementById('fileProgressList');
            if (data.files && data.files.length > 0) {
                fileProgressList.innerHTML = data.files.map(file => {
                    const statusEmoji = {
                        'pending': '⏳',
                        'processing': '⚙️',
                        'completed': '✅',
                        'error': '❌'
                    };
                    const statusText = {
                        'pending': 'Pending',
                        'processing': 'Processing...',
                        'completed': 'Completed',
                        'error': 'Error'
                    };

                    return `
                        <div class="file-progress-item ${file.status}">
                            <div class="file-progress-header">
                                <div class="file-progress-name">${statusEmoji[file.status]} ${file.name}</div>
                                <div class="file-progress-status ${file.status}">${statusText[file.status]}</div>
                            </div>
                            <div class="file-progress-bar">
                                <div class="file-progress-bar-fill ${file.status}" style="width: ${file.progress}%"></div>
                            </div>
                        </div>
                    `;
                }).join('');
            }

            // Update output log
            const outputLog = document.getElementById('outputLog');
            if (data.current_output.length > 0) {
                outputLog.innerHTML = data.current_output.join('<br>');
                outputLog.scrollTop = outputLog.scrollHeight;
            }

            if (data.status === 'completed' || data.status === 'stopped') {
                clearInterval(statusInterval);
                document.getElementById('startBtn').style.display = 'inline-block';
                document.getElementById('stopBtn').style.display = 'none';
            }
        }

        function formatSize(bytes) {
            if (bytes < 1024) return bytes + ' B';
            if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
            if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
            return (bytes / (1024 * 1024 * 1024)).toFixed(1) + ' GB';
        }

        updateSelectedFiles();
    </script>
</body>
</html>'''

def run_server(port=8080):
    server = HTTPServer(('localhost', port), TranscriptionHandler)
    print(f"=================================================================")
    print(f"🎬 Video Transcription UI Server")
    print(f"=================================================================")
    print(f"")
    print(f"Server running at: http://localhost:{port}")
    print(f"")
    print(f"Open this URL in your browser to use the transcription tool.")
    print(f"Press Ctrl+C to stop the server.")
    print(f"")
    print(f"=================================================================")

    # Try to open browser automatically
    import webbrowser
    webbrowser.open(f'http://localhost:{port}')

    server.serve_forever()

if __name__ == '__main__':
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8081
    run_server(port)
