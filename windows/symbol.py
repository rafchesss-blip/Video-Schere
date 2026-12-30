"""Macht aus ../symbol.png das Windows-Symbol symbol.ico; kleine Größen zeigen nur Mond und Schere."""
import struct
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
import schere as s

app = QGuiApplication([])
gross = QImage(str(HIER.parent / "symbol.png"))
klein = QImage(512, 512, QImage.Format_ARGB32_Premultiplied)
klein.fill(Qt.transparent)
p = QPainter(klein)
p.setRenderHint(QPainter.Antialiasing)
p.setPen(QPen(s.GOLD, 26))
p.setBrush(QColor("#1B2F86"))
p.drawRoundedRect(QRectF(16, 16, 480, 480), 108, 108)
p.setPen(Qt.NoPen)
p.setBrush(QColor("#FFE9B4"))
p.drawEllipse(QPointF(256, 256), 200, 200)
p.translate(262, 258)
p.scale(1.45, 1.45)
s.male_schere(p, 20)
p.end()
groessen, daten = [16, 20, 24, 32, 40, 48, 64, 128, 256], []
for n in groessen:
    b = QBuffer()
    b.open(QBuffer.WriteOnly)
    (gross if n >= 64 else klein).scaled(n, n, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).save(b, "PNG")
    daten.append(bytes(b.data()))
ico, start = struct.pack("<HHH", 0, 1, len(daten)), 6 + 16 * len(daten)
for n, d in zip(groessen, daten):
    ico += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(d), start)
    start += len(d)
(HIER / "symbol.ico").write_bytes(ico + b"".join(daten))
