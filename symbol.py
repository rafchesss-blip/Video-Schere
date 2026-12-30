"""Zeichnet das Programmsymbol symbol.png (QT_QPA_PLATFORM=offscreen)."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QImage, QPainter, QPainterPath, QPen, QColor, QGuiApplication
import schere as s

app = QGuiApplication([])
q = QImage(512, 512, QImage.Format_ARGB32_Premultiplied)
q.fill(Qt.transparent)
p = QPainter(q)
p.setRenderHint(QPainter.Antialiasing)
k = QPainterPath()
k.addRoundedRect(QRectF(14, 14, 484, 484), 108, 108)
p.save()
p.setClipPath(k)
s.male_nacht(p, 512, 512)
p.setPen(Qt.NoPen)
p.setBrush(QColor("#FFE9B4"))
p.drawEllipse(QPointF(256, 250), 190, 190)
for y in (-70, 60, 330, 460):
    s.male_film(p, QRectF(70 + (10 if y > 200 else 0), y, 170, 130))
p.translate(300, 262)
p.scale(1.45, 1.45)
s.male_schere(p, 20)
p.restore()
p.setPen(QPen(s.GOLD, 16))
p.setBrush(Qt.NoBrush)
p.drawPath(k)
p.end()
q.save(str(s.HIER / "symbol.png"))
