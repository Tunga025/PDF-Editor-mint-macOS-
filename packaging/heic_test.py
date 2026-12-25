"""See whether Qt reads a HEIC picture, the kind that an iPhone takes, on this Mac.

Usage: python packaging/heic_test.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QImage, QImageReader

application = QGuiApplication(sys.argv[:1] + ["-platform", "offscreen"])
print("pictures Qt reads here:", " ".join(sorted(bytes(kind.data()).decode() for kind in QImageReader.supportedImageFormats())))
with tempfile.TemporaryDirectory() as folder:
    png, heic = Path(folder) / "photo.png", Path(folder) / "photo.heic"
    drawn = QImage(400, 200, QImage.Format.Format_RGB32)
    drawn.fill(Qt.GlobalColor.white)
    for x in range(100):
        for y in range(50):
            drawn.setPixelColor(x, y, Qt.GlobalColor.black)     # a dark corner at the top left
    drawn.save(str(png))
    made = subprocess.run(["sips", "-s", "format", "heic", str(png), "--out", str(heic)], capture_output=True, text=True, check=False)
    if not heic.exists():
        sys.exit(f"this Mac makes no HEIC pictures: {made.stderr}")
    reader = QImageReader(str(heic))
    reader.setAutoTransform(True)
    read = reader.read()
    if read.isNull():
        sys.exit(f"HEIC can't be read: {reader.errorString()}")
    dark, light = read.pixelColor(50, 25).lightness(), read.pixelColor(350, 150).lightness()
    if (read.width(), read.height()) != (400, 200) or dark > 60 or light < 200:
        sys.exit(f"HEIC is read wrongly: {read.width()} x {read.height()}, {dark}, {light}")
print("HEIC test passed")
