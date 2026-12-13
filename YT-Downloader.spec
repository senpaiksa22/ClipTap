# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec file for ClipTap v2.0 (pywebview / WebView2)

from PyInstaller.utils.hooks import collect_all

block_cipher = None

webview_datas, webview_binaries, webview_hidden = collect_all('webview')
clr_datas, clr_binaries, clr_hidden = collect_all('clr_loader')
pynet_datas, pynet_binaries, pynet_hidden = collect_all('pythonnet')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=webview_binaries + clr_binaries + pynet_binaries,
    datas=[
        ('web', 'web'),
        ('logo80.ico', '.'),
    ] + webview_datas + clr_datas + pynet_datas,
    hiddenimports=[
        'engine',
        'bottle',
        'proxy_tools',
        'clr',
    ] + webview_hidden + clr_hidden + pynet_hidden,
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

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ClipTap',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='logo80.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ClipTap',
)
