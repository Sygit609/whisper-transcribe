#!/usr/bin/env python3
"""
Script to transcribe all video files in a folder using OpenAI Whisper
"""

import os
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
import time

# Configuration
VIDEO_FOLDER = "/Users/chenweisun/Downloads/7 Figures Sales Training by Jeremy Miner"
OUTPUT_FOLDER = os.path.join(VIDEO_FOLDER, "transcriptions")
MODEL = "base"  # Options: tiny, base, small, medium, large
OUTPUT_FORMAT = "txt"  # Options: txt, vtt, srt, tsv, json, all
LANGUAGE = "en"  # English

# Create output folder if it doesn't exist
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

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

# Transcribe each video
for idx, video_file in enumerate(video_files, 1):
    video_path = os.path.join(VIDEO_FOLDER, video_file)

    # Display progress header
    print(f"\n{'─' * 80}")
    print(f"📹 Video {idx}/{total_videos}: {video_file}")

    # Calculate and display ETA
    if processing_times:
        avg_time = sum(processing_times) / len(processing_times)
        remaining = total_videos - completed_videos
        eta_seconds = avg_time * remaining
        eta_time = datetime.now() + timedelta(seconds=eta_seconds)
        print(f"⏱️  ETA: {eta_time.strftime('%I:%M:%S %p')} (~{int(eta_seconds/60)} min remaining)")

    print(f"{'─' * 80}")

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
            "--verbose", "True"
        ]

        subprocess.run(cmd, check=True)

        elapsed = time.time() - start_time
        processing_times.append(elapsed)
        completed_videos += 1

        print(f"\n✅ Completed in {int(elapsed/60)}m {int(elapsed%60)}s")
        print(f"📊 Progress: {completed_videos}/{total_videos} ({int(completed_videos/total_videos*100)}%)")

    except subprocess.CalledProcessError as e:
        print(f"\n❌ Error transcribing {video_file}: {e}")
    except Exception as e:
        print(f"\n❌ Unexpected error with {video_file}: {e}")

print("\n" + "=" * 80)
print("🎉 Transcription complete!")
print(f"📁 All transcriptions saved to: {OUTPUT_FOLDER}")
print(f"✅ Successfully transcribed {completed_videos}/{total_videos} videos")
if processing_times:
    total_time = sum(processing_times)
    print(f"⏱️  Total time: {int(total_time/60)}m {int(total_time%60)}s")
print("=" * 80)
