import sys
import eel
import subprocess
import json
import re
import os
import threading
import tkinter as tk
from tkinter import filedialog
import platform

# ─── Configuration ────────────────────────────────────────────────
if getattr(sys, 'frozen', False):
    # Running as compiled EXE
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # Running as Python script
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Paths relative to app location
if platform.system() == "Windows":
    YT_DLP_PATH = os.path.join(BASE_DIR, "yt-dlp.exe")
else:
    YT_DLP_PATH = "yt-dlp" # On Linux/Mac, use system PATH

# Default download folder in current user's Videos
DEFAULT_DIR = os.path.join(os.path.expanduser("~"), "Videos", "YT-Downloader")
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")


def _load_config() -> dict:
    """Load config from config.json, create with defaults if missing."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"download_dir": DEFAULT_DIR}


def _save_config(cfg: dict):
    """Persist config to config.json."""
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def _get_download_dir() -> str:
    """Return the current download directory from config."""
    return _load_config().get("download_dir", DEFAULT_DIR)


# ─── Initialize Eel ───────────────────────────────────────────────
eel.init("web")


def _codec_priority(vcodec: str) -> int:
    if not vcodec:
        return 0
    vc = vcodec.lower()
    if "av01" in vc or "av1" in vc:
        return 3
    if "vp9" in vc or "vp09" in vc:
        return 2
    if "avc" in vc or "h264" in vc or "h.264" in vc:
        return 1
    return 0


def _codec_name(vcodec: str) -> str:
    if not vcodec:
        return "Unknown"
    vc = vcodec.lower()
    if "av01" in vc or "av1" in vc:
        return "AV1"
    if "vp9" in vc or "vp09" in vc:
        return "VP9"
    if "avc" in vc or "h264" in vc or "h.264" in vc:
        return "AVC"
    return vcodec.split(".")[0].upper()


def _is_hdr(dynamic_range: str) -> bool:
    if not dynamic_range:
        return False
    return dynamic_range.lower() in (
        "hdr", "hdr10", "hdr10+", "hlg", "dolby vision", "pq",
    )


def _res_tag(h: int) -> str:
    return {4320: "8K", 2160: "4K", 1440: "2K", 1080: "FHD", 720: "HD"}.get(h, "")


def _fmt_duration(seconds: int) -> str:
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _fmt_filesize(size_bytes) -> str:
    """Convert bytes to a human-readable string (e.g. 245.3 MB)."""
    if not size_bytes or size_bytes <= 0:
        return ""
    units = [("GB", 1 << 30), ("MB", 1 << 20), ("KB", 1 << 10)]
    for unit, threshold in units:
        if size_bytes >= threshold:
            return f"{size_bytes / threshold:.1f} {unit}"
    return f"{size_bytes} B"


# ─── Exposed: Save Path ──────────────────────────────────────────
@eel.expose
def get_save_path() -> str:
    """Return the currently saved download directory."""
    return _get_download_dir()


@eel.expose
def browse_folder() -> str:
    """Open a native folder picker and save the chosen path."""
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    folder = filedialog.askdirectory(
        title="Choose Download Folder",
        initialdir=_get_download_dir(),
    )
    root.destroy()
    if folder:
        folder = os.path.normpath(folder)
        cfg = _load_config()
        cfg["download_dir"] = folder
        _save_config(cfg)
        return folder
    return _get_download_dir()


@eel.expose
def set_save_path(path: str) -> str:
    """Manually set the download directory."""
    path = os.path.normpath(path.strip())
    cfg = _load_config()
    cfg["download_dir"] = path
    _save_config(cfg)
    return path


# ─── Exposed: Fetch Formats ──────────────────────────────────────
@eel.expose
def fetch_formats(url: str):
    try:
        if not url or not url.strip():
            return {"error": "Please enter a valid YouTube URL."}

        result = subprocess.run(
            [YT_DLP_PATH, "-J", "--no-warnings", url.strip()],
            capture_output=True, text=True, timeout=60,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

        if result.returncode != 0:
            err = result.stderr.strip()
            if "Unsupported URL" in err or "not a valid URL" in err:
                return {"error": "Invalid URL. Please enter a valid YouTube link."}
            if "Private video" in err:
                return {"error": "This video is private."}
            if "Video unavailable" in err:
                return {"error": "This video is unavailable."}
            return {"error": err or "Failed to fetch video info."}

        data = json.loads(result.stdout)
        title = data.get("title", "Unknown")
        thumbnail = data.get("thumbnail", "")
        channel = data.get("channel", data.get("uploader", ""))
        duration = data.get("duration", 0)

        # Filter video-only formats (must have height + video codec)
        vformats = [
            f for f in data.get("formats", [])
            if f.get("height") and f.get("height") > 0
            and f.get("vcodec", "none") != "none"
        ]
        if not vformats:
            return {"error": "No downloadable video formats found."}

        # Sort: resolution↓, codec priority↓, HDR↓, FPS↓
        vformats.sort(key=lambda f: (
            f.get("height", 0),
            _codec_priority(f.get("vcodec", "")),
            1 if _is_hdr(f.get("dynamic_range", "")) else 0,
            f.get("fps", 0) or 0,
        ), reverse=True)

        # Deduplicate by resolution — keep best per height
        seen = set()
        top = []
        for f in vformats:
            h = f["height"]
            if h in seen:
                continue
            seen.add(h)
            codec = _codec_name(f.get("vcodec", ""))
            hdr = "HDR" if _is_hdr(f.get("dynamic_range", "")) else "SDR"
            fps = int(f.get("fps", 0) or 0)
            tag = _res_tag(h)
            # File size — try filesize, then filesize_approx
            raw_size = f.get("filesize") or f.get("filesize_approx") or 0
            size_str = _fmt_filesize(raw_size)
            label = f"{h}p"
            if tag:
                label += f" ({tag})"
            label += f"  •  {codec}  •  {hdr}  •  {fps}fps"
            if size_str:
                label += f"  •  ~{size_str}"
            top.append({
                "format_id": f.get("format_id"),
                "label": label,
                "height": h,
                "size": size_str,
            })
            if len(top) >= 10:
                break

        return {
            "title": title,
            "thumbnail": thumbnail,
            "channel": channel,
            "duration": _fmt_duration(int(duration)),
            "formats": top,
        }

    except subprocess.TimeoutExpired:
        return {"error": "Request timed out. Try again."}
    except json.JSONDecodeError:
        return {"error": "Failed to parse video information."}
    except FileNotFoundError:
        return {"error": f"yt-dlp not found at {YT_DLP_PATH}"}
    except Exception as e:
        return {"error": str(e)}


# ─── Exposed: Download Video ─────────────────────────────────────
@eel.expose
def download_video(url: str, format_id: str):
    save_dir = _get_download_dir()
    t = threading.Thread(target=_dl_worker, args=(url.strip(), format_id, save_dir), daemon=True)
    t.start()


def _dl_worker(url: str, format_id: str, save_dir: str):
    try:
        os.makedirs(save_dir, exist_ok=True)
        cmd = [
            YT_DLP_PATH,
            "-f", f"{format_id}+bestaudio/best",
            "--merge-output-format", "mkv",
            "-o", os.path.join(save_dir, "%(title)s.%(ext)s"),
            "--newline",
            "--no-warnings",
            "--windows-filenames",
            url,
        ]
        proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, creationflags=subprocess.CREATE_NO_WINDOW,
        )

        dest_count = 0
        for line in proc.stdout:
            line = line.strip()
            if not line:
                continue
            if "[download] Destination:" in line:
                dest_count += 1
            if "has already been downloaded" in line:
                eel.update_progress(100)
                eel.update_status("File already exists!")
                continue

            m = re.search(r"\[download\]\s+([\d.]+)%", line)
            if m:
                raw = float(m.group(1))
                if dest_count <= 1:
                    scaled = raw * 0.85
                    eel.update_status(f"Downloading video… {raw:.1f}%")
                else:
                    scaled = 85.0 + raw * 0.10
                    eel.update_status(f"Downloading audio… {raw:.1f}%")
                eel.update_progress(round(scaled, 1))

            if "[Merger]" in line or "[Merge]" in line:
                eel.update_progress(96)
                eel.update_status("Merging audio & video…")

        proc.wait()
        if proc.returncode == 0:
            eel.update_progress(100)
            eel.download_complete("Download complete!")
        else:
            eel.download_complete("Download failed. Please try again.")
    except Exception as e:
        eel.download_complete(f"Error: {e}")


# ─── Exposed: Open Folder ────────────────────────────────────────
@eel.expose
def open_download_folder():
    d = _get_download_dir()
    os.makedirs(d, exist_ok=True)
    os.startfile(d)


# ─── Launch ───────────────────────────────────────────────────────
def _get_browser_mode_and_path():
    """Try common Chromium browsers in priority order and return (mode, path)."""
    # By using "chrome", we force the browser to run in App mode (--app=) instead of a standard tab
    browsers = [
        ("chrome", [            # Brave
            os.path.expandvars(r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe"),
            os.path.expandvars(r"%PROGRAMFILES%\BraveSoftware\Brave-Browser\Application\brave.exe"),
        ]),
        ("chrome", None),       # Google Chrome
        ("edge", None),         # Microsoft Edge
        ("chrome", [            # Opera / Opera GX
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Opera\launcher.exe"),
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Opera GX\launcher.exe"),
        ]),
        ("chrome", [            # Vivaldi
            os.path.expandvars(r"%LOCALAPPDATA%\Vivaldi\Application\vivaldi.exe"),
        ]),
    ]
    for mode, paths in browsers:
        if paths is None:
            yield mode, None
        else:
            for p in paths:
                if os.path.isfile(p):
                    yield mode, p


if __name__ == "__main__":
    launched = False
    for mode, path in _get_browser_mode_and_path():
        try:
            if path:
                eel.browsers.set_path(mode, path)
            # port=0 forcefully picks an empty, available port, eliminating 'Address already in use' errors
            eel.start("index.html", size=(520, 760), port=0, mode=mode)
            launched = True
            break
        except (EnvironmentError, OSError):
            continue
    if not launched:
        # Ultimate fallback: open in whatever the system default browser is
        try:
            eel.start("index.html", size=(520, 760), port=0, mode="default")
        except Exception:
            pass

