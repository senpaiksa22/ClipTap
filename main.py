"""
ClipTap v2.0 — Native Desktop Application (pywebview / WebView2)
================================================================
تطبيق سطح مكتب أصلي بواجهة WebView2، يدعم:
- قائمة انتظار للتحميلات (Download Queue) مع السرعة والوقت المتبقي والإلغاء الفوري
- التحميل من +1000 منصة (فيديو MP4/MKV، صوت MP3/M4A/FLAC/WAV، قص Clip، ترجمة، قوائم تشغيل)
- سجل التحميلات (History) مع فتح الملف/المجلد
- نافذة إعدادات (إدارة الكوكيز + تحديث yt-dlp + تبديل اللغة عربي/إنجليزي)
"""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import threading
import uuid
import webbrowser
from typing import Optional

import webview

import engine

APP_TITLE = "ClipTap"
APP_VERSION = "2.0.0"
APP_USER_MODEL_ID = "senpaiksa22.ClipTap.Desktop.2"
SINGLE_INSTANCE_MUTEX = "Local\\ClipTap_SingleInstance_Mutex_v2"
INSTANCE_HWND_FILE = os.path.join(engine.DATA_DIR, "instance.hwnd")
INSTANCE_LOCK_FILE = os.path.join(engine.DATA_DIR, "cliptap.lock")
_INSTANCE_MUTEX_HANDLE = None
_POSIX_LOCK_FD = None


# ─── منع تكرار النوافذ (Single-Instance + إظهار النافذة المفتوحة) ────────────
def _focus_existing_window() -> bool:
    """يرفع النافذة المفتوحة مسبقاً إلى المقدمة (ويستعيدها إذا كانت مصغّرة)."""
    if os.name != "nt":
        return False
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        hwnd = 0
        if os.path.isfile(INSTANCE_HWND_FILE):
            try:
                raw = open(INSTANCE_HWND_FILE, "r", encoding="utf-8").read().strip()
                cand = int(raw)
                if cand and user32.IsWindow(cand):
                    hwnd = cand
            except Exception:
                hwnd = 0
        if not hwnd:
            hwnd = user32.FindWindowW(None, APP_TITLE)
        if not hwnd or not user32.IsWindow(hwnd):
            return False

        SW_SHOW = 5
        SW_RESTORE = 9
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, SW_RESTORE)
        else:
            user32.ShowWindow(hwnd, SW_SHOW)

        fg_hwnd = user32.GetForegroundWindow()
        fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None) if fg_hwnd else 0
        cur_tid = ctypes.windll.kernel32.GetCurrentThreadId()
        attached = False
        if fg_tid and fg_tid != cur_tid:
            attached = bool(user32.AttachThreadInput(cur_tid, fg_tid, True))
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        finally:
            if attached:
                user32.AttachThreadInput(cur_tid, fg_tid, False)
        return True
    except Exception:
        return False


