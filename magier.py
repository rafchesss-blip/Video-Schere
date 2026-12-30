"""Bühne mit dem Zauberer: Nacht, Mond als Leinwand, Projektor (aus dem «Волшебник музыки» übernommen)."""
import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
                           QRadialGradient)

W, H = 1200, 760
NACHT, ULTRAMARIN, EIS = QColor("#101A52"), QColor("#2340A0"), QColor("#5C9CCB")
GOLD, ZINNOBER, ELFENBEIN = QColor("#F5C451"), QColor("#CF3527"), QColor("#FFF3D6")
SMARAGD, DUNKELROT, HAUT = QColor("#1F8A70"), QColor("#8E1B1B"), QColor("#F3C7A2")
MOND, MONDRADIUS = QPointF(838, 292), 222
MAGIER, MAGIERGROESSE = QPointF(1078, 716), 0.9
PROJEKTOR = QPointF(640, 640)


def stern(x, y, r, spitzen=5, innen=0.45, dreh=-math.pi / 2):
    pfad = QPainterPath()
    for i in range(spitzen * 2):
        rr = r if i % 2 == 0 else r * innen
        w = dreh + i * math.pi / spitzen
        punkt = QPointF(x + rr * math.cos(w), y + rr * math.sin(w))
        pfad.lineTo(punkt) if i else pfad.moveTo(punkt)
    pfad.closeSubpath()
    return pfad


