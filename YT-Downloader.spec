# -*- mode: python ; coding: utf-8 -*-
# Cross-platform PyInstaller spec for ClipTap v2.0 (Windows WebView2, macOS WebKit, Linux GTK)

import os
import sys
from PyInstaller.utils.hooks import collect_all

IS_WIN = sys.platform == 'win32'
IS_MAC = sys.platform == 'darwin'

block_cipher = None

webview_datas, webview_binaries, webview_hidden = collect_all('webview')
extra_datas, extra_binaries, extra_hidden = [], [], []

if IS_WIN:
    for pkg in ('clr_loader', 'pythonnet'):
        d, b, h = collect_all(pkg)
        extra_datas += d
        extra_binaries += b
        extra_hidden += h
    extra_hidden.append('clr')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=webview_binaries + extra_binaries,
    datas=[
        ('web', 'web'),
        ('logo80.ico', '.'),
    ] + webview_datas + extra_datas,
    hiddenimports=[
        'engine',
        'bottle',
        'proxy_tools',
    ] + webview_hidden + extra_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'eel', 'gevent', 'greenlet'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

icon_file = 'logo80.ico' if IS_WIN else ('logo.icns' if (IS_MAC and os.path.exists('logo.icns')) else None)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ClipTap',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=IS_WIN,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_file,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=IS_WIN,
    upx_exclude=[],
    name='ClipTap',
)

if IS_MAC:
    app = BUNDLE(
        coll,
        name='ClipTap.app',
        icon=icon_file,
        bundle_identifier='com.senpaiksa22.cliptap',
        info_plist={
            'CFBundleDisplayName': 'ClipTap',
            'CFBundleShortVersionString': '2.0.0',
            'NSHighResolutionCapable': True,
        },
    )
