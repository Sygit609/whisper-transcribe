#!/usr/bin/env python3
"""
Script to transcribe all video files in a folder using OpenAI Whisper
with a real-time web UI for progress monitoring
"""

import os
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
import time
import json
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler
import socket

# Configuration
VIDEO_FOLDER = "/Users/chenweisun/Downloads/7 Figures Sales Training by Jeremy Miner"
OUTPUT_FOLDER = os.path.join(VIDEO_FOLDER, "transcriptions")
MODEL = "base"  # Options: tiny, base, small, medium, large
OUTPUT_FORMAT = "txt"  # Options: txt, vtt, srt, tsv, json, all
LANGUAGE = "en"  # English

# Progress tracking file
PROGRESS_FILE = "/Users/chenweisun/Documents/dlm3u8-master/transcription_progress.json"

# Create output folder if it doesn't exist
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

def update_progress(data):
    """Write progress data to JSON file"""
    with open(PROGRESS_FILE, 'w') as f:
        json.dump(data, f)

def get_video_duration(video_path):
    """Get video duration in seconds using ffprobe if available"""
    try:
        cmd = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
               '-of', 'default=noprint_wrappers=1:nokey=1', video_path]
        result = subprocess.run(cmd, capture_output=True, text=True)
        return float(result.stdout.strip())
    except:
        return None

# Get all video files
video_extensions = ('.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv')
video_files = [f for f in os.listdir(VIDEO_FOLDER)
               if f.lower().endswith(video_extensions) and os.path.isfile(os.path.join(VIDEO_FOLDER, f))]

print(f"Found {len(video_files)} video files to transcribe")
print(f"Output folder: {OUTPUT_FOLDER}")
print(f"Model: {MODEL}")
print("=" * 80)

# Track timing for ETA
total_videos = len(video_files)
completed_videos = 0
processing_times = []

# Initialize progress
update_progress({
    'total': total_videos,
    'completed': 0,
    'current': None,
    'eta': None,
    'status': 'starting',
    'videos': []
})

print(f"\n🌐 Open the progress dashboard:")
print(f"   file:///Users/chenweisun/Documents/dlm3u8-master/transcription_dashboard.html")
print("=" * 80)

# Transcribe each video
for idx, video_file in enumerate(video_files, 1):
    video_path = os.path.join(VIDEO_FOLDER, video_file)

    # Calculate ETA
    eta_str = None
    eta_minutes = None
    if processing_times:
        avg_time = sum(processing_times) / len(processing_times)
        remaining = total_videos - completed_videos
        eta_seconds = avg_time * remaining
        eta_time = datetime.now() + timedelta(seconds=eta_seconds)
        eta_str = eta_time.strftime('%I:%M:%S %p')
        eta_minutes = int(eta_seconds / 60)

    # Update progress
    update_progress({
        'total': total_videos,
        'completed': completed_videos,
        'current': video_file,
        'current_index': idx,
        'eta': eta_str,
        'eta_minutes': eta_minutes,
        'status': 'processing',
        'videos': [{'name': v, 'status': 'completed' if i < completed_videos else ('processing' if i == completed_videos else 'pending')}
                   for i, v in enumerate(video_files)]
    })

    print(f"\n[{idx}/{total_videos}] Transcribing: {video_file}")
    if eta_str:
        print(f"ETA: {eta_str} (~{eta_minutes} min remaining)")

    start_time = time.time()

    try:
        # Run whisper command
        cmd = [
            "python3", "-m", "whisper",
            video_path,
            "--model", MODEL,
            "--language", LANGUAGE,
            "--output_format", OUTPUT_FORMAT,
            "--output_dir", OUTPUT_FOLDER,
            "--verbose", "False"
        ]

        subprocess.run(cmd, check=True)

        elapsed = time.time() - start_time
        processing_times.append(elapsed)
        completed_videos += 1

        print(f"✅ Completed in {int(elapsed/60)}m {int(elapsed%60)}s")
        print(f"Progress: {completed_videos}/{total_videos} ({int(completed_videos/total_videos*100)}%)")

    except subprocess.CalledProcessError as e:
        print(f"❌ Error transcribing {video_file}: {e}")
    except Exception as e:
        print(f"❌ Unexpected error with {video_file}: {e}")

# Final update
update_progress({
    'total': total_videos,
    'completed': completed_videos,
    'current': None,
    'eta': None,
    'status': 'complete',
    'videos': [{'name': v, 'status': 'completed'} for v in video_files],
    'total_time': sum(processing_times) if processing_times else 0
})

print("\n" + "=" * 80)
print("🎉 Transcription complete!")
print(f"📁 All transcriptions saved to: {OUTPUT_FOLDER}")
print(f"✅ Successfully transcribed {completed_videos}/{total_videos} videos")
if processing_times:
    total_time = sum(processing_times)
    print(f"⏱️  Total time: {int(total_time/60)}m {int(total_time%60)}s")
print("=" * 80)
