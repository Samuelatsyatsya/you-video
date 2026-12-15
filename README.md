# YouVideo Downloader
YouVideo Downloader is a clean, professional desktop app built with Python + Tkinter. It uses `yt-dlp` for YouTube downloads and supports direct HTTP(S) video file links you are authorized to save. It shows live progress and speed, and saves files to your Downloads folder.

**Features**
- Clean, modern UI with a light theme
- 720p max for YouTube; direct video files keep their original quality
- Live download progress, size, and speed
- Auto-save to your system Downloads folder
- Downloads only the linked video, even when its URL includes a playlist
- Right-click the link field to paste, cut, copy, or select all
- Download authorized direct MP4, WebM, MOV, and M4V file URLs

**Requirements**
- Python 3.11+ (3.13 is fine)
- Tkinter (system package on Linux)
- Deno 2.3+ for yt-dlp's YouTube JavaScript challenge solver
- `ffmpeg` for merging separate video and audio streams when a combined format is unavailable

**Install and Run**
1. Clone the repo:
```bash
git clone https://github.com/Samuelatsyatsya/you-video.git
cd you-video
```
2. Create and activate a virtual environment:
```bash
python3 -m venv .venv
. .venv/bin/activate
```
3. Install Python dependencies:
```bash
pip install -r requirements.txt
```
4. Run the app:
```bash
python YouVideo.py
```

**Linux Notes**
If you see `ModuleNotFoundError: No module named 'tkinter'`, install Tkinter:
```bash
sudo apt-get update && sudo apt-get install -y python3-tk
```
To enable best audio+video merge (MP4 output), install `ffmpeg`:
```bash
sudo apt-get install -y ffmpeg
```

**Windows Notes**
Install Deno and FFmpeg with WinGet. Restart PowerShell if you also want to use their commands in that terminal; YouVideo can discover these WinGet installs directly:
```powershell
winget install --id DenoLand.Deno -e
winget install --id Gyan.FFmpeg -e
```

**Build Windows Installer**
Install PyInstaller and Inno Setup:
```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller
winget install --id JRSoftware.InnoSetup.7 -e -s winget
```
Then build the app and compile the installer from the project root:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\generate_icon.ps1
.\.venv\Scripts\python.exe -m PyInstaller --clean .\YouVideo.spec
& "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe" .\installer\YouVideo.iss
```
The installer is written to `dist_installer\YouVideo-Setup-1.0.6.exe`.

**Quality Behavior**
For YouTube, the app prefers 720p or lower when available and falls back to the best available format when a video does not offer one at that resolution. Direct video files are saved at their original quality.
- If 720p is available, it downloads that.
- If no format is available at or below 720p, it falls back to the best available format.
- When `ffmpeg` is installed, the app can merge best video + best audio into MP4.

**Troubleshooting**
- If downloads fail, try another link to confirm the video is available.
- If YouTube reports `HTTP Error 403: Forbidden`, update the dependencies with `python -m pip install -r requirements.txt` and restart the app. YouTube changes can make older yt-dlp versions unable to download video data.
- If speed shows 0 briefly, it will update as `yt-dlp` reports new stats.

---
Created by @little_things  
Inspired by MRR KORK, STREET, DR ASSEM, BEN RICHH
