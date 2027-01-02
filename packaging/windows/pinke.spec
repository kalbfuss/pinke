"""PyInstaller onedir configuration for the self-contained pinke application."""
from pathlib import Path
import sys

ROOT = Path(SPECPATH).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packaging" / "windows"))

from PyInstaller.utils.hooks import copy_metadata
from generate_manifest import write_manifest

MANIFEST = ROOT / "build" / "resources.manifest"
NOTICES = ROOT / "build" / "THIRD_PARTY_NOTICES.txt"
write_manifest(ROOT, MANIFEST)
if not NOTICES.is_file():
    raise SystemExit("Generate THIRD_PARTY_NOTICES.txt before running PyInstaller")

datas = [
    (str(ROOT / "src" / "pinke" / "locale"), "pinke/locale"),
    (str(ROOT / "examples"), "examples"),
    (str(MANIFEST), "."),
    (str(ROOT / "LICENSE"), "."),
    (str(NOTICES), "licenses"),
]
datas += copy_metadata("pinke")

a = Analysis(
    [str(ROOT / "src" / "pinke" / "__main__.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=datas,
    hiddenimports=["sqlalchemy.dialects.sqlite"],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="pinke",
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="pinke",
)
