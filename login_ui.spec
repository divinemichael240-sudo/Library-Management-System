# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['C:\\Users\\USER\\Desktop\\New folder\\expense_tracker\\login_ui.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\Users\\USER\\Desktop\\New folder\\expense_tracker\\assets', 'assets'), ('C:\\Users\\USER\\Desktop\\New folder\\expense_tracker\\expenses.db', '.'), ('C:\\Users\\USER\\Desktop\\New folder\\expense_tracker\\add_expense_dialog.py', '.'), ('C:\\Users\\USER\\Desktop\\New folder\\expense_tracker\\database.py', '.'), ('C:\\Users\\USER\\Desktop\\New folder\\expense_tracker\\dashboard_ui.py', '.'), ('C:\\Users\\USER\\Desktop\\New folder\\expense_tracker\\notifications.py', '.'), ('C:\\Users\\USER\\Desktop\\New folder\\expense_tracker\\toast.py', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='login_ui',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