def _acquire_single_instance() -> bool:
    """يضمن فتح نسخة واحدة فقط من التطبيق (Win32 Mutex على ويندوز، fcntl lock على macOS/Linux)."""
    global _INSTANCE_MUTEX_HANDLE, _POSIX_LOCK_FD
    if os.name != "nt":
        try:
            import fcntl

            os.makedirs(engine.DATA_DIR, exist_ok=True)
            fd = open(INSTANCE_LOCK_FILE, "w", encoding="utf-8")
            fcntl.flock(fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            fd.write(str(os.getpid()))
            fd.flush()
            _POSIX_LOCK_FD = fd
            return True
        except BlockingIOError:
            return False
        except Exception:
            return True
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
    kernel32.CreateMutexW.restype = ctypes.c_void_p

    handle = kernel32.CreateMutexW(None, False, SINGLE_INSTANCE_MUTEX)
    last_err = ctypes.get_last_error()
    ERROR_ALREADY_EXISTS = 183
    if last_err == ERROR_ALREADY_EXISTS:
        if handle:
            kernel32.CloseHandle(handle)
        _focus_existing_window()
        return False

    _INSTANCE_MUTEX_HANDLE = handle
    try:
        # السماح للنسخة الثانية لاحقاً بتحويل التركيز إلى هذه النافذة مباشرة
        ctypes.windll.user32.AllowSetForegroundWindow(-1)
    except Exception:
        pass
    return True


def _save_instance_hwnd(hwnd: int) -> None:
    try:
        os.makedirs(engine.DATA_DIR, exist_ok=True)
        with open(INSTANCE_HWND_FILE, "w", encoding="utf-8") as f:
            f.write(str(hwnd))
    except OSError:
        pass


def _clear_instance_hwnd() -> None:
    try:
        if os.path.isfile(INSTANCE_HWND_FILE):
            os.remove(INSTANCE_HWND_FILE)
    except OSError:
        pass


# ─── أدوات ويندوز الأصلية (شريط العنوان الداكن + الحافظة + هوية شريط المهام) ──
def _set_app_user_model_id() -> None:
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
        except Exception:
            pass


def _apply_frameless_polish(window: webview.Window, start_maximized: bool = True) -> None:
    """تجهيز النافذة بدون إطار (Frameless) بنفس أسلوب Kairos مع احترام شريط مهام ويندوز."""
    if os.name != "nt":
        return
    try:
        native = getattr(window, "native", None)
        hwnd = int(native.Handle.ToInt64()) if (native is not None and hasattr(native, "Handle")) else 0
        if hwnd:
            _save_instance_hwnd(hwnd)
            dwmapi = ctypes.windll.dwmapi
            # تفعيل الزوايا الدائرية الأصلية في Windows 11 (DWMWCP_ROUND = 2)
            corner_pref = ctypes.c_int(2)
            dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(corner_pref), ctypes.sizeof(corner_pref))
            dark = ctypes.c_int(1)
            dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))

        if native is not None and start_maximized:
            import System.Windows.Forms as WinForms
            from System import Action

            def _do_max():
                wa = WinForms.Screen.FromControl(native).WorkingArea
                native.MaximizedBounds = wa
                native.WindowState = WinForms.FormWindowState.Maximized

            native.Invoke(Action(_do_max))
    except Exception:
        pass


def _read_clipboard() -> str:
    """قراءة النص من الحافظة عبر الأنظمة (Win32 على ويندوز، pbpaste على ماك، wl-paste/xclip على لينكس)."""
    if os.name != "nt":
        cmds = (
            [["pbpaste"]]
            if sys.platform == "darwin"
            else [["wl-paste", "-n"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "--clipboard", "--output"]]
        )
        for cmd in cmds:
            try:
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
                if res.returncode == 0 and res.stdout:
                    return res.stdout
            except Exception:
                continue
        return ""
    CF_UNICODETEXT = 13
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.GetClipboardData.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]

    if not user32.OpenClipboard(0):
        return ""
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return ""
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return ""
        try:
            return ctypes.wstring_at(ptr) or ""
        finally:
            kernel32.GlobalUnlock(handle)
    except Exception:
        return ""
    finally:
        user32.CloseClipboard()


def _kill_process_tree(proc: Optional[subprocess.Popen]) -> None:
    """إيقاف yt-dlp وعمليات ffmpeg الفرعية بشكل فوري عند الضغط على Cancel."""
    if not proc or proc.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                creationflags=engine.CREATE_NO_WINDOW,
                timeout=5,
            )
        else:
            proc.terminate()
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


