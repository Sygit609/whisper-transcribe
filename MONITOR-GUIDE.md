# Monitoring Dashboard Guide

## How to Use

### Step 1: Start the Backend Server

Open a new Terminal window and run:

```bash
cd /Users/chenweisun/Documents/dlm3u8-master
python3 monitor-server.py
```

You should see:
```
============================================================
📊 Monitor Server Running
============================================================
Server listening on: http://localhost:8765
Dashboard endpoint: http://localhost:8765/status

Now open monitor-dashboard.html in your browser!

Press Ctrl+C to stop the server
============================================================
```

**Keep this Terminal window open!** The server needs to keep running.

### Step 2: Open the Dashboard

Double-click on `monitor-dashboard.html` or open it in your browser.

The dashboard will show:
- **Video Downloads**: Progress of downloading all 204 videos
- **Transcriptions**: Progress of transcribing downloaded videos

### Features

- **Auto-refresh**: Updates every 10 seconds automatically
- **Manual Refresh**: Click the "🔄 Refresh Now" button anytime
- **Copy Paths**: Click on the folder paths to copy them to clipboard
- **Progress Bars**: Visual progress indicators for both tasks

### Stopping the Server

When you're done monitoring:
1. Go to the Terminal running `monitor-server.py`
2. Press `Ctrl+C` to stop the server

### Troubleshooting

**"Could not auto-refresh" message**
- Make sure `monitor-server.py` is running in Terminal
- Check that the server shows "Server listening on: http://localhost:8765"

**Dashboard shows 0/0 progress**
- Wait a few seconds for the first refresh
- Click "Refresh Now" manually
- Check that your downloads/transcriptions are actually running

---

**Note:** You can safely close and reopen the dashboard anytime. Just make sure the backend server (`monitor-server.py`) stays running.