def male_arm(p, schulter, hand):
    d = hand - schulter
    l = math.hypot(d.x(), d.y()) or 1
    n = QPointF(-d.y() / l, d.x() / l)
    aermel = QPainterPath(schulter + n * 17)
    aermel.quadTo(schulter + d * 0.5 + n * 20, hand + n * 30)
    aermel.lineTo(hand - n * 26)
    aermel.quadTo(schulter + d * 0.5 - n * 18, schulter - n * 17)
    aermel.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#DB4534"))
    p.drawEllipse(schulter, 17, 17)
    p.drawPath(aermel)
    p.setPen(QPen(GOLD, 9, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(hand + n * 29, hand - n * 25)
    p.setPen(Qt.NoPen)
    p.setBrush(HAUT)
    p.drawEllipse(hand + d / l * 9, 13, 13)


def male_magier(p, t, zaubert, jubel):
    """Zeichnet den Zauberer (Ursprung an den Füßen), gibt die Stabspitze zurück."""
    atem = math.sin(t * 1.8) * 3
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(16, 26, 82, 70))
    p.drawEllipse(QPointF(0, 6), 150, 16)

    if jubel:
        hand2 = QPointF(118, -352 + math.sin(t * 7) * 10)
    elif zaubert:
        hand2 = QPointF(122 + math.cos(t * 4) * 8, -262 + math.sin(t * 5) * 22)
    else:
        hand2 = QPointF(112, -178 + atem)
    male_arm(p, QPointF(44, -252 + atem), hand2)

    robe = QPainterPath(QPointF(-52, -275 + atem))
    robe.cubicTo(-72, -160, -108, -70, -128, 0)
    robe.quadTo(0, 24, 128, 0)
    robe.cubicTo(108, -70, 72, -160, 52, -275 + atem)
    robe.closeSubpath()
    g = QLinearGradient(-120, 0, 120, 0)
    g.setColorAt(0, QColor("#E2513D"))
    g.setColorAt(0.55, ZINNOBER)
    g.setColorAt(1, DUNKELROT)
    p.setBrush(g)
    p.drawPath(robe)
    p.save()
    p.setClipPath(robe)
    p.setBrush(GOLD)
    for x, y, r in ((-72, -70, 13), (62, -88, 11), (-44, -128, 8), (84, -36, 9),
                    (-20, -52, 9), (30, -44, 12), (56, -150, 8), (-96, -28, 8)):
        p.drawPath(stern(x, y, r))
    p.setPen(QPen(GOLD, 15))
    p.setBrush(Qt.NoBrush)
    saum = QPainterPath(QPointF(-134, -7))
    saum.quadTo(0, 17, 134, -7)
    p.drawPath(saum)
    p.setPen(QPen(SMARAGD, 20))
    guertel = QPainterPath(QPointF(-100, -168))
    guertel.quadTo(0, -148, 100, -168)
    p.drawPath(guertel)
    p.restore()

    p.save()
    p.translate(0, atem)
    p.rotate(math.sin(t * (4 if zaubert else 1.1)) * (3 if zaubert else 1.5))
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#E9EEF8"))                       # Haare
    p.drawEllipse(QPointF(0, -300), 53, 47)
    p.setBrush(HAUT)
    p.drawEllipse(QPointF(0, -308), 42, 42)
    weh = math.sin(t * 1.5) * 7
    bart = QPainterPath(QPointF(-45, -308))
    bart.cubicTo(-62, -240, -34, -190, weh, -142)
    bart.cubicTo(34, -190, 62, -240, 45, -308)
    bart.cubicTo(34, -282, 16, -290, 0, -290)
    bart.cubicTo(-16, -290, -34, -282, -45, -308)
    p.setBrush(QColor("#FBFCFF"))
    p.drawPath(bart)
    p.setPen(QPen(QColor("#CBD5EA"), 2.5, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    for x in (-20, 0, 20):
        s = QPainterPath(QPointF(x, -250))
        s.quadTo(x * 0.9 + 4, -215, x * 0.4 + weh * 0.7, -182)
        p.drawPath(s)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(224, 92, 72, 95))
    p.drawEllipse(QPointF(-27, -299), 9, 6)
    p.drawEllipse(QPointF(27, -299), 9, 6)
    if (t % 4.2) < 0.13 or jubel:                       # blinzeln / lachen
        p.setPen(QPen(QColor("#2B2140"), 3, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        for x in (-16, 16):
            s = QPainterPath(QPointF(x - 7, -312))
            s.quadTo(x, -320, x + 7, -312)
            p.drawPath(s)
    else:
        for x in (-16, 16):
            p.setBrush(QColor("#2B2140"))
            p.drawEllipse(QPointF(x, -314), 4.8, 6)
            p.setBrush(Qt.white)
            p.drawEllipse(QPointF(x - 1.5, -316.5), 1.7, 1.7)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#B0402F"))                       # Mund
    p.drawChord(QRectF(-12, -288, 24, 22 if jubel or zaubert else 14), 180 * 16, 180 * 16)
    p.setBrush(QColor("#FFFFFF"))                       # Schnurrbart
    for v in (-1, 1):
        s = QPainterPath(QPointF(0, -296))
        s.cubicTo(v * 14, -304, v * 34, -294, v * 44, -278)
        s.cubicTo(v * 28, -278, v * 12, -278, 0, -287)
        p.drawPath(s)
    p.setBrush(QColor("#E8A582"))
    p.drawEllipse(QPointF(0, -301), 9, 8)
    p.setPen(QPen(QColor("#FBFCFF"), 7, Qt.SolidLine, Qt.RoundCap))
    hoch = -6 if zaubert or jubel else 0
    p.drawLine(QPointF(-25, -327), QPointF(-9, -329 + hoch))
    p.drawLine(QPointF(25, -327), QPointF(9, -329 + hoch))

    hut = QPainterPath(QPointF(-55, -338))
    hut.cubicTo(-30, -400, -14, -450, 34 + weh, -496)
    hut.cubicTo(24, -440, 44, -390, 55, -338)
    hut.closeSubpath()
    p.setPen(Qt.NoPen)
    g = QLinearGradient(-50, 0, 55, 0)
    g.setColorAt(0, QColor("#E2513D"))
    g.setColorAt(1, DUNKELROT)
    p.setBrush(g)
    p.drawPath(hut)
    p.setBrush(GOLD)
    for x, y, r in ((-14, -372, 11), (20, -392, 9), (6, -428, 8)):
        p.drawPath(stern(x, y, r))
    p.drawPath(stern(34 + weh, -498, 14))
    p.drawEllipse(QPointF(0, -340), 74, 13)
    p.restore()

    if jubel:
        hand, richtung = QPointF(-112, -355 + math.sin(t * 7 + 1) * 10), -1.9
    elif zaubert:
        hand = QPointF(-118 + math.cos(t * 5) * 16, -242 + math.sin(t * 5) * 22)
        richtung = 2.35 + math.sin(t * 5) * 0.35
    else:
        hand, richtung = QPointF(-114, -222 + atem * 2), -2.2 + math.sin(t * 1.3) * 0.08
    male_arm(p, QPointF(-44, -252 + atem), hand)
    griff = hand + QPointF(math.cos(richtung), math.sin(richtung)) * 4
    spitze = hand + QPointF(math.cos(richtung), math.sin(richtung)) * 88
    p.setPen(QPen(QColor("#4A2A18"), 7, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(griff, spitze)
    p.setPen(Qt.NoPen)
    glanz = QRadialGradient(spitze, 46)
    glanz.setColorAt(0, QColor(255, 236, 160, 230 if zaubert or jubel else 130))
    glanz.setColorAt(1, QColor(255, 236, 160, 0))
    p.setBrush(glanz)
    p.drawEllipse(spitze, 46, 46)
    p.setBrush(ELFENBEIN)
    p.drawPath(stern(spitze.x(), spitze.y(), 15, 5, 0.45, t * 2))
    p.setBrush(HAUT)
    p.drawEllipse(hand + QPointF(math.cos(richtung), math.sin(richtung)) * 12, 10, 10)
    return spitze


def male_projektor(p, t, laeuft):
    """Alter Filmprojektor mit zwei Spulen."""
    x, y = PROJEKTOR.x(), PROJEKTOR.y()
    p.save()
    p.translate(x, y)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(16, 26, 82, 70))
    p.drawEllipse(QPointF(0, 78), 92, 11)
    p.setPen(QPen(QColor("#3A2A20"), 8, Qt.SolidLine, Qt.RoundCap))
    for d in (-44, 0, 44):
        p.drawLine(QPointF(d * .3, 20), QPointF(d, 74))
    p.setPen(Qt.NoPen)
    for sx, sy, r in ((-26, -74, 38), (34, -62, 30)):
        p.save()
        p.translate(sx, sy)
        p.rotate(t * (150 if laeuft else 18))
        p.setBrush(QColor("#17152E"))
        p.drawEllipse(QPointF(0, 0), r, r)
        p.setBrush(GOLD)
        p.drawEllipse(QPointF(0, 0), r * .9, r * .9)
        p.setBrush(QColor("#2E2A50"))
        for i in range(5):
            w = i * math.tau / 5
            p.drawEllipse(QPointF(math.cos(w) * r * .54, math.sin(w) * r * .54), r * .24, r * .24)
        p.drawEllipse(QPointF(0, 0), r * .13, r * .13)
        p.restore()
    g = QLinearGradient(0, -40, 0, 30)
    g.setColorAt(0, QColor("#4B4675"))
    g.setColorAt(1, QColor("#17152E"))
    p.setBrush(g)
    p.drawRoundedRect(QRectF(-56, -38, 106, 66), 12, 12)
    p.setBrush(GOLD)
    p.drawPath(stern(-8, -5, 17))
    p.save()
    p.translate(48, -16)
    p.rotate(-50)
    p.setBrush(QColor("#2E2A50"))
    p.drawRoundedRect(QRectF(-8, -15, 40, 30), 5, 5)
    p.setBrush(GOLD)
    p.drawRoundedRect(QRectF(28, -18, 9, 36), 4, 4)
    p.restore()
    p.restore()


def male_strahl(p, t, kraft):
    """Lichtkegel vom Projektor zum Mond."""
    von = PROJEKTOR + QPointF(71, -45)
    d = MOND - von
    l = math.hypot(d.x(), d.y())
    n = QPointF(-d.y() / l, d.x() / l) * (MONDRADIUS * 0.86)
    weg = QPainterPath(von)
    weg.lineTo(MOND + n)
    weg.lineTo(MOND - n)
    weg.closeSubpath()
    g = QLinearGradient(von, MOND)
    k = kraft * (0.9 + 0.1 * math.sin(t * 23))
    g.setColorAt(0, QColor(255, 240, 190, int(190 * k)))
    g.setColorAt(1, QColor(255, 240, 190, int(28 * k)))
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawPath(weg)


def male_hintergrund(p, x0, y0, x1, y1):
    zufall = random.Random(7)
    g = QLinearGradient(0, min(y0, 0), 0, 620)
    g.setColorAt(0, NACHT)
    g.setColorAt(0.55, ULTRAMARIN)
    g.setColorAt(1, EIS)
    p.fillRect(QRectF(x0, y0, x1 - x0, y1 - y0), g)
    p.setPen(Qt.NoPen)
    for _ in range(190):
        x, y = zufall.uniform(x0, x1), zufall.uniform(y0, 470)
        p.setBrush(QColor(255, 243, 214, zufall.randint(50, 210)))
        r = zufall.uniform(0.7, 2.2)
        p.drawEllipse(QPointF(x, y), r, r)

    mond = MOND
    g = QRadialGradient(mond, 430)
    g.setColorAt(0, QColor(255, 240, 200, 150))
    g.setColorAt(0.5, QColor(255, 240, 200, 70))
    g.setColorAt(1, QColor(255, 240, 200, 0))
    p.setBrush(g)
    p.drawEllipse(mond, 430, 430)
    p.setBrush(QColor("#FFE9B4"))
    p.drawEllipse(mond, MONDRADIUS, MONDRADIUS)
    p.setBrush(QColor(236, 200, 130, 80))
    for dx, dy, r in ((-120, -70, 34), (110, -120, 24), (140, 50, 40), (-150, 60, 22), (60, 150, 26)):
        p.drawEllipse(mond + QPointF(dx, dy), r, r)

    def turm(x, boden, b, h, farbe):            # Zwiebelturm
        p.setPen(Qt.NoPen)
        p.setBrush(farbe)
        p.drawRect(QRectF(x - b / 2, boden - h, b, h))
        kuppel = QPainterPath(QPointF(x - b * 0.42, boden - h))
        kuppel.cubicTo(x - b * 1.05, boden - h - b * 0.7, x - b * 0.25, boden - h - b * 1.1,
                       x, boden - h - b * 1.75)
        kuppel.cubicTo(x + b * 0.25, boden - h - b * 1.1, x + b * 1.05, boden - h - b * 0.7,
                       x + b * 0.42, boden - h)
        p.drawPath(kuppel)
        p.setBrush(GOLD)
        p.drawPath(stern(x, boden - h - b * 1.85, b * 0.16 + 2))
        p.setBrush(QColor("#FFD777"))
        p.drawRoundedRect(QRectF(x - b * 0.12, boden - h + b * 0.4, b * 0.24, b * 0.5),
                          b * 0.12, b * 0.12)

    fern = QColor("#2C4C9C")
    for x, b, h in ((1120, 36, 95), (1070, 28, 60), (1165, 28, 70),
                    (508, 28, 48), (548, 36, 82), (590, 26, 56)):
        turm(x, 655, b, h, fern)

    def huegel(farbe, punkte):
        weg = QPainterPath(QPointF(x0, punkte[0]))
        n = len(punkte) - 1
        dx = (x1 - x0) / n
        for i in range(n):
            x = x0 + dx * i
            weg.cubicTo(x + dx / 2, punkte[i], x + dx / 2, punkte[i + 1], x + dx, punkte[i + 1])
        weg.lineTo(x1, y1)
        weg.lineTo(x0, y1)
        p.setBrush(farbe)
        p.drawPath(weg)
    p.setPen(Qt.NoPen)
    huegel(QColor("#8FB9DE"), [630, 652, 622, 640, 612, 636])
    huegel(QColor("#D9E9F7"), [690, 672, 688, 664, 672, 684])


# ---------- Was herumfliegt ----------

def _sofort(p, i):
    """Kleines Sofortbild mit gemaltem Motiv."""
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#FFFEFA"))
    p.drawRoundedRect(QRectF(-34, -38, 68, 78), 3, 3)
    himmel = ("#8CC7EE", "#F7B7C5", "#B9E3C6", "#F7D58A")[i % 4]
    p.setBrush(QColor(himmel))
    p.drawRect(QRectF(-28, -32, 56, 52))
    p.save()
    p.setClipRect(QRectF(-28, -32, 56, 52))
    if i % 4 == 0:                                  # Meer und Sonne
        p.setBrush(QColor("#FFE27A"))
        p.drawEllipse(QPointF(10, -14), 9, 9)
        p.setBrush(QColor("#2E78B8"))
        p.drawRect(QRectF(-28, 2, 56, 20))
        p.setBrush(QColor("#FFFFFF"))
        p.drawPolygon([QPointF(-14, 4), QPointF(-14, -18), QPointF(2, 4)])
    elif i % 4 == 1:                                # Blume
        p.setBrush(QColor("#2F8F5B"))
        p.drawRect(QRectF(-1.5, 0, 3, 24))
        p.setBrush(QColor("#E53950"))
        for k in range(6):
            p.drawEllipse(QPointF(math.cos(k * 1.047) * 9, -8 + math.sin(k * 1.047) * 9), 7, 7)
        p.setBrush(GOLD)
        p.drawEllipse(QPointF(0, -8), 6, 6)
    elif i % 4 == 2:                                # Haus
        p.setBrush(QColor("#FFF3D6"))
        p.drawRect(QRectF(-14, -6, 28, 26))
        p.setBrush(ZINNOBER)
        p.drawPolygon([QPointF(-19, -6), QPointF(0, -24), QPointF(19, -6)])
        p.setBrush(QColor("#7B4A2C"))
        p.drawRect(QRectF(-4, 6, 8, 14))
    else:                                           # zwei Menschen
        for x, c in ((-10, "#CF3527"), (10, "#2340A0")):
            p.setBrush(QColor(c))
            p.drawEllipse(QPointF(x, 20), 13, 18)
            p.setBrush(HAUT)
            p.drawEllipse(QPointF(x, -7), 8.5, 9)
    p.restore()


def _klappe(p, _i):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#1B1A2A"))
    p.drawRoundedRect(QRectF(-36, -16, 72, 48), 4, 4)
    p.save()
    p.translate(-36, -18)
    p.rotate(-14)
    p.drawRect(QRectF(0, -12, 72, 12))
    p.setBrush(ELFENBEIN)
    for i in range(4):
        x = 4 + i * 18
        p.drawPolygon([QPointF(x, 0), QPointF(x + 8, 0), QPointF(x + 14, -12), QPointF(x + 6, -12)])
    p.restore()
    p.setBrush(GOLD)
    p.drawPath(stern(0, 9, 14))


def _herz_klein(p, _i):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#E53950"))
    s = QPainterPath(QPointF(0, 26))
    s.cubicTo(-44, -5, -25, -35, 0, -14)
    s.cubicTo(25, -35, 44, -5, 0, 26)
    p.drawPath(s)


def bildchen(malen, i=0):
    pm = QPixmap(300, 300)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(150, 150)
    p.scale(3, 3)
    malen(p, i)
    p.end()
    return pm


def flugbilder():
    return ([bildchen(_sofort, i) for i in range(4)] + [bildchen(_klappe), bildchen(_herz_klein)]
            + [bildchen(_sofort, i) for i in range(4)])
