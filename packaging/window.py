"""The window that opens with the disk image: a blue cover on the left, two icons to drag on the right.

Its picture is painted here, so that the version in it is always right. The chosen design is in points,
measured from the upper left corner below the title bar.
"""
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QImage, QPainter, QPainterPath, QPen  # noqa: E402

WIDTH, HEIGHT = 720, 466
BELOW = 40              # more picture under the window, because title bars differ in height between versions of macOS
TITLE_BAR = 28
COVER = 268
ICON = 116
APP_AT, FOLDER_AT = (362, 199), (604, 199)      # the middle of each icon; closer to the edge, Finder adds a scroll bar

BLUE, DARK_BLUE, PALE_BLUE = QColor("#2b3fae"), QColor("#22338f"), QColor("#dfe4fb")
MINT, ARROW = QColor("#45d6a4"), QColor("#25c08a")
INK, SOFT_INK, LINE = QColor("#1f2a33"), QColor("#46545c"), QColor("#d3dad7")

HEADING = ("ลากไอคอนซ้าย", "ไปวางบนโฟลเดอร์ขวา")
FIRST_OPENING = "เปิดโปรแกรมครั้งแรก"
STEPS = ("Mac จะเตือน ให้กด Done", "ไปที่ System Settings > Privacy & Security", "กด Open Anyway ทำครั้งเดียว")


def letter_ko():
    """The letter of the logo, 233.6 wide and 250 high."""
    path = QPainterPath(QPointF(38.1, 118.4))
    path.lineTo(0, 102.8)
    for x1, y1, x2, y2 in ((1.8, 79.8, 11.1, 60.7), (20.4, 41.7, 36.1, 28.1), (51.9, 14.6, 73.4, 7.3), (94.9, 0, 120.1, 0),
                           (146.7, 0, 167.8, 7.1), (188.8, 14.2, 203.5, 27.5), (218.1, 40.8, 225.8, 59.6), (233.6, 78.5, 233.6, 101.5)):
        path.quadTo(x1, y1, x2, y2)
    for x, y in ((233.6, 290), (176.9, 290), (176.9, 109)):  # the legs go on below the window
        path.lineTo(x, y)
    for x1, y1, x2, y2 in ((176.9, 78.5, 161.3, 62.1), (145.8, 45.7, 116.6, 45.7), (93.5, 45.7, 76.5, 55.6), (59.4, 65.6, 52.7, 81.6)):
        path.quadTo(x1, y1, x2, y2)
    path.lineTo(70, 88.2)
    path.quadTo(84.2, 93.5, 89.5, 100.6)
    path.quadTo(94.9, 107.7, 94.9, 121.9)
    path.lineTo(94.9, 290)
    path.lineTo(38.1, 290)
    path.closeSubpath()
    return path


def layout(app, picture):
    """What dmgbuild has to know to place the icons on the picture."""
    return {
        "files": [str(app)], "symlinks": {"Applications": "/Applications"},
        "icon_locations": {app.name: APP_AT, "Applications": FOLDER_AT},
        "background": str(picture), "window_rect": ((200, 180), (WIDTH, HEIGHT + TITLE_BAR)),
        "default_view": "icon-view", "icon_size": ICON, "text_size": 14,
    }


class InstallerWindow:
    """Paints the picture behind the icons."""

    def __init__(self, fonts, name, label, maker, needs_permission):
        self._app = QGuiApplication.instance() or QGuiApplication([])
        for weight in ("Regular", "Bold"):
            QFontDatabase.addApplicationFont(str(Path(fonts) / f"IBMPlexSansThaiLooped-{weight}.ttf"))
        self._name, self._about = name, (f"เวอร์ชัน {label}", f"ผู้จัดทำ {maker}")
        self._needs_permission = needs_permission

    def save(self, path):
        """Write the picture for ordinary screens and, beside it, the one for sharp ones."""
        for scale, mark in ((1, ""), (2, "@2x")):
            image = QImage(WIDTH * scale, (HEIGHT + BELOW) * scale, QImage.Format.Format_RGB32)
            image.fill(Qt.GlobalColor.white)
            painter = QPainter(image)
            painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
            painter.scale(scale, scale)
            self._paint(painter)
            painter.end()
            if not image.save(str(path.with_name(f"{path.stem}{mark}{path.suffix}"))):
                raise OSError(f"cannot write {path}")

    def _paint(self, painter):
        self._paint_cover(painter)
        for row, line in enumerate(HEADING):
            self._write(painter, line, 300, 55 + row * 34, 24, INK, bold=True)
        self._paint_arrow(painter)
        if self._needs_permission:
            self._paint_first_opening(painter)

    def _paint_cover(self, painter):
        painter.save()
        painter.setClipRect(QRectF(0, 0, COVER, HEIGHT + BELOW))
        painter.fillRect(QRectF(0, 0, COVER, HEIGHT + BELOW), BLUE)
        painter.translate(-76, HEIGHT - 299)
        painter.scale(1.2, 1.2)
        painter.fillPath(letter_ko(), Qt.GlobalColor.white)
        painter.restore()
        painter.fillRect(QRectF(COVER - 44, HEIGHT - 300, 18, 300 + BELOW), MINT)
        self._write(painter, self._name, 26, 45, 19, Qt.GlobalColor.white, bold=True)
        for row, line in enumerate(self._about):
            self._write(painter, line, 26, 70 + row * 19, 13, PALE_BLUE)

    def _paint_arrow(self, painter):
        painter.setPen(QPen(ARROW, 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.drawPolyline([QPointF(440, 199), QPointF(522, 199)])
        painter.drawPolyline([QPointF(500, 177), QPointF(524, 199), QPointF(500, 221)])

    def _paint_first_opening(self, painter):
        painter.fillRect(QRectF(300, 322, 388, 1), LINE)
        self._write(painter, FIRST_OPENING, 300, 354, 15, INK, bold=True)
        for row, step in enumerate(STEPS):
            self._write(painter, f"{row + 1}. {step}", 300, 380 + row * 24, 14, SOFT_INK)

    @staticmethod
    def _write(painter, text, x, baseline, size, color, bold=False):
        font = QFont("IBM Plex Sans Thai Looped")
        font.setPixelSize(size)
        font.setBold(bold)
        painter.setFont(font)
        painter.setPen(color)
        painter.drawText(QPointF(x, baseline), text)
