# PyInstaller recipe for the macOS app; build.py runs it.
import re
from os.path import dirname, join, normpath
from pathlib import Path

ROOT = Path(SPECPATH).parent
PROGRAM = ROOT / "program"
QT = ("QtCore", "QtGui", "QtWidgets", "QtNetwork", "QtSvg", "QtPrintSupport", "QtDBus")  # QtGui itself needs QtDBus
PLUGINS = ("platforms/libqcocoa.dylib", "styles/libqmacstyle.dylib",
           "imageformats/libqjpeg.dylib", "imageformats/libqwebp.dylib", "imageformats/libqmacheif.dylib")  # photos of signatures

MISSING = {part for source in (PROGRAM / "pdfthai").rglob("*.py")
           for part in re.findall(r"PySide6\.(Qt\w+)", source.read_text("utf-8"))} - set(QT)
if MISSING:  # better no app than one that can't start
    raise SystemExit(f"the program uses parts of Qt that this recipe leaves out: {sorted(MISSING)}")


def wanted(entry):
    name, source, kind = entry
    # A link is worth keeping only while the file it points at is kept.
    return used(name) and (kind != "SYMLINK" or used(normpath(join(dirname(name), source))))


def used(name):
    """PyInstaller brings all of Qt's plugins, and with them parts of Qt this program never uses."""
    for start, keep in (("PySide6/Qt/plugins/", PLUGINS), ("PySide6/Qt/lib/", tuple(f"{q}.framework" for q in QT))):
        if name.startswith(start):
            return name[len(start):].startswith(keep)
    return not name.startswith(("PySide6/Qt/translations/", "PySide6/Qt/qml/"))


a = Analysis([str(PROGRAM / "main.py")], pathex=[str(PROGRAM)],
             datas=[(str(PROGRAM / "fonts"), "fonts"), (str(PROGRAM / "data"), "data"), (str(PROGRAM / "LICENSES.txt"), ".")],
             excludes=["pdfthai.system.windows", "tkinter", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtTest"])
a.binaries = [e for e in a.binaries if wanted(e)]
a.datas = [e for e in a.datas if wanted(e)]
LOST = [plugin for plugin in PLUGINS if not any(name.endswith("/plugins/" + plugin) for name, *_ in a.binaries)]
if LOST:
    raise SystemExit(f"these plugins of Qt were not found: {LOST}")
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="PDFThai", console=False, target_arch="universal2")
app = BUNDLE(COLLECT(exe, a.binaries, a.datas, name="PDFThai"), name="PDFThai.app",
             icon=str(ROOT / "build" / "mac" / "icon.icns"), bundle_identifier="com.pdfthai.editor")
