# 🎬 ClipTap v2.0 | كليب تاب

تطبيق سطح مكتب أصلي وسريع لويندوز لتحميل وقص الفيديوهات والصوتيات من **أكثر من 1,000 منصة** — مبني باستخدام Python و **pywebview (WebView2)** و **yt-dlp** و **FFmpeg**.

<p align="center">
  <a href="README.md"><b>🇬🇧 Read Documentation in English (README.md)</b></a>
</p>

![Version](https://img.shields.io/badge/Version-2.0.0-ff3b5c?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.10+-3776ab?style=for-the-badge&logo=python&logoColor=white)
![WebView2](https://img.shields.io/badge/Desktop-WebView2_Native-0078d4?style=for-the-badge)
![yt--dlp](https://img.shields.io/badge/Engine-yt--dlp-brightgreen?style=for-the-badge)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

---

## ✨ المميزات الرئيسية

- 🌐 **دعم +1,000 منصة تلقائياً** — حمّل من **YouTube**، **TikTok (بدون علامة مائية)**، **X / Twitter**، **Instagram**، **Reddit**، **Twitch**، **Facebook**، **SoundCloud**، **Vimeo** وغيرها مع تعرّف ذكي تلقائي على المنصة.
- 🖥️ **تطبيق سطح مكتب أصلي (WebView2)** — واجهة داكنة عصرية كاملة الشاشة بدون إطار ويندوز منفصل (Frameless)، مع أزرار تحكم مدمجة ومنع تكرار النوافذ (Single-Instance Lock) لاستعادة النافذة المفتوحة تلقائياً.
- ✂️ **قص سريع ودقيق للمقاطع (Clip & Trim)** — حدّد وقت البداية والنهاية (`MM:SS` أو `HH:MM:SS`) لتحميل الجزء المطلوب فقط عبر النسخ المباشر (Stream Copy) بدون إعادة ترميز وبصفر فقدان جودة حتى **4K 60fps**.
- 🎥 **فيديو (MP4 / MKV) وصوت فقط** — حفظ الفيديو حتى دقة **4K / 8K HDR** بصيغة `MP4` أو `MKV`، أو استخراج الصوت بصيغ **MP3 (320k / 192k)** و **M4A** و **FLAC** و **WAV** مع تضمين صورة الغلاف والبيانات الوصفية.
- 💬 **الترجمة وقوائم التشغيل** — تضمين الترجمة العربية والإنجليزية مباشرة داخل الفيديو، وتصفح/اختيار مقاطع قوائم التشغيل بسهولة.
- 📋 **قائمة انتظار حية (Queue) وسجل تحميلات** — أضف عدة روابط معاً وتابع السرعة (`MB/s`) والوقت المتبقي وزر الإلغاء الفوري، بالإضافة إلى أزرار **فتح الملف** و **عرض في المجلد** من السجل.
- 🍪 **مدير كوكيز مدمج** — استورد ملف `cookies.txt` أو اسحب الكوكيز مباشرة من متصفحك داخل **الإعدادات** للمقاطع المقيدة بالعمر أو التي تتطلب تسجيل دخول.
- 🔄 **تحديث المحرك بضغطة زر** — حدّث `yt-dlp` من داخل التطبيق بدون الحاجة لإعادة تثبيت البرنامج.
- 🌍 **واجهة ثنائية اللغة (العربية RTL / English LTR)** — تبديل فوري للغة، مع مثبّت ويندوز بالوضع الداكن يدعم **11 لغة**.

---

## 🚀 التحميل والتثبيت السريع (ويندوز، ماك، ولينكس)

حمّل النسخة المناسبة لنظام تشغيلك من صفحة **[أحدث إصدار (Releases)](../../releases/latest)**:

| النظام | المعمارية | الصيغة | الملف |
| :--- | :---: | :--- | :--- |
| **🪟 Windows 10 / 11** | `x64` (64-bit) | **مثبّت (Installer)** *(وضع داكن · 11 لغة · بدون UAC)* | `ClipTap-v2.0.0-Windows-x64-Setup.exe` |
| **🪟 Windows 10 / 11** | `x64` (64-bit) | **نسخة محمولة (Portable)** *(بدون تثبيت — فك وشغّل)* | `ClipTap-v2.0.0-Windows-x64-Portable.zip` |
| **🪟 Windows 10 / 11** | `x86` (32-bit) | **نسخة محمولة (Portable)** *(ويندوز 32-bit)* | `ClipTap-v2.0.0-Windows-x86-Portable.zip` |
| **🍎 macOS** | `arm64` *(معالجات Apple Silicon M1–M4)* | **حزمة `.dmg`** | `ClipTap-v2.0.0-macOS-arm64.dmg` |
| **🍎 macOS** | `x64` *(معالجات Intel)* | **حزمة `.dmg`** | `ClipTap-v2.0.0-macOS-x64.dmg` |
| **🐧 Linux** | `x64` (64-bit) | **أرشيف `.tar.gz`** *(يشمل `install-desktop.sh`)* | `ClipTap-v2.0.0-Linux-x64.tar.gz` |
| **🔐 التحقق الأمني** | الكل | **بصمات SHA-256** | `SHA256SUMS.txt` |

*(لا حاجة لتثبيت Python أو `yt-dlp` أو `FFmpeg` — جميعها مدمجة جاهزة داخل كل حزمة! وتُحفظ إعداداتك وسجل التحميلات والكوكيز بخصوصية تامة في `~/.cliptap`).*

> **🍎 ملاحظة لمستخدمي macOS (أول تشغيل):** لأن التطبيق مفتوح المصدر وغير موقّع بشهادة Apple المدفوعة، اسحب `ClipTap.app` إلى مجلد `Applications` ونفّذ الأمر التالي مرة واحدة فقط:
> ```bash
> xattr -cr /Applications/ClipTap.app
> ```
>
> **🐧 ملاحظة للينكس:** فك ضغط ملف `.tar.gz` وشغّل `./install-desktop.sh` لإضافة البرنامج لقائمة التطبيقات، أو شغّل `./ClipTap` مباشرة.

---

## 🍪 اختياري: المقاطع المقيدة بالعمر أو التي تتطلب تسجيل دخول

إذا طلب منك مقطع تسجيل الدخول (مثل مقاطع يوتيوب المقيدة بالعمر أو بعض روابط منصات التواصل):

1. افتح **الإعدادات (⚙)** داخل ClipTap.
2. اختر **استيراد `cookies.txt`** (المُصدَّر من متصفحك وأنت مسجل الدخول) **أو** اختر متصفحك مباشرة *(يُفضّل Firefox على ويندوز)*.
3. أعد محاولة الرابط — سيستخدم ClipTap الكوكيز تلقائياً.

*(نصيحة: لبعض روابط يوتيوب التي تتطلب حل تحديات JS، وجود [Node.js](https://nodejs.org/) أو [Deno](https://deno.com/) على جهازك يتيح لـ ClipTap فتح جميع الجودات المتاحة تلقائياً).*

---

## 💻 التشغيل من الكود المصدري (للمطورين)

### المتطلبات
- **Windows 10 / 11** (مكوّن WebView2 مدمج في النظام)
- **Python 3.10+**
- [**yt-dlp.exe**](https://github.com/yt-dlp/yt-dlp/releases) — ضعه بجانب `main.py`
- [**ffmpeg.exe**](https://ffmpeg.org/download.html) — ضعه بجانب `main.py`

### التثبيت والتشغيل
```bash
git clone https://github.com/senpaiksa22/ClipTap.git
cd ClipTap
pip install -r requirements.txt
python main.py
```

### بناء التطبيق والمثبّت (`.exe`)
```bash
build.bat
```
يقوم `build.bat` بتثبيت الاعتماديات وبناء التطبيق عبر **PyInstaller** (`dist/ClipTap/ClipTap.exe`) وتجميع مثبّت **Inno Setup 6** تلقائياً في `installer_output/ClipTap-Setup-v2.0.0.exe`.

---

## 📁 هيكل المشروع

```text
ClipTap/
├── main.py              # تطبيق pywebview الأصلي، النافذة بدون إطار، قفل النسخة الواحدة وقائمة الانتظار
├── engine.py            # محرك yt-dlp المستقل (+1000 منصة، القص، الترجمة، الصوت، السجل والكوكيز)
├── web/
│   └── index.html       # واجهة WebView2 ثنائية اللغة (عربي RTL / إنجليزي LTR)
├── YT-Downloader.spec   # إعدادات PyInstaller
├── installer.iss        # سكربت مثبّت Inno Setup 6 (الوضع الداكن + 11 لغة + بدون UAC)
├── build.bat            # سكربت البناء والتجميع بضغطة زر
├── requirements.txt     # اعتماديات بايثون (pywebview, pyinstaller)
├── logo80.ico           # أيقونة التطبيق
├── .gitignore
├── LICENSE              # رخصة MIT
├── README.md            # التوثيق بالإنجليزية
└── README.ar.md         # التوثيق بالعربية
```

---

## 📄 الترخيص

هذا المشروع مفتوح المصدر ومتاح بموجب رخصة **[MIT License](LICENSE)**.

<p align="center">
  صُنع بـ ❤️ بواسطة <a href="https://github.com/senpaiksa22">senpaiksa22</a>
</p>
