# 🎬 ClipTap v2.0

A sleek, native Windows desktop media & clip downloader supporting **1,000+ platforms** — built with Python, **pywebview (WebView2)**, **yt-dlp**, and **FFmpeg**.

<p align="center">
  <a href="README.ar.md"><b>🇸🇦 اقرأ التوثيق الكامل بالعربية (Arabic README)</b></a>
</p>

![Version](https://img.shields.io/badge/Version-2.0.0-ff3b5c?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.10+-3776ab?style=for-the-badge&logo=python&logoColor=white)
![WebView2](https://img.shields.io/badge/Desktop-WebView2_Native-0078d4?style=for-the-badge)
![yt--dlp](https://img.shields.io/badge/Engine-yt--dlp-brightgreen?style=for-the-badge)

---

## ✨ Features

- 🌐 **1,000+ Supported Platforms** — Download from YouTube, TikTok (no watermark), X / Twitter, Instagram, Reddit, Twitch, Facebook, SoundCloud, Vimeo, and more with automatic platform detection.
- 🖥️ **True Native Desktop Experience** — Frameless full-screen dark UI powered by Microsoft Edge WebView2 (no external browser window, no port conflicts) with integrated window controls.
- ✂️ **Fast Precision Clip & Trim** — Specify `Start` and `End` timestamps (`MM:SS` or `HH:MM:SS`) to download only the exact segment using fast stream-copy (zero quality loss, even on 4K 60fps).
- 🎥 **Video (MP4 / MKV) & Audio Only** — Save videos up to 4K/8K HDR (`MP4` for universal compatibility or `MKV` for lossless merging), or extract audio as **MP3 (320k / 192k)**, **M4A**, **FLAC**, or **WAV** with embedded cover art and metadata.
- 💬 **Subtitles & Playlists** — Embed Arabic/English subtitles directly into your video, and load/select items from playlists cleanly.
- 📋 **Download Queue & Live Telemetry** — Queue multiple links, monitor real-time progress, speed (`MB/s`), ETA, and cancel active downloads cleanly at any time.
- 🕒 **Download History** — Quick **Open File** and **Show in Folder** actions for your recent downloads.
- 🍪 **Built-in Cookies Manager** — Import a `cookies.txt` file or pull cookies directly from your browser in **Settings** for age-restricted or login-gated content.
- 🔄 **One-Click Engine Updater** — Update `yt-dlp` directly inside Settings without reinstalling the app.
- 🌍 **Bilingual UI (English / العربية)** — Instant language toggle with full RTL layout support.

---

## 🚀 Quick Download & Install (Windows, macOS & Linux)

Download the build matching your operating system from the **[Latest Release](../../releases/latest)**:

| Platform | Architecture | Format | File |
| :--- | :---: | :--- | :--- |
| **🪟 Windows 10 / 11** | `x64` (64-bit) | **Installer** *(Dark Mode · 11 Languages · Zero UAC)* | `ClipTap-v2.0.0-Windows-x64-Setup.exe` |
| **🪟 Windows 10 / 11** | `x64` (64-bit) | **Portable** *(No install · Extract & Run)* | `ClipTap-v2.0.0-Windows-x64-Portable.zip` |
| **🪟 Windows 10 / 11** | `x86` (32-bit) | **Portable** *(32-bit Windows)* | `ClipTap-v2.0.0-Windows-x86-Portable.zip` |
| **🍎 macOS** | `arm64` *(Apple Silicon M1–M4)* | **Disk Image (`.dmg`)** | `ClipTap-v2.0.0-macOS-arm64.dmg` |
| **🍎 macOS** | `x64` *(Intel Mac)* | **Disk Image (`.dmg`)** | `ClipTap-v2.0.0-macOS-x64.dmg` |
| **🐧 Linux** | `x64` (64-bit) | **Tarball (`.tar.gz`)** *(includes `install-desktop.sh`)* | `ClipTap-v2.0.0-Linux-x64.tar.gz` |
| **🔐 Checksums** | All | **SHA-256 Verification** | `SHA256SUMS.txt` |

*(No Python, FFmpeg, or command-line setup required — `yt-dlp` and `FFmpeg` are bundled inside every package! User settings, history, and optional cookies are stored privately in `~/.cliptap`.)*

> **🍎 macOS First-Launch Note:** Because this open-source app is unsigned, macOS Gatekeeper may show a warning on first open. Drag `ClipTap.app` into `Applications` and run once:
> ```bash
> xattr -cr /Applications/ClipTap.app
> ```
>
> **🐧 Linux Note:** Extract the `.tar.gz` and run `./install-desktop.sh` to add ClipTap to your app menu, or launch `./ClipTap` directly.

---

## 🍪 Optional: Age-Restricted or Login-Gated Videos

If a video asks you to sign in (e.g., YouTube age-restricted videos or private/login-gated social media links):

1. Open **Settings (⚙)** inside ClipTap.
2. Either click **Import `cookies.txt`** (exported while signed in on your browser) **or** select your browser (Firefox is recommended on Windows).
3. Retry your link — ClipTap applies your cookies automatically.

*(Tip: For some YouTube links requiring JS challenge solving, having [Node.js](https://nodejs.org/) or [Deno](https://deno.com/) installed lets ClipTap automatically unlock all available formats.)*

---

## 💻 Run From Source (For Developers)

### Requirements
- **Windows 10 / 11** (WebView2 Runtime is built in)
- **Python 3.10+**
- [**yt-dlp.exe**](https://github.com/yt-dlp/yt-dlp/releases) — place beside `main.py`
- [**ffmpeg.exe**](https://ffmpeg.org/download.html) — place beside `main.py`

### Setup & Launch

```bash
git clone https://github.com/senpaiksa22/ClipTap.git
cd ClipTap
pip install -r requirements.txt
python main.py
```

---

## 🔨 Build EXE & Windows Installer

```bash
build.bat
```

`build.bat` installs dependencies, compiles the standalone app via **PyInstaller** (`dist/ClipTap/ClipTap.exe`), bundles `yt-dlp.exe` and `ffmpeg.exe`, and (if [Inno Setup 6](https://jrsoftware.org/isdl.php) is installed) compiles **`installer_output/ClipTap-Setup-v2.0.0.exe`** automatically.

---

## 🗂️ Project Structure

```text
ClipTap/
├── main.py              # Native pywebview desktop app, frameless window & Queue manager
├── engine.py            # Core yt-dlp engine (1000+ platforms, clipping, subs, audio, history)
├── web/
│   └── index.html       # Full-screen bilingual (EN/AR) WebView2 UI
├── YT-Downloader.spec   # PyInstaller spec (bundles WebView2, web UI & icon)
├── installer.iss        # Inno Setup 6 per-user installer script (no UAC)
├── build.bat            # One-click build & installer script
├── requirements.txt     # Python dependencies (pywebview, pyinstaller)
├── logo80.ico           # Application icon
├── .gitignore
├── LICENSE
├── README.md
└── README.ar.md
```

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/senpaiksa22">senpaiksa22</a>
</p>
