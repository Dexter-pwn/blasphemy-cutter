"""Generate the Blasphemy Cutter icon set (black / paper / red editorial mark).

The mark is a stack of three memory cells: a filled paper cell, an active red
cell and an empty dashed cell, with an editorial red spine on the left.

Run from the project root:
    python tools/generate_icon.py
Outputs into plugins/blasphemy_stack/assets/.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "plugins" / "blasphemy_stack" / "assets"

BLACK = QColor("#0a0a0a")
PAPER = QColor("#f3f0e8")
RED = QColor("#e10600")
WHITE = QColor("#fffdf8")


def render(size: int) -> QImage:
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, False)
    s = size / 256.0

    def rect(x, y, w, h):
        return QRectF(x * s, y * s, w * s, h * s)

    # Black slab
    p.fillRect(rect(0, 0, 256, 256), BLACK)

    # Editorial red spine on the left
    p.fillRect(rect(0, 0, 22, 256), RED)

    # Cell 1 — filled paper cell with ink value stripe
    p.fillRect(rect(48, 42, 180, 46), PAPER)
    p.fillRect(rect(66, 60, 92, 10), BLACK)
    p.fillRect(rect(168, 60, 40, 10), RED)

    # Cell 2 — active red cell with paper value stripe
    p.fillRect(rect(48, 105, 180, 46), RED)
    p.fillRect(rect(66, 123, 96, 10), WHITE)

    # Cell 3 — empty dashed cell
    pen = QPen(PAPER)
    pen.setWidthF(max(2.0, 8.0 * s))
    pen.setStyle(Qt.CustomDashLine)
    pen.setDashPattern([1.6, 1.2])
    pen.setCapStyle(Qt.FlatCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    inset = pen.widthF() / 2.0
    p.drawRect(rect(48, 168, 180, 46).adjusted(inset, inset, -inset, -inset))

    p.end()
    return img


def main() -> int:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    ASSETS.mkdir(parents=True, exist_ok=True)
    for size in (16, 32, 64, 128, 256):
        name = f"blasphemy-{size}.png"
        if not render(size).save(str(ASSETS / name)):
            print("failed to write", name)
            return 1
        print("written", ASSETS / name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
