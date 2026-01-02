#!/usr/bin/env python3
"""
Batch Transcription Script using OpenAI Whisper
Automatically transcribes all MP4 videos in course-videos/ folder
Generates SRT subtitles and TXT transcripts for each video
"""

import whisper
import os
import sys
from pathlib import Path
from tqdm import tqdm

# Configuration
VIDEO_DIR = "course-videos"
TRANSCRIPT_DIR = "transcripts"
MODEL_SIZE = "base"  # Options: tiny, base, small, medium, large
LANGUAGE = "zh"  # Chinese

def setup_directories():
    """Create output directories if they don't exist"""
    os.makedirs(TRANSCRIPT_DIR, exist_ok=True)
    os.makedirs(f"{TRANSCRIPT_DIR}/srt", exist_ok=True)
    os.makedirs(f"{TRANSCRIPT_DIR}/txt", exist_ok=True)
    print(f"✓ Output directories ready:")
    print(f"  - SRT files: {TRANSCRIPT_DIR}/srt/")
    print(f"  - TXT files: {TRANSCRIPT_DIR}/txt/")

def format_timestamp(seconds):
    """Convert seconds to SRT timestamp format (HH:MM:SS,mmm)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

def write_srt(result, output_path):
    """Write transcription result to SRT subtitle file"""
    with open(output_path, 'w', encoding='utf-8') as f:
        for i, segment in enumerate(result['segments'], start=1):
            start_time = format_timestamp(segment['start'])
            end_time = format_timestamp(segment['end'])
            text = segment['text'].strip()

            f.write(f"{i}\n")
            f.write(f"{start_time} --> {end_time}\n")
            f.write(f"{text}\n\n")

def write_txt(result, output_path):
    """Write transcription result to plain text file"""
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(result['text'].strip())

def get_video_files(video_dir):
    """Get all MP4 files from the video directory"""
    video_path = Path(video_dir)
    if not video_path.exists():
        print(f"❌ Error: Directory '{video_dir}' not found!")
        print(f"   Make sure videos are downloaded to: {video_path.absolute()}")
        sys.exit(1)

    videos = sorted(video_path.glob("*.mp4"))
    return videos

def main():
    print("=" * 60)
    print("Batch Video Transcription with Whisper")
    print("=" * 60)
    print()

    # Setup
    setup_directories()
    print()

    # Load Whisper model
    print(f"📦 Loading Whisper model: {MODEL_SIZE}")
    print("   (First run will download the model - this may take a few minutes)")
    model = whisper.load_model(MODEL_SIZE)
    print("✓ Model loaded successfully!")
    print()

    # Get video files
    videos = get_video_files(VIDEO_DIR)

    if not videos:
        print(f"❌ No MP4 files found in {VIDEO_DIR}/")
        print("   Waiting for videos to download...")
        sys.exit(0)

    print(f"📹 Found {len(videos)} video(s) to transcribe")
    print()

    # Process each video
    success_count = 0
    skip_count = 0
    error_count = 0

    for idx, video_path in enumerate(videos, start=1):
        video_name = video_path.stem  # filename without extension
        srt_path = f"{TRANSCRIPT_DIR}/srt/{video_name}.srt"
        txt_path = f"{TRANSCRIPT_DIR}/txt/{video_name}.txt"

        # Check if already transcribed
        if os.path.exists(srt_path) and os.path.exists(txt_path):
            print(f"⏭️  [{idx}/{len(videos)}] Skipping {video_name} (already transcribed)")
            skip_count += 1
            continue

        print(f"🎬 [{idx}/{len(videos)}] Transcribing: {video_name}")
        print(f"   Video: {video_path}")

        try:
            # Transcribe
            result = model.transcribe(
                str(video_path),
                language=LANGUAGE,
                verbose=False,
                fp16=False  # Use FP32 for better compatibility on Mac
            )

            # Save outputs
            write_srt(result, srt_path)
            write_txt(result, txt_path)

            print(f"   ✓ SRT: {srt_path}")
            print(f"   ✓ TXT: {txt_path}")
            success_count += 1

        except Exception as e:
            print(f"   ❌ Error: {str(e)}")
            error_count += 1

        print()

    # Summary
    print("=" * 60)
    print("Transcription Complete!")
    print("=" * 60)
    print(f"✓ Successfully transcribed: {success_count}")
    print(f"⏭️  Skipped (already done):  {skip_count}")
    print(f"❌ Errors:                  {error_count}")
    print(f"📁 Output location:         {TRANSCRIPT_DIR}/")
    print()
    print("You can now import the SRT files into DaVinci Resolve!")
    print("=" * 60)

if __name__ == "__main__":
    main()