# ─── واجهة الربط بين JavaScript و Python ─────────────────────────────────────
class ClipTapApi:
    def __init__(self) -> None:
        self._window: Optional[webview.Window] = None
        self._lock = threading.Lock()
        self._queue: list[dict] = []
        self._worker_running = False
        self._active_job_id: Optional[str] = None
        self._active_cancel_event: Optional[threading.Event] = None
        self._active_proc: Optional[subprocess.Popen] = None
        self._posix_maximized = False

    def _bind_window(self, window: webview.Window) -> None:
        self._window = window

    def _emit(self, fn_name: str, *args) -> None:
        if not self._window:
            return
        serialized = ", ".join(json.dumps(arg, ensure_ascii=False) for arg in args)
        try:
            self._window.evaluate_js(f"window.{fn_name} && window.{fn_name}({serialized});")
        except Exception:
            pass

    def _snapshot_queue(self) -> list[dict]:
        with self._lock:
            return [dict(j) for j in self._queue]

    def _emit_queue(self) -> None:
        self._emit("onQueueUpdate", self._snapshot_queue())

    # ── أزرار التحكم بالنافذة المدمجة (مثل Kairos) ───────────────
    def window_minimize(self) -> None:
        if self._window:
            self._window.minimize()

    def window_toggle_maximize(self) -> dict:
        if not self._window:
            return {"maximized": False}
        if os.name == "nt":
            try:
                native = getattr(self._window, "native", None)
                if native is not None:
                    import System.Windows.Forms as WinForms
                    from System import Action

                    result_holder = {"maximized": False}

                    def _toggle():
                        if native.WindowState == WinForms.FormWindowState.Maximized:
                            native.WindowState = WinForms.FormWindowState.Normal
                            result_holder["maximized"] = False
                        else:
                            wa = WinForms.Screen.FromControl(native).WorkingArea
                            native.MaximizedBounds = wa
                            native.WindowState = WinForms.FormWindowState.Maximized
                            result_holder["maximized"] = True

                    native.Invoke(Action(_toggle))
                    return result_holder
            except Exception:
                pass
        try:
            if self._posix_maximized:
                self._window.restore()
                self._posix_maximized = False
            else:
                self._window.maximize()
                self._posix_maximized = True
            return {"maximized": self._posix_maximized}
        except Exception:
            return {"maximized": False}

    def window_close(self) -> None:
        self._shutdown()
        if self._window:
            self._window.destroy()

    # ── التهيئة والإعدادات ───────────────────────────────────────
    def get_init_state(self) -> dict:
        return {
            "app_version": APP_VERSION,
            "ytdlp_version": engine.get_ytdlp_version(),
            "config": engine.load_config(),
            "cookies": engine.get_cookies_status(),
            "history": engine.load_history(),
            "queue": self._snapshot_queue(),
            "data_dir": engine.DATA_DIR,
        }

    def get_save_path(self) -> str:
        return engine.get_download_dir()

    def set_save_path(self, path: str) -> str:
        return engine.set_download_dir(path)

    def browse_folder(self) -> str:
        if not self._window:
            return engine.get_download_dir()
        current_dir = engine.get_download_dir()
        initial_dir = current_dir if os.path.isdir(current_dir) else os.path.expanduser("~")
        result = self._window.create_file_dialog(
            webview.FileDialog.FOLDER,
            directory=initial_dir,
        )
        if result and len(result) > 0:
            return engine.set_download_dir(result[0])
        return current_dir

    def set_language(self, lang: str) -> dict:
        clean = "ar" if lang == "ar" else "en"
        cfg = engine.load_config()
        cfg["language"] = clean
        return engine.save_config(cfg)

    def set_default_container(self, container: str) -> dict:
        clean = "mkv" if container == "mkv" else "mp4"
        cfg = engine.load_config()
        cfg["default_container"] = clean
        return engine.save_config(cfg)

    def read_clipboard(self) -> str:
        return _read_clipboard().strip()

    def open_download_folder(self) -> None:
        engine.open_folder()

    def open_file(self, filepath: str) -> dict:
        return engine.open_file(filepath)

    def reveal_in_folder(self, filepath: str) -> dict:
        return engine.reveal_in_folder(filepath)

    def open_external_url(self, url: str) -> None:
        clean = (url or "").strip()
        if clean.startswith(("https://", "http://")):
            webbrowser.open(clean)

    # ── إدارة الكوكيز وتحديث المحرك ──────────────────────────────
    def browse_cookies_file(self) -> dict:
        if not self._window:
            return {"ok": False, "error": "Window not ready."}
        result = self._window.create_file_dialog(
            webview.FileDialog.OPEN,
            directory=os.path.join(os.path.expanduser("~"), "Downloads"),
            allow_multiple=False,
            file_types=("Cookies file (*.txt)", "All files (*.*)"),
        )
        if result and len(result) > 0:
            return engine.import_cookies_file(result[0])
        return {"ok": False, "cancelled": True, "status": engine.get_cookies_status()}

    def clear_cookies_file(self) -> dict:
        return engine.clear_cookies_file()

    def set_cookies_browser(self, browser: str) -> dict:
        allowed = {"", "firefox", "chrome", "edge", "brave", "opera", "vivaldi"}
        clean = (browser or "").strip().lower()
        if clean not in allowed:
            clean = ""
        cfg = engine.load_config()
        cfg["cookies_browser"] = clean
        engine.save_config(cfg)
        return {"ok": True, "status": engine.get_cookies_status()}

    def update_engine(self) -> dict:
        return engine.update_ytdlp()

    # ── جلب معلومات الرابط ───────────────────────────────────────
    def fetch_formats(self, url: str, load_playlist: bool = False) -> dict:
        return engine.fetch_formats(url, load_playlist=bool(load_playlist))

    # ── قائمة انتظار التحميلات (Download Queue) ──────────────────
    def _create_job_dict(self, payload: dict) -> dict:
        return {
            "id": uuid.uuid4().hex[:10],
            "url": (payload.get("url") or "").strip(),
            "title": payload.get("title") or "Media Download",
            "thumbnail": payload.get("thumbnail") or "",
            "platform": payload.get("platform") or engine.detect_platform("", payload.get("url") or ""),
            "mode": "audio" if payload.get("mode") == "audio" else "video",
            "format_id": str(payload.get("format_id") or "best"),
            "has_audio": bool(payload.get("has_audio", False)),
            "container": "mkv" if payload.get("container") == "mkv" else "mp4",
            "audio_preset": str(payload.get("audio_preset") or "mp3_320"),
            "clip_start": (payload.get("clip_start") or "").strip(),
            "clip_end": (payload.get("clip_end") or "").strip(),
            "subtitle_lang": str(payload.get("subtitle_lang") or "none"),
            "is_playlist": bool(payload.get("is_playlist", False)),
            "quality_label": str(payload.get("quality_label") or ""),
            "save_dir": engine.get_download_dir(),
            "status": "queued",
            "pct": 0.0,
            "status_text": "Queued",
            "speed": "",
            "eta": "",
            "size": "",
            "filepath": "",
            "error": "",
        }

    def enqueue_download(self, payload: dict) -> dict:
        if not payload or not (payload.get("url") or "").strip():
            return {"ok": False, "error": "Missing URL."}
        # التحقق المسبق من صيغة وقت القص قبل إضافته لقائمة الانتظار
        try:
            s = engine.parse_timestamp(payload.get("clip_start") or "")
            e = engine.parse_timestamp(payload.get("clip_end") or "")
            if s is not None and e is not None and e <= s:
                return {"ok": False, "error": "End time must be greater than start time."}
        except ValueError as ve:
            return {"ok": False, "error": str(ve)}

        job = self._create_job_dict(payload)
        with self._lock:
            self._queue.insert(0, job)
            should_start = not self._worker_running
            if should_start:
                self._worker_running = True
        self._emit_queue()
        if should_start:
            threading.Thread(target=self._queue_worker, daemon=True).start()
        return {"ok": True, "job_id": job["id"]}

    def enqueue_batch(self, items: list[dict]) -> dict:
        if not items:
            return {"ok": False, "error": "No items selected."}
        added = 0
        with self._lock:
            for item in reversed(items):
                if (item.get("url") or "").strip():
                    self._queue.insert(0, self._create_job_dict(item))
                    added += 1
            should_start = added > 0 and not self._worker_running
            if should_start:
                self._worker_running = True
        self._emit_queue()
        if should_start:
            threading.Thread(target=self._queue_worker, daemon=True).start()
        return {"ok": True, "count": added}

    def cancel_job(self, job_id: str) -> dict:
        proc_to_kill: Optional[subprocess.Popen] = None
        with self._lock:
            for job in self._queue:
                if job["id"] == job_id:
                    if job["status"] == "queued":
                        job["status"] = "cancelled"
                        job["status_text"] = "Cancelled"
                    elif job["status"] == "downloading" and self._active_job_id == job_id:
                        if self._active_cancel_event:
                            self._active_cancel_event.set()
                        proc_to_kill = self._active_proc
                        job["status_text"] = "Cancelling…"
                    break
        if proc_to_kill:
            _kill_process_tree(proc_to_kill)
        self._emit_queue()
        return {"ok": True}

    def remove_job(self, job_id: str) -> dict:
        with self._lock:
            self._queue = [
                j for j in self._queue
                if not (j["id"] == job_id and j["status"] != "downloading")
            ]
        self._emit_queue()
        return {"ok": True}

    def clear_finished_jobs(self) -> dict:
        with self._lock:
            self._queue = [
                j for j in self._queue
                if j["status"] in ("queued", "downloading")
            ]
        self._emit_queue()
        return {"ok": True}

    def _queue_worker(self) -> None:
        while True:
            next_job: Optional[dict] = None
            with self._lock:
                # نأخذ أقدم مهمة في الانتظار (FIFO)
                for job in reversed(self._queue):
                    if job["status"] == "queued":
                        job["status"] = "downloading"
                        job["status_text"] = "Starting…"
                        job["pct"] = 0.0
                        next_job = dict(job)
                        self._active_job_id = job["id"]
                        self._active_cancel_event = threading.Event()
                        self._active_proc = None
                        break
                if next_job is None:
                    self._worker_running = False
                    self._active_job_id = None
                    self._active_cancel_event = None
                    self._active_proc = None
                    break

            self._emit_queue()
            job_id = next_job["id"]
            cancel_ev = self._active_cancel_event

            def _on_process(p: subprocess.Popen) -> None:
                with self._lock:
                    if self._active_job_id == job_id:
                        self._active_proc = p

            def _on_progress(info: dict) -> None:
                with self._lock:
                    for j in self._queue:
                        if j["id"] == job_id:
                            j["pct"] = info.get("pct", j["pct"])
                            j["status_text"] = info.get("status", j["status_text"])
                            j["speed"] = info.get("speed", "")
                            j["eta"] = info.get("eta", "")
                            if info.get("size"):
                                j["size"] = info["size"]
                            break
                self._emit_queue()

            res = engine.run_download(
                url=next_job["url"],
                format_id=next_job["format_id"],
                save_dir=next_job["save_dir"],
                mode=next_job["mode"],
                has_audio=next_job["has_audio"],
                container=next_job["container"],
                audio_preset=next_job["audio_preset"],
                clip_start=next_job["clip_start"],
                clip_end=next_job["clip_end"],
                subtitle_lang=next_job["subtitle_lang"],
                is_playlist=next_job["is_playlist"],
                cancel_event=cancel_ev,
                on_process=_on_process,
                on_progress=_on_progress,
            )

            history_updated: Optional[list[dict]] = None
            with self._lock:
                self._active_proc = None
                for j in self._queue:
                    if j["id"] == job_id:
                        j["speed"] = ""
                        j["eta"] = ""
                        if res.get("cancelled"):
                            j["status"] = "cancelled"
                            j["status_text"] = "Cancelled"
                        elif res.get("ok"):
                            j["status"] = "done"
                            j["pct"] = 100.0
                            j["status_text"] = "Completed"
                            j["filepath"] = res.get("filepath", "")
                            history_updated = engine.add_history_item({
                                "title": j["title"],
                                "url": j["url"],
                                "platform": j["platform"],
                                "mode": j["mode"],
                                "quality": j["quality_label"],
                                "filepath": j["filepath"],
                                "thumbnail": j["thumbnail"],
                            })
                        else:
                            j["status"] = "error"
                            j["error"] = res.get("error") or "Download failed."
                            j["status_text"] = j["error"]
                        break

            self._emit_queue()
            if history_updated is not None:
                self._emit("onHistoryUpdate", history_updated)

    # ── سجل التحميلات (History) ──────────────────────────────────
    def get_history(self) -> list[dict]:
        return engine.load_history()

    def clear_history(self) -> dict:
        engine.clear_history()
        self._emit("onHistoryUpdate", [])
        return {"ok": True}

    def _shutdown(self) -> None:
        _clear_instance_hwnd()
        with self._lock:
            if self._active_cancel_event:
                self._active_cancel_event.set()
            proc = self._active_proc
        if proc:
            _kill_process_tree(proc)


def main() -> None:
    if not _acquire_single_instance():
        sys.exit(0)

    _set_app_user_model_id()

    api = ClipTapApi()
    index_html = os.path.join(engine.WEB_DIR, "index.html")
    webview_storage = os.path.join(engine.DATA_DIR, "webview")
    os.makedirs(webview_storage, exist_ok=True)

    window = webview.create_window(
        title=APP_TITLE,
        url=index_html,
        js_api=api,
        width=1280,
        height=820,
        min_size=(900, 620),
        frameless=True,
        easy_drag=False,
        shadow=True,
        background_color="#090a12",
        text_select=True,
    )
    api._bind_window(window)
    window.events.shown += lambda: _apply_frameless_polish(window, start_maximized=True)
    window.events.closing += lambda: api._shutdown()

    icon_file = engine.ICON_PATH if (os.name == "nt" and os.path.isfile(engine.ICON_PATH)) else None
    webview.start(
        gui="edgechromium" if os.name == "nt" else None,
        http_server=True,
        private_mode=True,
        icon=icon_file,
    )


if __name__ == "__main__":
    main()
