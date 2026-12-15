import yt_dlp
import os
import sys
import shutil
import glob
import re
import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
import threading  # Import threading for background execution
import time
import urllib.parse
import urllib.request
from email.message import Message

# Global variables for download progress
downloaded = 0
total_size = 1
speed = 0
download_complete = False

DIRECT_VIDEO_EXTENSIONS = {".mp4", ".webm", ".mov", ".m4v"}
DIRECT_VIDEO_MIME_TYPES = {
    "video/mp4": ".mp4",
    "application/mp4": ".mp4",
    "video/webm": ".webm",
    "video/quicktime": ".mov",
    "video/x-m4v": ".m4v",
    "application/x-m4v": ".m4v",
}

def is_youtube_url(link):
    host = (urllib.parse.urlsplit(link).hostname or "").lower().rstrip(".")
    return (
        host == "youtu.be"
        or host.endswith(".youtube.com")
        or host == "youtube.com"
        or host == "youtube-nocookie.com"
        or host.endswith(".youtube-nocookie.com")
    )

def direct_video_filename(response, url, extension):
    disposition = Message()
    content_disposition = response.headers.get("Content-Disposition")
    if content_disposition:
        disposition["content-disposition"] = content_disposition
    filename = disposition.get_filename()

    if not filename:
        filename = os.path.basename(urllib.parse.unquote(urllib.parse.urlsplit(url).path))
    filename = filename.replace("\\", "/").rsplit("/", 1)[-1]
    filename = re.sub(r'[\x00-\x1f<>:"/\\|?*]', "_", filename).strip(" .")
    if not filename:
        filename = "video"

    stem = os.path.splitext(filename)[0].strip(" .") or "video"
    stem = stem[:160].rstrip(" .") or "video"
    return f"{stem}{extension}"

def available_download_path(folder, filename):
    stem, extension = os.path.splitext(filename)
    candidate = os.path.join(folder, filename)
    suffix = 1
    while os.path.exists(candidate) or os.path.exists(candidate + ".part"):
        candidate = os.path.join(folder, f"{stem} ({suffix}){extension}")
        suffix += 1
    return candidate

def find_winget_executable(package_prefix, relative_pattern):
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        return None

    package_pattern = os.path.join(
        local_app_data, "Microsoft", "WinGet", "Packages", f"{package_prefix}_*"
    )
    for package_dir in sorted(glob.glob(package_pattern), reverse=True):
        executable_pattern = os.path.join(package_dir, relative_pattern)
        for path in glob.glob(executable_pattern):
            if os.path.isfile(path):
                return path
    return None

