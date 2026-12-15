# YouVideo Downloader
YouVideo Downloader is a clean, professional desktop app built with Python + Tkinter for downloading YouTube videos. It uses `yt-dlp` behind the scenes, shows live progress and speed, and saves files to your Downloads folder.

**Features**
- Clean, modern UI with a light theme
- 720p max video quality (best available up to 720p)
- Live download progress, size, and speed
- Auto-save to your system Downloads folder
- Downloads only the linked video, even when its URL includes a playlist
- Right-click the link field to paste, cut, copy, or select all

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
The installer is written to `dist_installer\YouVideo-Setup-1.0.5.exe`.

**Quality Behavior**
The app prefers 720p or lower when available and falls back to the best available format when a video does not offer one at that resolution.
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
