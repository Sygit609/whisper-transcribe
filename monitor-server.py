#!/usr/bin/env python3
"""
Simple HTTP server to provide status data for the monitoring dashboard
Counts downloaded videos and completed transcripts
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import os
from pathlib import Path

# Configuration
VIDEO_DIR = "course-videos"
TRANSCRIPT_SRT_DIR = "transcripts/srt"
TRANSCRIPT_TXT_DIR = "transcripts/txt"
TOTAL_VIDEOS = 204
PORT = 8766

class StatusHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/status':
            # Count downloaded videos
            video_count = 0
            if os.path.exists(VIDEO_DIR):
                video_count = len(list(Path(VIDEO_DIR).glob("*.mp4")))

            # Count completed transcripts
            transcript_count = 0
            if os.path.exists(TRANSCRIPT_SRT_DIR):
                transcript_count = len(list(Path(TRANSCRIPT_SRT_DIR).glob("*.srt")))

            # Prepare response
            status_data = {
                "videos": {
                    "count": video_count,
                    "total": TOTAL_VIDEOS
                },
                "transcripts": {
                    "count": transcript_count,
                    "total": video_count  # Can only transcribe what's downloaded
                }
            }

            # Send response
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')  # Allow CORS
            self.end_headers()
            self.wfile.write(json.dumps(status_data).encode())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        # Suppress logging to keep terminal clean
        pass

def main():
    server_address = ('', PORT)
    httpd = HTTPServer(server_address, StatusHandler)

    print("=" * 60)
    print("📊 Monitor Server Running")
    print("=" * 60)
    print(f"Server listening on: http://localhost:{PORT}")
    print(f"Dashboard endpoint: http://localhost:{PORT}/status")
    print()
    print("Now open monitor-dashboard.html in your browser!")
    print()
    print("Press Ctrl+C to stop the server")
    print("=" * 60)

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\n✓ Server stopped")

if __name__ == "__main__":
    main()