def get_ffmpeg_path():
    # Prefer bundled ffmpeg (PyInstaller), then local tools folder, then PATH.
    base = getattr(sys, "_MEIPASS", os.path.abspath(os.path.dirname(__file__)))
    candidates = [
        os.path.join(base, "ffmpeg", "ffmpeg.exe"),
        os.path.join(base, "ffmpeg", "ffmpeg"),
        os.path.join(base, "ffmpeg.exe"),
        os.path.join(base, "ffmpeg"),
        os.path.join(os.path.dirname(__file__), "tools", "ffmpeg", "bin", "ffmpeg.exe"),
        os.path.join(os.path.dirname(__file__), "tools", "ffmpeg", "bin", "ffmpeg"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    winget_path = find_winget_executable(
        "Gyan.FFmpeg", os.path.join("*", "bin", "ffmpeg.exe")
    )
    if winget_path:
        return winget_path
    return shutil.which("ffmpeg")

def get_deno_path():
    return shutil.which("deno") or find_winget_executable("DenoLand.Deno", "deno.exe")

def get_format_selector():
    # yt-dlp format selector string:
    # Prefer formats at or below 720p, then fall back to the best available
    # format if the video does not offer a matching resolution or container.
    if get_ffmpeg_path():
        return "bestvideo[height<=720]+bestaudio/best[height<=720]/bestvideo+bestaudio/best"
    return "best[height<=720]/best"

def rounded_rect(canvas, x1, y1, x2, y2, r=18, **kwargs):
    # Draw a rounded rectangle by smoothing a polygon path.
    points = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)

class RoundedButton(tk.Canvas):
    # Canvas-based button so we can draw rounded corners and custom hover states.
    def __init__(self, parent, text, command, width=160, height=44, radius=18,
                 bg="#ff2d55", fg="#ffffff", hover_bg="#e11d48", disabled_bg="#fca5a5",
                 font=("Poppins", 11, "bold")):
        super().__init__(parent, width=width, height=height, bg=parent.cget("bg"),
                         highlightthickness=0, bd=0)
        self._text = text
        self._command = command
        self._radius = radius
        self._bg = bg
        self._fg = fg
        self._hover_bg = hover_bg
        self._disabled_bg = disabled_bg
        self._font = font
        self._state = "normal"
        self._hover = False
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self._draw()

    def _current_bg(self):
        if self._state != "normal":
            return self._disabled_bg
        return self._hover_bg if self._hover else self._bg

    def _draw(self):
        self.delete("all")
        w = int(self["width"])
        h = int(self["height"])
        rounded_rect(self, 0, 0, w, h, r=self._radius, fill=self._current_bg(), outline="")
        self.create_text(w / 2, h / 2, text=self._text, fill=self._fg, font=self._font)

    def _on_enter(self, _event):
        self._hover = True
        self._draw()

    def _on_leave(self, _event):
        self._hover = False
        self._draw()

    def _on_click(self, _event):
        if self._state == "normal" and self._command:
            self._command()

    def config(self, **kwargs):
        state = kwargs.get("state")
        if state is not None:
            self._state = "normal" if state == tk.NORMAL else "disabled"
            self._draw()

    configure = config

# Function to download video and show progress bar
def download_video():
    global downloaded, total_size, speed, download_complete
    link = link_entry.get().strip()
    if not link:
        messagebox.showwarning("Input Error", "Please enter a YouTube link or direct video file URL.")
        return

    try:
        parsed_link = urllib.parse.urlsplit(link)
        if parsed_link.scheme.lower() not in {"http", "https"} or not parsed_link.hostname:
            raise ValueError
        is_direct = not is_youtube_url(link)
    except ValueError:
        messagebox.showwarning("Input Error", "Enter a valid HTTP or HTTPS video URL.")
        return
    
    # Set up the download folder
    download_folder = os.path.join(os.path.expanduser("~"), "Downloads")

    # Show message that download is starting
    status_label.config(text="Downloading direct video file..." if is_direct else "Initializing YouTube Download...")
    success_label.config(text="")

    # Disable the input field and the download button while downloading
    link_entry.config(state=tk.DISABLED)
    download_button.config(state=tk.DISABLED)

    # Show progress bar
    progress_bar.grid()

    # Reset progress values
    downloaded = 0
    total_size = 0 if is_direct else 1
    speed = 0
    download_complete = False

    # Run the download in a background thread so the UI never freezes.
    download_thread = threading.Thread(
        target=perform_download, args=(link, download_folder, is_direct)
    )
    download_thread.daemon = True  # Ensure the thread will exit when the main program ends
    download_thread.start()

    # Start the GUI update loop
    update_progress()

# Function to perform the download in a separate thread
def perform_download(link, download_folder, is_direct=False):
    global downloaded, total_size, speed, download_complete
    if is_direct:
        try:
            perform_direct_download(link, download_folder)
            root.after(0, update_ui_on_complete, download_folder)
        except Exception as e:
            root.after(0, download_error, str(e))
        return

    # yt-dlp options that control output, progress, and format.
    ydl_opts = {
        "outtmpl": os.path.join(download_folder, "%(title)s.%(ext)s"),  # Save video with title as filename
        "quiet": True,  # Hide logs
        "noprogress": False,  # Disable yt-dlp built-in progress
        "no_warnings": True,  # Suppress warnings like ffmpeg not found
        "progress_hooks": [progress_hook],  # Use custom progress function
        "format": get_format_selector(),
        "noplaylist": True,  # Download only the linked video from playlist URLs.
    }
    deno_path = get_deno_path()
    if deno_path:
        ydl_opts["js_runtimes"] = {"deno": {"path": deno_path}}
    # Only set merge output when ffmpeg is available (needed to combine video+audio).
    ffmpeg_path = get_ffmpeg_path()
    if ffmpeg_path:
        ydl_opts["ffmpeg_location"] = ffmpeg_path
        ydl_opts["merge_output_format"] = "mp4"

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([link])

        # Get the path to the downloaded file
        file_name = ydl.prepare_filename(ydl.extract_info(link, download=False))
        file_path = os.path.join(download_folder, file_name)

        # Set the modification time of the downloaded file to the current time
        current_time = time.time()  # Get the current time in seconds since epoch
        os.utime(file_path, (current_time, current_time))  # Set the access and modification time

        # Update status and re-enable inputs after download finishes (on main thread)
        root.after(0, update_ui_on_complete, download_folder)

    except Exception as e:
        # Handle any download errors (on main thread)
        root.after(0, download_error, str(e))

def perform_direct_download(link, download_folder):
    global downloaded, total_size, speed
    request = urllib.request.Request(
        link,
        headers={
            "User-Agent": "YouVideo Downloader/1.0.6",
            "Accept": "video/*, application/octet-stream;q=0.9, */*;q=0.1",
        },
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        final_url = response.geturl()
        if urllib.parse.urlsplit(final_url).scheme.lower() not in {"http", "https"}:
            raise ValueError("The video link redirected to an unsupported address.")

        content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        disposition = Message()
        content_disposition = response.headers.get("Content-Disposition")
        if content_disposition:
            disposition["content-disposition"] = content_disposition
        disposition_extension = os.path.splitext(disposition.get_filename() or "")[1].lower()
        url_extension = os.path.splitext(
            urllib.parse.unquote(urllib.parse.urlsplit(final_url).path)
        )[1].lower()

        if content_type in DIRECT_VIDEO_MIME_TYPES:
            extension = DIRECT_VIDEO_MIME_TYPES[content_type]
        elif content_type in {"application/octet-stream", "binary/octet-stream"}:
            extension = next(
                (ext for ext in (url_extension, disposition_extension) if ext in DIRECT_VIDEO_EXTENSIONS),
                None,
            )
            if not extension:
                raise ValueError("The server did not identify this link as a supported video file.")
        else:
            raise ValueError("This link did not return a supported MP4, WebM, MOV, or M4V video file.")

        filename = direct_video_filename(response, final_url, extension)
        output_path = available_download_path(download_folder, filename)
        partial_path = output_path + ".part"
        content_length = response.headers.get("Content-Length", "")
        try:
            total_size = max(0, int(content_length))
        except ValueError:
            total_size = 0
        downloaded = 0
        speed = 0
        started_at = time.monotonic()

        partial_created = False
        try:
            with open(partial_path, "xb") as output_file:
                partial_created = True
                while True:
                    chunk = response.read(128 * 1024)
                    if not chunk:
                        break
                    output_file.write(chunk)
                    downloaded += len(chunk)
                    elapsed = max(time.monotonic() - started_at, 0.001)
                    speed = downloaded / elapsed

            if total_size and downloaded != total_size:
                raise IOError("The video download ended before the full file was received.")
            os.rename(partial_path, output_path)
        except Exception:
            if partial_created and os.path.exists(partial_path):
                os.remove(partial_path)
            raise

# Function to update UI after download is complete
def update_ui_on_complete(download_folder):
    global download_complete
    download_complete = True
    progress_bar.stop()
    progress_bar.configure(mode="determinate")
    status_label.config(text="Download complete!")
    link_entry.config(state=tk.NORMAL)
    download_button.config(state=tk.NORMAL)
    link_entry.delete(0, tk.END)

    # Display success message
    success_label.config(text=f"Video Downloaded! Saved in: {download_folder}")

    # Footer stays static (no change needed on completion)

# Function to handle download error
def download_error(error_message):
    global download_complete
    download_complete = True
    progress_bar.stop()
    progress_bar.configure(mode="determinate")
    messagebox.showerror("Download Error", f"An error occurred: {error_message}")
    status_label.config(text="Download failed!")
    link_entry.config(state=tk.NORMAL)
    download_button.config(state=tk.NORMAL)

# Progress bar hook (called by yt-dlp from the download thread)
def progress_hook(d):
    global downloaded, total_size, speed
    if d['status'] == 'downloading':
        # Update progress
        downloaded = d.get('downloaded_bytes') or 0
        total_size = d.get('total_bytes') or d.get('total_bytes_estimate') or 1
        speed = d.get('speed') or 0  # Download speed in bytes per second

# Function to update the progress on the GUI (main thread via after)
def update_progress():
    global downloaded, total_size, speed, download_complete

    if not download_complete:
        if total_size > 0:
            if progress_bar.cget("mode") == "indeterminate":
                progress_bar.stop()
                progress_bar.configure(mode="determinate")
            # Update progress
            progress = downloaded / total_size * 100
            progress_bar['value'] = progress  # Update the progress bar
        elif progress_bar.cget("mode") != "indeterminate":
            progress_bar.configure(mode="indeterminate")
            progress_bar.start(10)

        speed_kbps = (speed or 0) / 1024
        speed_label.config(text=f"Speed: {speed_kbps:.2f} KB/s")
        if total_size > 0:
            downloaded_size_label.config(
                text=f"Downloaded: {downloaded / 1024 / 1024:.2f} MB / {total_size / 1024 / 1024:.2f} MB"
            )
        else:
            downloaded_size_label.config(text=f"Downloaded: {downloaded / 1024 / 1024:.2f} MB")

        # Schedule the next update on the Tkinter event loop
        root.after(100, update_progress)  # Update every 100 ms

# Create the main application window
root = tk.Tk()
root.title("YouVideo Downloader")
root.geometry("720x560")
root.resizable(False, False)

# Palette
BG = "#f6f7fb"
CARD = "#ffffff"
TEXT = "#0f172a"
MUTED = "#64748b"
BRAND = "#ff2d55"
BRAND_DARK = "#e11d48"
BORDER = "#e5e7eb"
SOFT_1 = "#eef2ff"
SOFT_2 = "#ffe4e6"
SOFT_3 = "#ecfeff"
INPUT_BG = "#f8fafc"

root.configure(bg=BG)

# Set the application icon when running from source or a PyInstaller bundle.
icon_base = getattr(sys, "_MEIPASS", os.path.abspath(os.path.dirname(__file__)))
icon_path = os.path.join(icon_base, "assets", "youvideo-icon.png")
if os.path.exists(icon_path):
    try:
        root.iconphoto(True, tk.PhotoImage(file=icon_path))  # For cross-platform compatibility (e.g., .png)
    except Exception:
        pass

# TTK styling
style = ttk.Style()
style.theme_use("clam")
style.configure("App.Horizontal.TProgressbar", troughcolor=SOFT_1, background=BRAND, thickness=8)

# Background canvas lets us place soft shapes and rounded cards.
canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
canvas.pack(fill="both", expand=True)

# Soft background shapes
canvas.create_oval(-140, -120, 280, 300, fill=SOFT_1, outline="")
canvas.create_oval(470, 20, 880, 430, fill=SOFT_2, outline="")
canvas.create_oval(420, 360, 820, 740, fill=SOFT_3, outline="")

# Header area
header = tk.Frame(canvas, bg=BG)
brand_icon = tk.Canvas(header, width=34, height=34, bg=BG, highlightthickness=0)
brand_icon.create_oval(2, 2, 32, 32, fill=BRAND, outline="")
brand_icon.create_polygon(14, 10, 26, 17, 14, 24, fill="white", outline="")
brand_icon.grid(row=0, column=0, rowspan=2, padx=(0, 12))

title_label = tk.Label(header, text="YouVideo", fg=TEXT, bg=BG, font=("Poppins", 24, "bold"))
title_label.grid(row=0, column=1, sticky="w")
title_suffix = tk.Label(header, text="Downloader", fg=BRAND, bg=BG, font=("Poppins", 12, "bold"))
title_suffix.grid(row=0, column=2, sticky="w", padx=(8, 0))

subtitle_label = tk.Label(header, text="Clean, fast, and reliable video downloads.", fg=MUTED, bg=BG, font=("Poppins", 11))
subtitle_label.grid(row=1, column=1, columnspan=2, sticky="w", pady=(2, 0))

quality_label = tk.Label(header, text="YouTube: up to 720p | direct files: original quality", fg=BRAND, bg=BG, font=("Poppins", 9, "bold"))
quality_label.grid(row=2, column=1, sticky="w", pady=(6, 0))

status_label = tk.Label(header, text="Paste a link to get started.", fg=TEXT, bg=BG, font=("Poppins", 11))
status_label.grid(row=3, column=1, columnspan=2, sticky="w", pady=(6, 0))

# Absolute placement on the canvas for precise layout.
canvas.create_window(48, 36, window=header, anchor="nw")

# Card container layout constants (manual positioning for crisp spacing).
CARD_X = 48
CARD_Y = 160
CARD_W = 624
CARD_H = 300
INNER_PAD = 24
INNER_W = CARD_W - (INNER_PAD * 2)
BUTTON_W = 170
ENTRY_W = INNER_W - BUTTON_W - 12

# Draw the rounded card background, then place widgets on top of it.
rounded_rect(canvas, CARD_X, CARD_Y, CARD_X + CARD_W, CARD_Y + CARD_H, r=20, fill=CARD, outline=BORDER, width=1)

card_inner = tk.Frame(canvas, bg=CARD)
canvas.create_window(CARD_X + INNER_PAD, CARD_Y + 20, window=card_inner, anchor="nw", width=INNER_W)

card_title = tk.Label(card_inner, text="Video link", fg=TEXT, bg=CARD, font=("Poppins", 12, "bold"))
card_title.grid(row=0, column=0, sticky="w")

card_sub = tk.Label(
    card_inner,
    text="YouTube or direct MP4, WebM, MOV, and M4V links save to Downloads.",
    fg=MUTED,
    bg=CARD,
    font=("Poppins", 10),
)
card_sub.grid(row=1, column=0, sticky="w", pady=(2, 12))

form_row = tk.Frame(card_inner, bg=CARD)
form_row.grid(row=2, column=0, sticky="w")

entry_shell = tk.Canvas(form_row, width=ENTRY_W, height=44, bg=CARD, highlightthickness=0)
rounded_rect(entry_shell, 0, 0, ENTRY_W, 44, r=14, fill=INPUT_BG, outline=BORDER, width=1)
# Embed a normal Entry inside the rounded canvas.
link_entry = tk.Entry(entry_shell, bd=0, bg=INPUT_BG, fg=TEXT, insertbackground=TEXT, font=("Poppins", 11))
entry_shell.create_window(12, 11, window=link_entry, anchor="nw", width=ENTRY_W - 24, height=22)
entry_shell.grid(row=0, column=0, padx=(0, 12))

# Add standard text editing actions to the link field's right-click menu.
entry_context_menu = tk.Menu(root, tearoff=0)
entry_context_menu.add_command(label="Cut", command=lambda: link_entry.event_generate("<<Cut>>"))
entry_context_menu.add_command(label="Copy", command=lambda: link_entry.event_generate("<<Copy>>"))
entry_context_menu.add_command(label="Paste", command=lambda: link_entry.event_generate("<<Paste>>"))
entry_context_menu.add_separator()
entry_context_menu.add_command(
    label="Select All",
    command=lambda: (link_entry.select_range(0, tk.END), link_entry.icursor(tk.END)),
)

def show_entry_context_menu(event):
    link_entry.focus_set()
    link_entry.icursor(link_entry.index(f"@{event.x}"))
    try:
        entry_context_menu.tk_popup(event.x_root, event.y_root)
    finally:
        entry_context_menu.grab_release()
    return "break"

link_entry.bind("<Button-3>", show_entry_context_menu)

# Add an 'Enter' press event to start the download
link_entry.bind("<Return>", lambda event: download_video())

download_button = RoundedButton(form_row, text="Download Video", command=download_video,
                                width=BUTTON_W, height=44, radius=16,
                                bg=BRAND, hover_bg=BRAND_DARK)
download_button.grid(row=0, column=1, sticky="e")

# Progress bar setup
progress_bar = ttk.Progressbar(card_inner, style="App.Horizontal.TProgressbar", mode="determinate", maximum=100, length=INNER_W)
progress_bar.grid(row=3, column=0, sticky="ew", pady=(18, 6))
# Hide until a download starts.
progress_bar.grid_remove()

stats_row = tk.Frame(card_inner, bg=CARD)
stats_row.grid(row=4, column=0, sticky="ew")
stats_row.columnconfigure(0, weight=1)
stats_row.columnconfigure(1, weight=1)

# Downloaded size label
downloaded_size_label = tk.Label(stats_row, text="Downloaded: 0 MB", fg=TEXT, bg=CARD, font=("Poppins", 10))
downloaded_size_label.grid(row=0, column=0, sticky="w")

# Download speed label
speed_label = tk.Label(stats_row, text="Speed: 0 KB/s", fg=TEXT, bg=CARD, font=("Poppins", 10))
speed_label.grid(row=0, column=1, sticky="e")

# Success message after download
success_label = tk.Label(card_inner, text="", fg=BRAND, bg=CARD, font=("Poppins", 10, "bold"))
success_label.grid(row=5, column=0, sticky="w", pady=(10, 0))

# Footer label (static attribution)
footer_label = tk.Label(
    canvas,
    text="Created by @little_things\nInspired by MRR KORK, STREET, DR ASSEM, ADZAH BERNARD",
    fg=MUTED,
    bg=BG,
    font=("Poppins", 9),
    anchor="center",
)
canvas.create_window(360, 530, window=footer_label)

# Run the Tkinter event loop
root.mainloop()
