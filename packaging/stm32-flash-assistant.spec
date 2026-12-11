# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path


project_root = Path(SPECPATH).resolve().parent
openocd_root_value = os.environ.get("OPENOCD_ROOT")
if not openocd_root_value:
    raise RuntimeError("Set OPENOCD_ROOT to the xPack OpenOCD directory before building.")

openocd_root = Path(openocd_root_value).expanduser().resolve()
openocd_executable = openocd_root / "bin" / "openocd.exe"
libusb_dll = openocd_root / "bin" / "libusb-1.0.dll"
libftdi_dll = openocd_root / "bin" / "libftdi1.dll"
openocd_scripts = openocd_root / "openocd" / "scripts"
openocd_licenses = openocd_root / "distro-info" / "licenses"
openocd_readme = openocd_root / "README.md"
icon_path = project_root / "assets" / "daplink.ico"

required_paths = (
    openocd_executable,
    libusb_dll,
    libftdi_dll,
    openocd_scripts,
    openocd_licenses,
    openocd_readme,
    icon_path,
)
missing_paths = [str(path) for path in required_paths if not path.exists()]
if missing_paths:
    raise RuntimeError("Missing build inputs:\n" + "\n".join(missing_paths))

analysis = Analysis(
    [str(project_root / "src" / "stm32_flash_assistant.py")],
    pathex=[str(project_root)],
    binaries=[
        (str(openocd_executable), "openocd/bin"),
        (str(libusb_dll), "openocd/bin"),
        (str(libftdi_dll), "openocd/bin"),
    ],
    datas=[
        (str(openocd_scripts), "openocd/openocd/scripts"),
        (str(openocd_licenses), "openocd/distro-info/licenses"),
        (str(openocd_readme), "openocd"),
        (str(icon_path), "assets"),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(analysis.pure)

exe = EXE(
    pyz,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name="STM32 DAPLink 烧录助手",
    icon=str(icon_path),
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
