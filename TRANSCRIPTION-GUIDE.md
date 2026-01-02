# Video Transcription Guide

## Quick Start

Once your videos finish downloading, run this command to transcribe all 204 videos:

```bash
cd /Users/chenweisun/Documents/dlm3u8-master
python3 batch-transcribe.py
```

## What It Does

The script will:
1. **Scan** the `course-videos/` folder for all MP4 files
2. **Transcribe** each video using Whisper AI (Chinese speech recognition)
3. **Generate** two files for each video:
   - **SRT file** (subtitles) - can import directly into DaVinci Resolve
   - **TXT file** (plain text transcript) - for reading/searching

## Output Location

All transcripts will be saved in:
- **SRT files:** `transcripts/srt/`
- **TXT files:** `transcripts/txt/`

Example:
```
transcripts/
├── srt/
│   ├── 001-小滴课堂 - 视频播放.srt
│   ├── 002-小滴课堂 - 视频播放.srt
│   └── ...
└── txt/
    ├── 001-小滴课堂 - 视频播放.txt
    ├── 002-小滴课堂 - 视频播放.txt
    └── ...
```

## Model Options

The script uses the **"base" model** by default (good balance of speed & accuracy).

To change the model, edit `batch-transcribe.py` line 16:
- `tiny` - Fastest (lower accuracy)
- `base` - Fast and accurate ✅ (default)
- `small` - More accurate, slower
- `medium` - Very accurate, much slower
- `large` - Best accuracy, very slow

## Processing Time

Estimated time per video (with "base" model):
- **5 min video** ≈ 1-2 minutes to transcribe
- **10 min video** ≈ 2-4 minutes to transcribe
- **204 videos** ≈ 4-12 hours total (run overnight!)

## Resume Support

The script is smart! If you stop it and restart:
- ✅ Already transcribed videos will be skipped
- ✅ Only new/incomplete videos will be processed

## Using in DaVinci Resolve

1. Import your video into DaVinci Resolve
2. Go to the **Edit** page
3. Right-click on the video in the timeline
4. Select **Subtitles** > **Import Subtitle**
5. Choose the matching `.srt` file from `transcripts/srt/`
6. Done! Subtitles appear on your video

## Troubleshooting

**"No MP4 files found"**
- Videos are still downloading. Wait for `batch-download.js` to finish

**"Model download is slow"**
- First run downloads the Whisper model (~150MB)
- Be patient, it only happens once

**"Out of memory" error**
- Use a smaller model: change `MODEL_SIZE = "tiny"` in the script

## Commands Summary

```bash
# Run transcription (from dlm3u8-master folder)
python3 batch-transcribe.py

# Check progress while running
ls transcripts/srt/ | wc -l    # Count completed transcripts

# View a transcript
cat transcripts/txt/001-小滴课堂\ -\ 视频播放.txt
```

---

**Note:** Keep your Mac plugged in and prevent sleep while transcribing (same as downloading).
