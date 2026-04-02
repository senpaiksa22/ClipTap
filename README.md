# 🎬 YT Downloader

A sleek desktop application for downloading YouTube videos in the best available quality, built with Python and Eel.

![Python](https://img.shields.io/badge/Python-3.8+-3776ab?style=for-the-badge&logo=python&logoColor=white)
![Eel](https://img.shields.io/badge/Eel-Desktop_App-ff3b5c?style=for-the-badge)
![yt--dlp](https://img.shields.io/badge/yt--dlp-Powered-brightgreen?style=for-the-badge)

---

## ✨ Features

- 🎨 **Modern Dark UI** — Premium glassmorphism design with smooth animations
- 🔍 **Smart Format Detection** — Automatically prioritizes AV1 > VP9 > AVC, HDR, and highest resolution
- 📊 **File Size Preview** — See the approximate size of each quality before downloading
- 📁 **Custom Save Path** — Choose where to save your downloads (remembered between sessions)
- 📈 **Real-time Progress** — Live progress bar with separate video/audio/merge tracking
- 🔗 **Merge with Best Audio** — Downloads are automatically merged with the best available audio track

---

## 📦 Requirements

- **Python 3.8+**
- **Microsoft Edge** or **Google Chrome**
- [**yt-dlp.exe**](https://github.com/yt-dlp/yt-dlp/releases) — Place it beside `main.py` (or the EXE)
- [**FFmpeg**](https://ffmpeg.org/download.html) — Required for merging audio + video (place beside yt-dlp or add to PATH)

---

## 🚀 Quick Start (from source)

```bash
git clone https://github.com/senpaiksa22/YT-Downloader.git
cd yt-downloader
pip install eel
python main.py
```

---

## 🔨 Build EXE

To build a standalone `.exe` you can distribute:

```bash
pip install pyinstaller
build.bat
```

This creates `dist/YT-Downloader/` with everything needed to run the app.

---

## 📦 Create Installer

To create a professional `Setup.exe` with install wizard:

1. Install [Inno Setup](https://jrsoftware.org/isdl.php) (free)
2. Open `installer.iss` in Inno Setup
3. Click **Build → Compile**
4. Your installer appears in `installer_output/`

The installer creates:
- ✅ Desktop shortcut
- ✅ Start Menu entry
- ✅ Uninstall support via Windows Settings

---

## 🗂️ Project Structure

```
yt-downloader/
├── main.py              # Python backend (Eel + yt-dlp)
├── web/
│   └── index.html       # Frontend UI
├── YT-Downloader.spec   # PyInstaller build config
├── build.bat            # One-click build script
├── installer.iss        # Inno Setup installer script
├── logo80.ico           # App icon
├── yt-dlp.exe           # YouTube downloader engine
├── config.json          # Auto-generated user config
├── .gitignore
└── README.md
```

---

## 🖥️ How It Works

1. **Paste** a YouTube URL and click **Fetch**
2. The app runs `yt-dlp -J` to get all available formats
3. Formats are **sorted** by resolution, codec quality (AV1 > VP9 > AVC), HDR, and FPS
4. **Top 10 unique resolutions** are shown with file size estimates
5. Click **Download** — video + best audio are merged into `.mkv` with real-time progress

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/senpaiksa22">senpaiksa22</a>
</p>
