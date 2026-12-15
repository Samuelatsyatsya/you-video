# What's New

## 1.0.6 — 2026-12-15

- Support direct HTTP(S) MP4, WebM, MOV, and M4V file links alongside YouTube downloads.
- Show transfer progress and speed for direct file downloads, and avoid overwriting files with the same name.
- Update the input guidance to distinguish YouTube quality selection from original-quality direct downloads.

- Add a custom play-and-download icon to the app and Windows installer.

- Updated yt-dlp to 2026.12.12 to pick up current YouTube extractor fixes, including fixes for download failures that can surface as HTTP 403 errors.
- Added troubleshooting guidance for updating dependencies when YouTube returns HTTP 403.
- Relaxed the format selector to accept available formats when a video has no MP4/M4A option at or below 720p.
- Include yt-dlp's JavaScript challenge solver scripts so YouTube exposes downloadable formats when Deno is installed.
- Discover FFmpeg and Deno installed by WinGet even when the app is launched from a PowerShell session with an outdated PATH.
- Restrict playlist URLs to the single linked video instead of downloading the whole playlist.
- Add a right-click editing menu to the video link field.
- Remove the stale image asset reference that prevented PyInstaller from building.
