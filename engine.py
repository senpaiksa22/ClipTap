"""
ClipTap Core Engine (v2.0)
==========================
محرك التحميل الشامل لأكثر من 1000 منصة (YouTube, TikTok, X, Instagram, Reddit, SoundCloud...).
يدعم: الفيديو (MP4/MKV)، الصوت فقط (MP3/M4A/FLAC/WAV)، قص المقاطع (Clip/Trim)،
الترجمة (Subtitles)، قوائم التشغيل (Playlists)، الإلغاء الفوري، وسجل التحميلات.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from typing import Callable, Optional

# ─── 1. المسارات الأساسية ومجلد بيانات المستخدم (%APPDATA%\ClipTap) ─────────
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)
    RESOURCE_DIR = getattr(sys, "_MEIPASS", APP_DIR)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
    RESOURCE_DIR = APP_DIR

WEB_DIR = os.path.join(RESOURCE_DIR, "web")
ICON_PATH = (
    os.path.join(APP_DIR, "logo80.ico")
    if os.path.isfile(os.path.join(APP_DIR, "logo80.ico"))
    else os.path.join(RESOURCE_DIR, "logo80.ico")
)

# نستخدم ~/.cliptap بدلاً من %APPDATA% حتى لا يتأثر بعزل Microsoft Store Python
# ويكون قابلاً للكتابة دائماً بدون صلاحيات أدمن على جميع الأنظمة.
DATA_DIR = os.path.join(os.path.expanduser("~"), ".cliptap")

os.makedirs(DATA_DIR, exist_ok=True)

DEFAULT_DOWNLOAD_DIR = (
    os.path.join(os.path.expanduser("~"), "Movies", "ClipTap")
    if sys.platform == "darwin"
    else os.path.join(os.path.expanduser("~"), "Videos", "ClipTap")
)
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")
COOKIES_FILE = os.path.join(DATA_DIR, "cookies.txt")
HISTORY_FILE = os.path.join(DATA_DIR, "history.json")

CREATE_NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
SUBPROCESS_ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}

DEFAULT_CONFIG = {
    "download_dir": DEFAULT_DOWNLOAD_DIR,
    "cookies_browser": "",
    "language": "en",
    "default_container": "mp4",
}

AUDIO_PRESETS = [
    {"id": "mp3_320", "codec": "mp3", "quality": "320K", "label": "MP3  •  320 kbps (High)"},
    {"id": "mp3_192", "codec": "mp3", "quality": "192K", "label": "MP3  •  192 kbps (Balanced)"},
    {"id": "m4a_best", "codec": "m4a", "quality": "0", "label": "M4A  •  Best AAC"},
    {"id": "flac_best", "codec": "flac", "quality": "0", "label": "FLAC  •  Lossless"},
    {"id": "wav_best", "codec": "wav", "quality": "0", "label": "WAV  •  Uncompressed"},
]
AUDIO_PRESET_MAP = {p["id"]: p for p in AUDIO_PRESETS}


def migrate_legacy_files() -> None:
    """نقل config.json و cookies.txt تلقائياً من مجلد البرنامج القديم إلى %APPDATA%\\ClipTap."""
    for filename, dst in (("config.json", CONFIG_FILE), ("cookies.txt", COOKIES_FILE)):
        src = os.path.join(APP_DIR, filename)
        if not os.path.exists(dst) and os.path.isfile(src) and os.path.getsize(src) > 0:
            try:
                shutil.copy2(src, dst)
            except OSError:
                pass


migrate_legacy_files()


# ─── 2. اكتشاف الأدوات الخارجية (yt-dlp / ffmpeg / JS Runtime) ───────────────
def _candidate_bin_dirs() -> list[str]:
    dirs = [APP_DIR]
    if RESOURCE_DIR and RESOURCE_DIR not in dirs:
        dirs.append(RESOURCE_DIR)
    if sys.platform == "darwin":
        mac_res = os.path.normpath(os.path.join(APP_DIR, "..", "Resources"))
        if mac_res not in dirs:
            dirs.append(mac_res)
    return dirs


def get_ytdlp_path() -> str:
    exe_name = "yt-dlp.exe" if os.name == "nt" else "yt-dlp"
    for d in _candidate_bin_dirs():
        cand = os.path.join(d, exe_name)
        if os.path.isfile(cand):
            return cand
    found = shutil.which("yt-dlp")
    return found or os.path.join(APP_DIR, exe_name)


def get_ffmpeg_dir() -> Optional[str]:
    exe_name = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    for d in _candidate_bin_dirs():
        if os.path.isfile(os.path.join(d, exe_name)):
            return d
    found = shutil.which("ffmpeg")
    return os.path.dirname(found) if found else None


def get_active_cookies_file() -> Optional[str]:
    """يرجع مسار ملف cookies.txt الفعّال (الأولوية لـ %APPDATA%\\ClipTap ثم مجلد البرنامج)."""
    for candidate in (COOKIES_FILE, os.path.join(APP_DIR, "cookies.txt")):
        if os.path.isfile(candidate) and os.path.getsize(candidate) > 0:
            return candidate
    return None


def get_cookies_status() -> dict:
    """يرجع حالة الكوكيز الحالية لعرضها في نافذة الإعدادات."""
    cfg = load_config()
    active_file = get_active_cookies_file()
    browser = str(cfg.get("cookies_browser", "")).strip()
    return {
        "has_file": bool(active_file),
        "file_path": active_file or "",
        "browser": browser,
        "mode": "file" if active_file else ("browser" if browser else "none"),
    }


def import_cookies_file(source_path: str) -> dict:
    """استيراد ملف cookies.txt إلى %APPDATA%\\ClipTap."""
    if not source_path or not os.path.isfile(source_path):
        return {"ok": False, "error": "Selected cookies file does not exist."}
    if os.path.getsize(source_path) == 0:
        return {"ok": False, "error": "Selected cookies file is empty."}
    os.makedirs(DATA_DIR, exist_ok=True)
    shutil.copy2(source_path, COOKIES_FILE)
    return {"ok": True, "status": get_cookies_status()}


def clear_cookies_file() -> dict:
    """حذف ملف cookies.txt المحفوظ في %APPDATA%\\ClipTap."""
    for candidate in (COOKIES_FILE,):
        if os.path.isfile(candidate):
            try:
                os.remove(candidate)
            except OSError:
                pass
    return {"ok": True, "status": get_cookies_status()}


def ytdlp_common_args() -> list[str]:
    """الخيارات المشتركة التي تُمرر لـ yt-dlp في الجلب والتحميل (الكوكيز + JS + ffmpeg)."""
    args: list[str] = []

    cookies_path = get_active_cookies_file()
    if cookies_path:
        args.extend(["--cookies", cookies_path])
    else:
        browser = str(load_config().get("cookies_browser", "")).strip()
        if browser:
            args.extend(["--cookies-from-browser", browser])

    if shutil.which("deno"):
        args.extend(["--js-runtimes", "deno"])
    elif shutil.which("node"):
        args.extend(["--js-runtimes", "node"])

    ffmpeg_dir = get_ffmpeg_dir()
    if ffmpeg_dir:
        args.extend(["--ffmpeg-location", ffmpeg_dir])

    return args


def get_ytdlp_version() -> str:
    try:
        res = subprocess.run(
            [get_ytdlp_path(), "--version"],
            capture_output=True,
            text=True,
            timeout=15,
            creationflags=CREATE_NO_WINDOW,
        )
        return res.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def update_ytdlp() -> dict:
    """تحديث محرك yt-dlp إلى آخر إصدار رسمي من داخل التطبيق."""
    try:
        res = subprocess.run(
            [get_ytdlp_path(), "-U"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            creationflags=CREATE_NO_WINDOW,
        )
        output = (res.stdout + "\n" + res.stderr).strip()
        version = get_ytdlp_version()
        if res.returncode == 0:
            up_to_date = "up to date" in output.lower() or "up-to-date" in output.lower()
            return {
                "ok": True,
                "up_to_date": up_to_date,
                "version": version,
                "message": output.splitlines()[-1] if output else f"yt-dlp {version}",
            }
        return {
            "ok": False,
            "version": version,
            "error": output or "Update failed.",
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Update timed out. Check your internet connection."}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ─── 3. إدارة الإعدادات وسجل التحميلات ──────────────────────────────────────
def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    if os.path.isfile(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
            if isinstance(saved, dict):
                cfg.update(saved)
        except Exception:
            pass
    return cfg


def save_config(cfg: dict) -> dict:
    merged = dict(DEFAULT_CONFIG)
    merged.update(cfg)
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp_path = CONFIG_FILE + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, CONFIG_FILE)
    return merged


def get_download_dir() -> str:
    return load_config().get("download_dir", DEFAULT_DOWNLOAD_DIR)


def set_download_dir(path: str) -> str:
    clean_path = os.path.normpath(path.strip())
    cfg = load_config()
    cfg["download_dir"] = clean_path
    save_config(cfg)
    return clean_path


def load_history() -> list[dict]:
    if not os.path.isfile(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            items = json.load(f)
        return items if isinstance(items, list) else []
    except Exception:
        return []


def add_history_item(entry: dict) -> list[dict]:
    items = load_history()
    entry = dict(entry)
    entry.setdefault("timestamp", int(time.time()))
    items.insert(0, entry)
    items = items[:50]  # الاحتفاظ بآخر 50 تحميل فقط
    tmp_path = HISTORY_FILE + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, HISTORY_FILE)
    return items


def clear_history() -> None:
    if os.path.isfile(HISTORY_FILE):
        try:
            os.remove(HISTORY_FILE)
        except OSError:
            pass


def open_folder(path: Optional[str] = None) -> None:
    target = path or get_download_dir()
    os.makedirs(target, exist_ok=True)
    if os.name == "nt":
        os.startfile(target)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", target])
    else:
        subprocess.Popen(["xdg-open", target])


def open_file(filepath: str) -> dict:
    if not filepath or not os.path.exists(filepath):
        return {"ok": False, "error": "File no longer exists."}
    if os.name == "nt":
        os.startfile(filepath)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", filepath])
    else:
        subprocess.Popen(["xdg-open", filepath])
    return {"ok": True}


def reveal_in_folder(filepath: str) -> dict:
    if not filepath or not os.path.exists(filepath):
        open_folder()
        return {"ok": False, "error": "File moved; opened download folder."}
    if os.name == "nt":
        subprocess.Popen(["explorer", "/select,", os.path.normpath(filepath)])
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", filepath])
    else:
        open_folder(os.path.dirname(filepath))
    return {"ok": True}


# ─── 4. كشف المنصة وتنسيق البيانات والوقت ───────────────────────────────────
_PLATFORM_MAP = [
    ("youtube", {"id": "youtube", "name": "YouTube", "color": "#ff0033"}),
    ("tiktok", {"id": "tiktok", "name": "TikTok", "color": "#00f2ea"}),
    ("twitter", {"id": "x", "name": "X / Twitter", "color": "#e7e9ea"}),
    ("x.com", {"id": "x", "name": "X / Twitter", "color": "#e7e9ea"}),
    ("instagram", {"id": "instagram", "name": "Instagram", "color": "#e1306c"}),
    ("reddit", {"id": "reddit", "name": "Reddit", "color": "#ff4500"}),
    ("twitch", {"id": "twitch", "name": "Twitch", "color": "#9146ff"}),
    ("facebook", {"id": "facebook", "name": "Facebook", "color": "#1877f2"}),
    ("fb.watch", {"id": "facebook", "name": "Facebook", "color": "#1877f2"}),
    ("soundcloud", {"id": "soundcloud", "name": "SoundCloud", "color": "#ff5500"}),
    ("vimeo", {"id": "vimeo", "name": "Vimeo", "color": "#1ab7ea"}),
    ("pinterest", {"id": "pinterest", "name": "Pinterest", "color": "#e60023"}),
    ("kick", {"id": "kick", "name": "Kick", "color": "#53fc18"}),
    ("dailymotion", {"id": "dailymotion", "name": "Dailymotion", "color": "#00aaff"}),
    ("bilibili", {"id": "bilibili", "name": "Bilibili", "color": "#fb7299"}),
    ("rumble", {"id": "rumble", "name": "Rumble", "color": "#85c742"}),
]


def detect_platform(extractor: str = "", url: str = "") -> dict:
    haystack = f"{extractor} {url}".lower()
    for needle, info in _PLATFORM_MAP:
        if needle in haystack:
            return dict(info)
    if extractor:
        clean_name = extractor.split(":")[0].replace("_", " ").title()
        return {"id": clean_name.lower(), "name": clean_name, "color": "#ff3b5c"}
    try:
        host = urllib.parse.urlparse(url).netloc.replace("www.", "")
        if host:
            return {"id": host, "name": host, "color": "#ff3b5c"}
    except Exception:
        pass
    return {"id": "web", "name": "Web Media", "color": "#ff3b5c"}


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
    if not vcodec or vcodec == "none":
        return ""
    vc = vcodec.lower()
    if "av01" in vc or "av1" in vc:
        return "AV1"
    if "vp9" in vc or "vp09" in vc:
        return "VP9"
    if "avc" in vc or "h264" in vc or "h.264" in vc:
        return "H.264"
    if "hev" in vc or "h265" in vc or "hvc" in vc:
        return "HEVC"
    return vcodec.split(".")[0].upper()


def _is_hdr(dynamic_range: str) -> bool:
    if not dynamic_range:
        return False
    return dynamic_range.lower() in ("hdr", "hdr10", "hdr10+", "hlg", "dolby vision", "pq")


def _res_tag(h: int) -> str:
    return {4320: "8K", 2160: "4K", 1440: "2K", 1080: "FHD", 720: "HD"}.get(h, "")


def _fmt_duration(seconds) -> str:
    if not seconds or seconds <= 0:
        return ""
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _fmt_filesize(size_bytes) -> str:
    if not size_bytes or size_bytes <= 0:
        return ""
    for unit, threshold in (("GB", 1 << 30), ("MB", 1 << 20), ("KB", 1 << 10)):
        if size_bytes >= threshold:
            return f"{size_bytes / threshold:.1f} {unit}"
    return f"{size_bytes} B"


def parse_timestamp(text: str) -> Optional[float]:
    """يحوّل نص وقت مثل '01:20' أو '1:02:30' أو '90' إلى ثوانٍ، أو None إذا كان فارغاً."""
    raw = (text or "").strip()
    if not raw:
        return None
    if re.fullmatch(r"\d+(\.\d+)?", raw):
        return float(raw)
    parts = raw.split(":")
    if len(parts) not in (2, 3):
        raise ValueError(f"Invalid time format: {raw}. Use MM:SS or HH:MM:SS.")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        raise ValueError(f"Invalid time format: {raw}. Use MM:SS or HH:MM:SS.")
    if any(n < 0 for n in nums):
        raise ValueError("Time values must be positive.")
    if len(nums) == 2:
        return nums[0] * 60 + nums[1]
    return nums[0] * 3600 + nums[1] * 60 + nums[2]


def _format_sec_for_ytdlp(sec: float) -> str:
    total = int(sec)
    frac = sec - total
    m, s = divmod(total, 60)
    h, m = divmod(m, 60)
    base = f"{h:02d}:{m:02d}:{s:02d}"
    return f"{base}{frac:.2f}"[0:] if frac > 0 else base


def _looks_like_pure_playlist(url: str) -> bool:
    u = url.lower()
    if "youtube.com/playlist" in u or "youtu.be/playlist" in u:
        return True
    if "soundcloud.com/" in u and "/sets/" in u:
        return True
    return False


def _has_playlist_param(url: str) -> bool:
    try:
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
        return "list" in qs and bool(qs["list"][0])
    except Exception:
        return False


def _friendly_error(err: str) -> str:
    low = err.lower()
    if "unsupported url" in low or "not a valid url" in low:
        return "Unsupported or invalid URL."
    if "private video" in low:
        return "This video is private."
    if "video unavailable" in low:
        return "This video is unavailable."
    if "sign in to confirm your age" in low or "confirm your age" in low:
        return "Age-restricted content. Configure cookies in Settings (cookies.txt or browser)."
    if (
        "login required" in low
        or "logged-in" in low
        or "sign in to confirm you" in low
        or "authentication" in low
        or "use --cookies" in low
    ):
        return "Login required by this platform. Add cookies in Settings to access it."
    if "http error 403" in low:
        return "Access denied (403). Try updating yt-dlp or adding cookies in Settings."
    return err or "Failed to fetch media info."


def _extract_subtitle_options(data: dict) -> list[dict]:
    """يستخرج خيارات الترجمة المتاحة (عربي، إنجليزي، إلخ)."""
    subs = data.get("subtitles") or {}
    auto = data.get("automatic_captions") or {}
    available_keys = set(subs.keys()) | set(auto.keys())
    if not available_keys:
        return []

    options = [{"code": "none", "label": "No Subtitles"}]
    priority = [
        ("ar", "Arabic (العربية)"),
        ("en", "English"),
        ("fr", "French"),
        ("es", "Spanish"),
        ("de", "German"),
        ("ja", "Japanese"),
        ("ko", "Korean"),
        ("tr", "Turkish"),
    ]
    matched_codes = []
    for code, name in priority:
        # match exact code or regional variant like en-US, ar-SA
        exact = code if code in available_keys else next(
            (k for k in sorted(available_keys) if k.lower().startswith(f"{code}-")), None
        )
        if exact:
            is_manual = exact in subs
            suffix = "" if is_manual else " (Auto)"
            options.append({"code": exact, "label": f"{name}{suffix}"})
            matched_codes.append(exact)

    if len(matched_codes) >= 2 and any(c.startswith("ar") for c in matched_codes) and any(
        c.startswith("en") for c in matched_codes
    ):
        ar_c = next(c for c in matched_codes if c.startswith("ar"))
        en_c = next(c for c in matched_codes if c.startswith("en"))
        options.insert(1, {"code": f"{ar_c},{en_c}", "label": "Arabic + English"})

    return options if len(options) > 1 else []


# ─── 5. جلب معلومات وجودات أي منصة (+ قوائم التشغيل) ───────────────────────
def fetch_formats(url: str, load_playlist: bool = False) -> dict:
    try:
        clean_url = (url or "").strip()
        if not clean_url:
            return {"error": "Please enter a valid URL."}

        ytdlp = get_ytdlp_path()
        use_flat_playlist = load_playlist or _looks_like_pure_playlist(clean_url)

        cmd = [ytdlp, "-J", "--no-warnings"]
        if use_flat_playlist:
            cmd.append("--flat-playlist")
        else:
            cmd.append("--no-playlist")
        cmd.extend([*ytdlp_common_args(), clean_url])

        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=SUBPROCESS_ENV,
            timeout=60,
            creationflags=CREATE_NO_WINDOW,
        )

        if result.returncode != 0:
            return {"error": _friendly_error(result.stderr.strip())}

        data = json.loads(result.stdout)
        extractor = data.get("extractor_key") or data.get("extractor") or ""
        platform = detect_platform(extractor, clean_url)

        # التعامل مع قوائم التشغيل والمنشورات متعددة المقاطع (Playlists / Carousels)
        if data.get("_type") == "playlist" and data.get("entries"):
            raw_entries = [e for e in data["entries"] if e]
            if len(raw_entries) == 1 and not use_flat_playlist:
                data = raw_entries[0]
            else:
                entries = []
                for idx, entry in enumerate(raw_entries[:100], start=1):
                    entry_url = entry.get("url") or entry.get("webpage_url") or ""
                    if entry_url and not entry_url.startswith("http") and platform["id"] == "youtube":
                        entry_url = f"https://www.youtube.com/watch?v={entry_url}"
                    thumb = entry.get("thumbnail") or ""
                    if not thumb and entry.get("thumbnails"):
                        thumb = entry["thumbnails"][-1].get("url", "")
                    entries.append({
                        "index": idx,
                        "title": entry.get("title") or f"Item #{idx}",
                        "url": entry_url,
                        "duration": _fmt_duration(entry.get("duration") or 0),
                        "thumbnail": thumb,
                    })
                return {
                    "is_playlist": True,
                    "platform": platform,
                    "title": data.get("title") or "Playlist",
                    "channel": data.get("uploader") or data.get("channel") or "",
                    "entry_count": len(raw_entries),
                    "entries": entries,
                    "audio_presets": AUDIO_PRESETS,
                }

        title = data.get("title") or "Untitled Media"
        thumbnail = data.get("thumbnail") or ""
        if not thumbnail and data.get("thumbnails"):
            thumbnail = data["thumbnails"][-1].get("url", "")
        channel = data.get("channel") or data.get("uploader") or data.get("creator") or ""
        duration_sec = int(data.get("duration") or 0)

        all_formats = data.get("formats") or []
        vformats = [
            f for f in all_formats
            if f.get("vcodec", "none") != "none"
            and (
                (f.get("height") and f.get("height") > 0)
                or f.get("ext") in ("mp4", "webm", "mkv", "mov")
            )
        ]
        # بعض المنصات تضع الصيغ المدمجة بدون تحديد vcodec صراحة
        if not vformats:
            vformats = [
                f for f in all_formats
                if f.get("height") and f.get("height") > 0 and f.get("ext") != "mhtml"
            ]

        # استبعاد الصيغ التي تحتوي على علامة مائية (مثل TikTok download_addr) إذا توفرت صيغ نظيفة
        clean_vformats = [
            f for f in vformats
            if "watermarked" not in (f.get("format_note") or "").lower()
            and str(f.get("format_id", "")).lower() != "download"
        ]
        if clean_vformats:
            vformats = clean_vformats

        aformats = [
            f for f in all_formats
            if f.get("acodec", "none") != "none" and f.get("ext") != "mhtml"
        ]

        def _quality_p(fmt: dict) -> int:
            h_val = int(fmt.get("height") or 0)
            w_val = int(fmt.get("width") or 0)
            if w_val > 0 and h_val > 0:
                return min(w_val, h_val)
            return h_val

        # ترتيب صيغ الفيديو: الدقة ↓، الترميز ↓، HDR ↓، الفريمات ↓، معدل البت ↓
        vformats.sort(
            key=lambda f: (
                _quality_p(f),
                _codec_priority(f.get("vcodec", "")),
                1 if _is_hdr(f.get("dynamic_range", "")) else 0,
                f.get("fps") or 0,
                f.get("tbr") or 0,
            ),
            reverse=True,
        )

        seen_heights = set()
        top_video = []
        for f in vformats:
            h = _quality_p(f)
            key = h if h > 0 else f.get("format_id")
            if key in seen_heights:
                continue
            seen_heights.add(key)

            codec = _codec_name(f.get("vcodec", ""))
            hdr = "HDR" if _is_hdr(f.get("dynamic_range", "")) else ""
            fps = int(f.get("fps") or 0)
            tag = _res_tag(h)
            raw_size = f.get("filesize") or f.get("filesize_approx") or 0
            size_str = _fmt_filesize(raw_size)
            has_audio = f.get("acodec", "none") not in ("none", None, "")

            parts = []
            if h > 0:
                parts.append(f"{h}p ({tag})" if tag else f"{h}p")
            else:
                parts.append(f.get("format_note") or (f.get("ext") or "Video").upper())
            if codec:
                parts.append(codec)
            if hdr:
                parts.append(hdr)
            if fps:
                parts.append(f"{fps}fps")
            if size_str:
                parts.append(f"~{size_str}")

            top_video.append({
                "format_id": str(f.get("format_id")),
                "label": "  •  ".join(parts),
                "height": h,
                "size": size_str,
                "has_audio": has_audio,
            })
            if len(top_video) >= 10:
                break

        # إذا كان الرابط مباشراً (direct video) بدون قائمة formats
        if not top_video and not aformats and data.get("url"):
            ext = (data.get("ext") or "mp4").lower()
            if ext in ("mp3", "m4a", "wav", "ogg", "opus", "flac"):
                aformats = [data]
            else:
                top_video.append({
                    "format_id": "best",
                    "label": f"Best Available ({ext.upper()})",
                    "height": int(data.get("height") or 0),
                    "size": _fmt_filesize(data.get("filesize") or 0),
                    "has_audio": True,
                })

        if not top_video and not aformats:
            return {"error": "No downloadable video or audio formats found for this link."}

        audio_only = len(top_video) == 0
        has_playlist_hint = (not use_flat_playlist) and _has_playlist_param(clean_url)

        return {
            "is_playlist": False,
            "has_playlist": has_playlist_hint,
            "platform": platform,
            "title": title,
            "thumbnail": thumbnail,
            "channel": channel,
            "duration": _fmt_duration(duration_sec),
            "duration_sec": duration_sec,
            "audio_only": audio_only,
            "formats": top_video,
            "audio_presets": AUDIO_PRESETS,
            "subtitles": _extract_subtitle_options(data),
        }

    except subprocess.TimeoutExpired:
        return {"error": "Request timed out. Check your connection and try again."}
    except json.JSONDecodeError:
        return {"error": "Failed to parse media information."}
    except FileNotFoundError:
        return {"error": f"yt-dlp not found at {get_ytdlp_path()}"}
    except Exception as e:
        return {"error": str(e)}


# ─── 6. محرك التحميل الشامل (فيديو / صوت / قص / ترجمة / سرعة / إلغاء) ───────
def build_download_command(
    url: str,
    save_dir: str,
    mode: str = "video",
    format_id: str = "best",
    has_audio: bool = False,
    container: str = "mp4",
    audio_preset: str = "mp3_320",
    clip_start: str = "",
    clip_end: str = "",
    subtitle_lang: str = "none",
    is_playlist: bool = False,
    filepath_record: Optional[str] = None,
) -> list[str]:
    """يبني أمر yt-dlp النظيف بناءً على خيارات المستخدم."""
    start_sec = parse_timestamp(clip_start)
    end_sec = parse_timestamp(clip_end)
    if start_sec is not None and end_sec is not None and end_sec <= start_sec:
        raise ValueError("End time must be greater than start time.")

    has_clip = start_sec is not None or end_sec is not None
    filename_tpl = "%(title).150s [clip].%(ext)s" if has_clip else "%(title).160s.%(ext)s"
    if is_playlist:
        filename_tpl = os.path.join("%(playlist_title).80s", "%(playlist_index)02d - %(title).140s.%(ext)s")

    cmd = [
        get_ytdlp_path(),
        "-o", os.path.join(save_dir, filename_tpl),
        "--newline",
        "--no-warnings",
        "--windows-filenames",
        "--no-simulate",
    ]
    if filepath_record:
        cmd.extend(["--print-to-file", "after_move:%(filepath)s", filepath_record])
    else:
        cmd.extend(["--print", "after_move:CLIPTAP_FILE:%(filepath)s"])
    if not is_playlist:
        cmd.append("--no-playlist")

    if mode == "audio":
        preset = AUDIO_PRESET_MAP.get(audio_preset, AUDIO_PRESETS[0])
        cmd.extend([
            "-f", "bestaudio/best",
            "-x",
            "--audio-format", preset["codec"],
            "--audio-quality", preset["quality"],
            "--add-metadata",
        ])
        if preset["codec"] in ("mp3", "m4a", "flac"):
            cmd.append("--embed-thumbnail")
    else:
        container = "mkv" if container == "mkv" else "mp4"
        if format_id == "best":
            fmt_selector = (
                "bestvideo+bestaudio[ext=m4a]/bestvideo+bestaudio/best"
                if container == "mp4"
                else "bestvideo+bestaudio/best"
            )
        elif has_audio:
            fmt_selector = f"{format_id}/best"
        else:
            fmt_selector = (
                f"{format_id}+bestaudio[ext=m4a]/{format_id}+bestaudio/{format_id}/best"
                if container == "mp4"
                else f"{format_id}+bestaudio/{format_id}/best"
            )
        cmd.extend([
            "-f", fmt_selector,
            "--merge-output-format", container,
            "--remux-video", container,
        ])

        if subtitle_lang and subtitle_lang != "none":
            cmd.extend([
                "--write-subs",
                "--write-auto-subs",
                "--sub-langs", subtitle_lang,
                "--embed-subs",
            ])

    if has_clip:
        s_str = _format_sec_for_ytdlp(start_sec) if start_sec is not None else "00:00:00"
        e_str = _format_sec_for_ytdlp(end_sec) if end_sec is not None else "inf"
        # قص سريع بدون إعادة ترميز (Stream Copy) لحفظ الجودة الأصلية وسرعة فائقة حتى في 4K
        cmd.extend(["--download-sections", f"*{s_str}-{e_str}"])

    cmd.extend(ytdlp_common_args())
    cmd.append(url.strip())
    return cmd


_PROGRESS_RE = re.compile(
    r"\[download\]\s+([\d.]+)%(?:\s+of\s+~?\s*([^\s]+))?(?:\s+at\s+([^\s]+))?(?:\s+ETA\s+([^\s]+))?"
)
_FFMPEG_TIME_RE = re.compile(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)")


def run_download(
    url: str,
    format_id: str = "best",
    save_dir: Optional[str] = None,
    mode: str = "video",
    has_audio: bool = False,
    container: str = "mp4",
    audio_preset: str = "mp3_320",
    clip_start: str = "",
    clip_end: str = "",
    subtitle_lang: str = "none",
    is_playlist: bool = False,
    cancel_event: Optional[threading.Event] = None,
    on_process: Optional[Callable[[subprocess.Popen], None]] = None,
    on_progress: Optional[Callable[[dict], None]] = None,
    on_complete: Optional[Callable[[dict], None]] = None,
) -> dict:
    """ينفّذ التحميل الفعلي ويرجع dict بالنتيجة النهائية (بما فيها مسار الملف المحفوظ)."""
    target_dir = save_dir or get_download_dir()
    os.makedirs(target_dir, exist_ok=True)

    fd, record_file = tempfile.mkstemp(prefix="cliptap_path_", suffix=".txt")
    os.close(fd)

    try:
        cmd = build_download_command(
            url=url,
            save_dir=target_dir,
            mode=mode,
            format_id=format_id,
            has_audio=has_audio,
            container=container,
            audio_preset=audio_preset,
            clip_start=clip_start,
            clip_end=clip_end,
            subtitle_lang=subtitle_lang,
            is_playlist=is_playlist,
            filepath_record=record_file,
        )
    except ValueError as ve:
        try:
            os.remove(record_file)
        except OSError:
            pass
        res = {"ok": False, "cancelled": False, "error": str(ve), "filepath": ""}
        if on_complete:
            on_complete(res)
        return res

    proc: Optional[subprocess.Popen] = None
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=SUBPROCESS_ENV,
            creationflags=CREATE_NO_WINDOW,
        )
        if on_process:
            on_process(proc)

        dest_count = 0
        last_error = ""
        saved_filepath = ""
        s_sec = parse_timestamp(clip_start)
        e_sec = parse_timestamp(clip_end)
        has_clip = s_sec is not None or e_sec is not None
        clip_total_sec = (
            (e_sec - (s_sec or 0.0)) if (e_sec is not None and e_sec > (s_sec or 0.0)) else 0.0
        )

        assert proc.stdout is not None
        for line in proc.stdout:
            if cancel_event and cancel_event.is_set():
                proc.terminate()
                break

            line = line.strip()
            if not line:
                continue

            if line.startswith("CLIPTAP_FILE:"):
                saved_filepath = line.split("CLIPTAP_FILE:", 1)[1].strip()
                continue

            if line.startswith("ERROR:"):
                last_error = line
                continue

            if "[download] Destination:" in line:
                dest_count += 1

            if "has already been downloaded" in line:
                if on_progress:
                    on_progress({"pct": 100, "status": "File already exists!", "speed": "", "eta": "", "size": ""})
                continue

            m = _PROGRESS_RE.search(line)
            if m:
                raw = float(m.group(1))
                total_size = m.group(2) or ""
                speed = m.group(3) or ""
                eta = m.group(4) or ""
                if mode == "audio" or has_audio or is_playlist:
                    scaled = raw * 0.92
                    phase = "Downloading audio…" if mode == "audio" else "Downloading…"
                elif dest_count <= 1:
                    scaled = raw * 0.82
                    phase = "Downloading video…"
                else:
                    scaled = 82.0 + raw * 0.12
                    phase = "Downloading audio…"
                if on_progress:
                    on_progress({
                        "pct": round(min(scaled, 99.0), 1),
                        "status": f"{phase} {raw:.1f}%",
                        "speed": "" if speed == "Unknown" else speed,
                        "eta": "" if eta == "Unknown" else eta,
                        "size": "" if total_size == "Unknown" else total_size,
                    })
                continue

            if "[ExtractAudio]" in line:
                if on_progress:
                    on_progress({"pct": 95, "status": "Converting audio…", "speed": "", "eta": "", "size": ""})
            elif "[Merger]" in line or "[Merge]" in line or "[VideoRemuxer]" in line:
                if on_progress:
                    on_progress({"pct": 96, "status": "Merging & finalizing…", "speed": "", "eta": "", "size": ""})
            elif "[EmbedSubtitle]" in line:
                if on_progress:
                    on_progress({"pct": 98, "status": "Embedding subtitles…", "speed": "", "eta": "", "size": ""})
            elif has_clip and "time=" in line:
                tm = _FFMPEG_TIME_RE.search(line)
                if tm and on_progress:
                    cur_sec = int(tm.group(1)) * 3600 + int(tm.group(2)) * 60 + float(tm.group(3))
                    if clip_total_sec > 0:
                        pct = min(94.0, max(5.0, (cur_sec / clip_total_sec) * 92.0))
                        status = f"Clipping segment… {_fmt_duration(int(cur_sec))} / {_fmt_duration(int(clip_total_sec))}"
                    else:
                        pct = 60.0
                        status = f"Clipping segment… {_fmt_duration(int(cur_sec))}"
                    on_progress({"pct": round(pct, 1), "status": status, "speed": "", "eta": "", "size": ""})

        proc.wait()

        if os.path.isfile(record_file):
            try:
                with open(record_file, "r", encoding="utf-8", errors="replace") as rf:
                    lines = [ln.strip() for ln in rf if ln.strip()]
                if lines:
                    saved_filepath = lines[-1]
            except OSError:
                pass

        if cancel_event and cancel_event.is_set():
            res = {"ok": False, "cancelled": True, "error": "Download cancelled.", "filepath": ""}
        elif proc.returncode == 0:
            res = {"ok": True, "cancelled": False, "message": "Download complete!", "filepath": saved_filepath}
        else:
            res = {
                "ok": False,
                "cancelled": False,
                "error": _friendly_error(last_error) if last_error else "Download failed. Please try again.",
                "filepath": "",
            }
        if on_complete:
            on_complete(res)
        return res
    except Exception as e:
        res = {"ok": False, "cancelled": False, "error": str(e), "filepath": ""}
        if on_complete:
            on_complete(res)
        return res
    finally:
        try:
            os.remove(record_file)
        except OSError:
            pass
