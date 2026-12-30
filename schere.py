"""«Волшебные ножницы»: Videos ganz einfach kürzen."""
import math
import os
import queue
import random
import shutil
import sys
import tempfile
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PySide6.QtCore import (QMimeData, QPointF, QRectF, QStandardPaths, Qt, QTimer,
                            QUrl, Signal)
from PySide6.QtGui import (QColor, QDesktopServices, QDrag, QFont, QFontDatabase, QIcon, QImage, QKeySequence,
                           QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QShortcut)
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink
from PySide6.QtWidgets import (QApplication, QButtonGroup, QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
                               QLabel, QPushButton, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

import magier
import sprache
import werk
from sprache import T, komma

NAME = T("Волшебные ножницы")
HIER = Path(__file__).resolve().parent
MIN_SEKUNDEN = 3.0          # so lange darf der Zauberer mindestens schneiden
TEMPI = [(.25, T("В 4 раза медленнее")), (.5, T("В 2 раза медленнее")), (.75, T("Чуть медленнее")), (1.0, T("Обычная")),
         (1.5, T("Чуть быстрее")), (2.0, T("В 2 раза быстрее")), (3.0, T("В 3 раза быстрее")), (4.0, T("В 4 раза быстрее"))]
KLEINST = 0.2               # kürzestes Stück in Sekunden
ROT, GOLD, NACHT, CREME = QColor("#CF3527"), QColor("#F5C451"), QColor("#101A52"), QColor("#FFF3D6")
TITEL = "serif"

STIL = """
* { font-family: 'Ubuntu', 'Segoe UI', 'Noto Sans'; font-size: 19px; color: #2B2140; }
QToolTip { background: #FFF6E3; color: #2B2140; border: 2px solid #F5C451; padding: 6px; }
QLabel#titel { font-family: '%s'; font-size: 36px; font-weight: 700; color: #F5C451; }
QLabel#hell { color: #FFF3D6; font-size: 21px; }
QLabel#ueber { font-size: 23px; font-weight: 700; }
QFrame#karte { background: #FFF6E3; border-radius: 22px; }
QPushButton { background: #FFFFFF; border: 2px solid #C9BFA6; border-radius: 16px; padding: 9px 12px; }
QPushButton:hover { background: #FFEFC4; border-color: #F5C451; }
QPushButton:pressed { background: #F5C451; }
QPushButton:focus { border-color: #2340A0; }
QPushButton:disabled { color: #A79F92; background: #EFE8D8; }
QPushButton:checked { background: #2340A0; color: #FFF3D6; border-color: #2340A0; }
QPushButton#gold { background: #F5C451; border: 3px solid #F5C451; color: #5E1010; font-weight: 700; font-size: 24px;
    border-radius: 27px; padding: 11px 28px; }
QPushButton#gold:hover { background: #FFDB7D; }
QPushButton#gold:focus { border-color: #FFF3D6; }
QPushButton#nacht { background: #101A52; color: #FFF3D6; border: 2px solid #8FB9DE; border-radius: 20px; padding: 10px 20px; }
QPushButton#nacht:hover { background: #2340A0; }
QPushButton#nacht:focus { border-color: #F5C451; }
QPushButton#nacht:disabled { color: #7F8AB8; border-color: #46548F; }
QPushButton#rot { background: #CF3527; color: #FFFFFF; border: 2px solid #CF3527; border-radius: 20px; padding: 10px 20px; font-weight: 700; }
QPushButton#rot:hover { background: #E2513D; }
QPushButton#rot:focus { border-color: #F5C451; }
QPushButton#rot:disabled { background: #101A52; color: #7F8AB8; border-color: #46548F; }
QDialog { background: #FFF6E3; }
"""


def knopf(text, tat, art=None, tipp=None, an=False):
    k = QPushButton(text)
    k.setCursor(Qt.PointingHandCursor)
    k.setCheckable(an)
    if art:
        k.setObjectName(art)
    if tipp:
        k.setToolTip(tipp)
    if tat:
        k.clicked.connect(lambda *_: tat())
    return k


def schild(text, art=None, umbruch=True):
    l = QLabel(text)
    l.setTextFormat(Qt.PlainText)
    l.setWordWrap(umbruch)
    if art:
        l.setObjectName(art)
    return l


def frage(eltern, text, ja=T("Да"), nein=T("Нет")):
    """Große, klare Rückfrage. True, False oder None (Fenster geschlossen)."""
    d = QDialog(eltern)
    d.setWindowTitle(NAME)
    wahl = [None]

    def nimm(w):
        wahl[0] = w
        d.accept()
    l = QVBoxLayout(d)
    l.setContentsMargins(30, 26, 30, 24)
    l.setSpacing(22)
    s = schild(text, "ueber")
    s.setMinimumWidth(460)
    l.addWidget(s)
    r = QHBoxLayout()
    r.addStretch(1)
    if nein:
        r.addWidget(knopf(nein, lambda: nimm(False)))
    g = knopf(ja, lambda: nimm(True), "gold")
    g.setDefault(True)
    r.addWidget(g)
    l.addLayout(r)
    d.exec()
    return wahl[0]


def uhr(s, genau=False):
    s = max(0.0, s)
    if genau:
        z = int(s * 10 + 1e-6)
        return komma(f"{z // 600}:{z // 10 % 60:02d}.{z % 10}")
    s = int(s + 0.5)
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def videos_aus(daten):
    if not daten.hasUrls():
        return []
    pf = [Path(u.toLocalFile()) for u in daten.urls() if u.isLocalFile()]
    return [p for p in pf if p.is_file() and p.suffix.lower() in werk.VIDEO]


def male_nacht(p, b, h, wellen=True):
    z = random.Random(5)
    g = QLinearGradient(0, 0, 0, h)
    g.setColorAt(0, NACHT)
    g.setColorAt(1, QColor("#2C55AE"))
    p.fillRect(QRectF(0, 0, b, h), g)
    p.setPen(Qt.NoPen)
    for _ in range(130):
        p.setBrush(QColor(255, 243, 214, z.randint(35, 170)))
        r = z.uniform(.7, 2)
        p.drawEllipse(QPointF(z.uniform(0, b), z.uniform(0, h * .75)), r, r)
    for farbe, y, d in (("#8FB9DE", h - 46, 16), ("#D9E9F7", h - 24, 12)) if wellen else ():
        weg = QPainterPath(QPointF(0, y))
        weg.cubicTo(b * .25, y - d * 2, b * .4, y + d, b * .6, y - d * .5)
        weg.cubicTo(b * .8, y - d * 2, b * .9, y, b, y - d)
        weg.lineTo(b, h)
        weg.lineTo(0, h)
        p.setBrush(QColor(farbe))
        p.drawPath(weg)


def male_schere(p, auf):
    """Goldene Schere, Spitzen nach links, Drehpunkt im Ursprung; auf = halber Öffnungswinkel in Grad."""
    for s in (1, -1):
        p.save()
        p.scale(1, s)
        p.rotate(auf)
        p.setPen(QPen(QColor("#8A97AD"), 2))
        p.setBrush(QColor("#E9EEF6"))
        k = QPainterPath(QPointF(-170, 1))
        k.quadTo(-90, -17, 8, -13)
        k.lineTo(14, 5)
        k.lineTo(-170, 1)
        p.drawPath(k)
        p.setPen(QPen(ROT, 15, Qt.SolidLine, Qt.RoundCap))
        p.setBrush(Qt.NoBrush)
        p.drawLine(QPointF(6, -3), QPointF(52, 12))
        p.drawEllipse(QPointF(88, 26), 36, 25)
        p.restore()
    p.setPen(QPen(QColor("#A87B16"), 2))
    p.setBrush(GOLD)
    p.drawEllipse(QPointF(0, 0), 8, 8)


def male_film(p, r, bild=None):
    """Ein Filmbild mit Löchern links und rechts."""
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#1B1733"))
    p.drawRect(r)
    p.setBrush(CREME)
    n = 4
    for i in range(n):
        y = r.top() + r.height() * (i + .5) / n - 6
        for x in (r.left() + 6, r.right() - 16):
            p.drawRoundedRect(QRectF(x, y, 10, 12), 2, 2)
    innen = r.adjusted(24, 4, -24, -4)
    if bild and not bild.isNull():
        v = min(bild.width() / innen.width(), bild.height() / innen.height())
        b, h = innen.width() * v, innen.height() * v
        p.drawImage(innen, bild, QRectF((bild.width() - b) / 2, (bild.height() - h) / 2, b, h))
    else:
        p.setBrush(QColor("#5C9CCB"))
        p.drawRect(innen)


class Nacht(QWidget):
    wellen = True

    def __init__(self):
        super().__init__()
        self.grund = None

    def resizeEvent(self, e):
        self.grund = None
        super().resizeEvent(e)

    def paintEvent(self, _):
        if self.grund is None:
            self.grund = QPixmap(self.size())
            p = QPainter(self.grund)
            p.setRenderHint(QPainter.Antialiasing)
            male_nacht(p, self.width(), self.height(), self.wellen)
            p.end()
        p = QPainter(self)
        p.drawPixmap(0, 0, self.grund)
        self.male(p)

    def male(self, p):
        pass


class Buehne(Nacht):
    """Nacht mit Mond und Zauberer; gezeichnet auf 1200 x 760 und passend vergrößert."""

    def __init__(self):
        super().__init__()
        self.zaubert, self.jubel, self.bilder = False, 0.0, []
        self.stuecke, self.schnipp, self.lauf = [], 0.0, 0.0
        self.t0 = self.vor = time.monotonic()
        self.takt = QTimer(self)
        self.takt.timeout.connect(self._takt)

    def showEvent(self, _):
        self.takt.start(33)

    def hideEvent(self, _):
        self.takt.stop()

    def mass(self):
        m = min(self.width() / 1200, self.height() / 760)
        return m, (self.width() - 1200 * m) / 2, self.height() - 760 * m

    def setze_auf(self, w, x, y, b, h):
        m, dx, dy = self.mass()
        w.setGeometry(int(dx + x * m), int(dy + y * m), int(b * m), int(h * m))

    def ordne(self):
        pass

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.ordne()

    def _takt(self):
        jetzt = time.monotonic()
        dt, self.vor = min(.1, jetzt - self.vor), jetzt
        self.jubel = max(0.0, self.jubel - dt)
        if self.zaubert:
            self.lauf += dt * 150
            self.schnipp += dt
            if self.lauf >= 100:                    # ein Filmbild ist durch: schnipp
                self.lauf -= 100
                self.schnipp = 0.0
                b = self.bilder.pop(0) if self.bilder else None
                if b is not None:
                    self.bilder.append(b)
                self.stuecke.append([690.0, 400.0, random.uniform(-50, 50), 40.0, 0.0, random.uniform(-120, 120), b])
        for s in self.stuecke:
            s[3] += 620 * dt
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] += s[5] * dt
        self.stuecke = [s for s in self.stuecke if s[1] < 900]
        self.update()

    def male(self, p):
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        m, dx, dy = self.mass()
        t = time.monotonic() - self.t0
        p.save()
        p.translate(dx, dy)
        p.scale(m, m)
        p.setPen(Qt.NoPen)
        for r, a in ((262, 26), (238, 40), (212, 255)):
            p.setBrush(QColor(255, 233, 180, a))
            p.drawEllipse(QPointF(900, 330), r, r)
        if self.zaubert:
            for i in range(-1, 5):
                b = self.bilder[i % len(self.bilder)] if self.bilder else None
                male_film(p, QRectF(620, 250 - i * 100 + self.lauf, 140, 100), b)
        for x, y, _vx, _vy, w, _vw, b in self.stuecke:
            p.save()
            p.translate(x, y)
            p.rotate(w)
            male_film(p, QRectF(-70, -50, 140, 100), b)
            p.restore()
        p.save()
        p.translate(960, 722)
        p.scale(1.12, 1.12)
        magier.male_magier(p, t, self.zaubert, self.jubel > 0)
        p.restore()
        if self.zaubert:
            p.save()
            p.translate(770, 352)
            auf = 24 * min(1.0, abs(self.schnipp - .1) / .3) if self.schnipp < .4 else 24
            male_schere(p, 3 + auf)
            p.restore()
        for i in range(26 if self.jubel > 0 else 0):
            z = random.Random(i * 7)
            s = 5.0 - self.jubel
            x = 900 + math.cos(i * .75) * z.uniform(90, 420) * min(1, s)
            y = 300 + math.sin(i * .75) * z.uniform(70, 260) * min(1, s) + s * s * 14
            p.setBrush([GOLD, QColor("#8FE3CB"), QColor("#FF9C8A"), CREME][i % 4])
            p.setPen(Qt.NoPen)
            p.setOpacity(min(1.0, self.jubel / 2))
            p.drawPath(magier.stern(x, y, z.uniform(8, 17)))
        p.setOpacity(1)
        self.male_text(p)
        p.restore()

    def male_text(self, p):
        pass


def schreibe(p, text, x, y, px, farbe=GOLD, titel=True):
    f = QFont(TITEL if titel else "Ubuntu")
    f.setPixelSize(px)
    f.setBold(titel)
    p.setFont(f)
    p.setPen(farbe)
    p.drawText(QPointF(x, y), text)


class Startseite(Buehne):
    waehlen = Signal()

    def __init__(self):
        super().__init__()
        self.k = knopf(T("Выбрать видео"), self.waehlen.emit, "gold")
        self.k.setParent(self)
        self.text = schild(T("Здесь можно укоротить видео: убрать лишнее в начале, в конце или в середине. "
                           "А ещё ускорить, замедлить или пустить задом наперёд.\n\n"
                           "Нажмите на кнопку или просто перетащите видео сюда."), "hell")
        self.text.setParent(self)
        self.text.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.sprachen = sprache.sprachwahl(self)

    def ordne(self):
        self.setze_auf(self.text, 56, 268, 520, 220)
        self.setze_auf(self.k, 56, 500, 400, 84)
        self.sprachen.move(self.width() - self.sprachen.width() - 18, 16)

    def male_text(self, p):
        schreibe(p, T("Волшебные"), 54, 130, 74)
        schreibe(p, T("ножницы"), 54, 212, 74)


class Leinwand(QWidget):
    """Zeigt das Videobild. Umgewandelt wird erst beim Malen, so fallen bei Eile Bilder einfach aus."""
    getippt = Signal()

    def __init__(self):
        super().__init__()
        self.rahmen = self.bild = None
        self.drehung, self.spiegel, self.hinweis = 0, False, ""
        self.setMinimumSize(320, 170)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.PointingHandCursor)

    def neues(self, f):
        if f.isValid():
            self.rahmen, self.hinweis = f, ""
            self.update()

    def leer(self, hinweis=""):
        self.rahmen = self.bild = None
        self.hinweis = hinweis
        self.update()

    def paintEvent(self, _):
        if self.rahmen is not None:
            q = self.rahmen.toImage()
            self.rahmen = None
            if not q.isNull():
                self.bild = q
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        weg = QPainterPath()
        weg.addRoundedRect(QRectF(self.rect()), 16, 16)
        p.fillPath(weg, QColor("#0B123C"))
        p.setClipPath(weg)
        if self.bild:
            b, h = self.bild.width(), self.bild.height()
            quer = self.drehung % 180 != 0
            m = min(self.width() / (h if quer else b), self.height() / (b if quer else h))
            p.save()
            p.translate(self.width() / 2, self.height() / 2)
            if self.spiegel:                        # wie beim Speichern: erst drehen, dann spiegeln
                p.scale(-1, 1)
            p.rotate(self.drehung)
            p.drawImage(QRectF(-b * m / 2, -h * m / 2, b * m, h * m), self.bild)
            p.restore()
        if self.hinweis:
            schrift = QFont(self.font())
            schrift.setPixelSize(22)
            p.setFont(schrift)
            p.setPen(CREME)
            p.drawText(self.rect().adjusted(20, 20, -20, -20), Qt.AlignCenter | Qt.TextWordWrap, self.hinweis)

    def mousePressEvent(self, _):
        self.getippt.emit()


class Band(QWidget):
    """Filmleiste des Ergebnisses mit zwei roten Griffen und der Abspielstelle."""
    springe = Signal(float)
    geaendert = Signal()
    RAND, GRIFF, OBEN = 44, 34, 26

    def __init__(self):
        super().__init__()
        self.setFixedHeight(136)
        self.setMouseTracking(True)
        self.teile, self.bilder = [(0.0, 1.0)], {}
        self.von, self.bis, self.stelle, self.zieht = 0.0, 1.0, 0.0, None

    @property
    def dauer(self):
        return sum(b - a for a, b in self.teile)

    def lade(self, teile, behalte_bilder=True):
        self.teile = teile
        if not behalte_bilder:
            self.bilder = {}
        self.von, self.bis = 0.0, self.dauer
        self.stelle = min(self.stelle, self.dauer)
        self.geaendert.emit()
        self.update()

    def alles(self):
        return self.von < 0.01 and self.bis > self.dauer - 0.01

    def quelle(self, t):
        """Zeit im Ergebnis -> Zeit im Original."""
        for a, b in self.teile:
            if t < b - a:
                return a + max(0.0, t)
            t -= b - a
        return self.teile[-1][1]

    def x(self, t):
        return self.RAND + t / self.dauer * (self.width() - 2 * self.RAND)

    def zeit(self, x):
        return min(self.dauer, max(0.0, (x - self.RAND) / (self.width() - 2 * self.RAND) * self.dauer))

    def griffe(self):
        h = self.height() - self.OBEN
        return (QRectF(self.x(self.von) - self.GRIFF, self.OBEN, self.GRIFF, h),
                QRectF(self.x(self.bis), self.OBEN, self.GRIFF, h))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        l, r = self.RAND, self.width() - self.RAND
        oben, h = self.OBEN + 6, self.height() - self.OBEN - 12
        p.fillRect(QRectF(l, oben, r - l, h), QColor("#1B1733"))
        n = max(4, round((r - l) / (h * 1.5)))
        for i in range(n):
            f = QRectF(l + (r - l) * i / n, oben + 4, (r - l) / n - 2, h - 8)
            if self.bilder:
                q = self.quelle((i + .5) / n * self.dauer)
                b = self.bilder[min(self.bilder, key=lambda z: abs(z - q))]
                v = min(b.width() / f.width(), b.height() / f.height())
                bb, hh = f.width() * v, f.height() * v
                p.drawImage(f, b, QRectF((b.width() - bb) / 2, (b.height() - hh) / 2, bb, hh))
            else:
                p.fillRect(f, QColor("#33407F"))
        dunkel = QColor(16, 26, 82, 185)
        p.fillRect(QRectF(l, oben, self.x(self.von) - l, h), dunkel)
        p.fillRect(QRectF(self.x(self.bis), oben, r - self.x(self.bis), h), dunkel)
        s = 0.0
        p.setPen(QPen(CREME, 2, Qt.DashLine))
        for a, b in self.teile[:-1]:                # Nahtstellen
            s += b - a
            p.drawLine(QPointF(self.x(s), oben), QPointF(self.x(s), oben + h))
        g1, g2 = self.griffe()
        p.setPen(QPen(ROT, 5))
        p.drawLine(QPointF(g1.right(), self.OBEN + 2), QPointF(g2.left(), self.OBEN + 2))
        p.drawLine(QPointF(g1.right(), self.height() - 3), QPointF(g2.left(), self.height() - 3))
        for g, richtung in ((g1, 1), (g2, -1)):
            p.setPen(Qt.NoPen)
            p.setBrush(ROT if self.zieht is None else QColor("#E2513D"))
            p.drawRoundedRect(g, 9, 9)
            c = g.center()
            p.setPen(QPen(CREME, 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPolyline([QPointF(c.x() - 5 * richtung, c.y() - 13), QPointF(c.x() + 6 * richtung, c.y()),
                            QPointF(c.x() - 5 * richtung, c.y() + 13)])
        x = self.x(self.stelle)
        p.setPen(QPen(NACHT, 7))
        p.drawLine(QPointF(x, 18), QPointF(x, self.height()))
        p.setPen(QPen(GOLD, 4))
        p.drawLine(QPointF(x, 18), QPointF(x, self.height()))
        p.setPen(QPen(NACHT, 2))
        p.setBrush(GOLD)
        p.drawEllipse(QPointF(x, 13), 12, 12)

    def mousePressEvent(self, e):
        x, y = e.position().x(), e.position().y()
        g1, g2 = self.griffe()
        if y < self.OBEN - 1 and abs(x - self.x(self.stelle)) < 20:
            self.zieht = "stelle"
        elif g1.adjusted(-12, 0, 6, 0).contains(x, y):
            self.zieht = "von"
        elif g2.adjusted(-6, 0, 12, 0).contains(x, y):
            self.zieht = "bis"
        else:
            self.zieht = "stelle"
        self.versatz = {"von": self.x(self.von) - x, "bis": self.x(self.bis) - x}.get(self.zieht, 0)
        self.mouseMoveEvent(e)

    def mouseMoveEvent(self, e):
        x, y = e.position().x(), e.position().y()
        if self.zieht is None:
            nah = any(g.adjusted(-12, 0, 12, 0).contains(x, y) for g in self.griffe())
            self.setCursor(Qt.SizeHorCursor if nah else Qt.PointingHandCursor)
            return
        t = self.zeit(x + self.versatz)
        if self.zieht == "von":
            self.setze(von=t)
            t = self.von
        elif self.zieht == "bis":
            self.setze(bis=t)
            t = max(0.0, self.bis - 0.04)
        self.springe.emit(t)

    def mouseReleaseEvent(self, _):
        self.zieht = None
        self.update()

    def setze(self, von=None, bis=None):
        if von is not None:
            self.von = max(0.0, min(von, self.dauer - KLEINST))
            self.bis = max(self.bis, self.von + KLEINST)
        if bis is not None:
            self.bis = min(self.dauer, max(bis, KLEINST))
            self.von = min(self.von, self.bis - KLEINST)
        self.geaendert.emit()
        self.update()


def ohne(teile, von, bis):
    """Schneidet [von, bis] (Zeit im Ergebnis) heraus."""
    aus, s = [], 0.0
    for a, b in teile:
        e = s + b - a
        if von > s:
            aus.append((a, a + min(von, e) - s))
        if bis < e:
            aus.append((a + max(bis, s) - s, b))
        s = e
    return [(a, b) for a, b in aus if b - a > 0.04]


def nur(teile, von, bis):
    """Behält nur [von, bis]."""
    aus, s = [], 0.0
    for a, b in teile:
        e = s + b - a
        if min(bis, e) - max(von, s) > 0.04:
            aus.append((a + max(von, s) - s, a + min(bis, e) - s))
        s = e
    return aus


class Schnittseite(Nacht):
    zurueck = Signal()
    fertig = Signal()
    _bild = Signal(int, float, bytes)
    _probe = Signal(int, float, str)                # Fassung rückwärts: Anteil, Datei wenn fertig
    wellen = False                                  # unten steht hier Text

    def __init__(self):
        super().__init__()
        self.pfad, self.inf, self.alt, self.nr = None, None, [], 0
        self.tempo, self.drehung, self.spiegel, self.stop_bei, self.kaputt = 1.0, 0, False, None, False
        self.rueck, self.probe, self.probe_laeuft, self.will_spielen = False, None, False, False
        self.quelle_rueck, self.stueck, self.probenfaden = False, 0, None
        self.ordner = tempfile.TemporaryDirectory(prefix="schere", ignore_cleanup_errors=True)
        self._probe.connect(self._probe_da)
        self.helfer = ThreadPoolExecutor(3)
        self._bild.connect(self._bildchen_da)
        self.ton = QAudioOutput(self)
        self.spieler = QMediaPlayer(self)
        self.spieler.setAudioOutput(self.ton)
        self.senke = QVideoSink(self)
        self.spieler.setVideoSink(self.senke)
        self.spieler.errorOccurred.connect(self._spielfehler)
        self.spieler.mediaStatusChanged.connect(self._status)

        self.titel = schild(NAME, "titel", False)
        self.k_zurueck = knopf(T("↶ Отменить"), self.nimm_zurueck, "nacht", T("Вернуть как было (Ctrl+Z)"))
        self.k_fertig = knopf(T("Сохранить видео"), self.fertig.emit, "gold")
        kopf = QHBoxLayout()
        kopf.setSpacing(16)
        kopf.addWidget(knopf(T("◀ Назад"), self.zurueck.emit, "nacht"))
        kopf.addWidget(self.titel, 1)
        kopf.addWidget(self.k_zurueck)
        kopf.addWidget(self.k_fertig)

        self.wand = Leinwand()
        self.senke.videoFrameChanged.connect(self.wand.neues)
        self.wand.getippt.connect(self.umschalten)
        self.k_spiel = knopf(T("▶  Смотреть"), self.umschalten, "nacht")
        self.k_spiel.setMinimumWidth(170)
        self.zeit = schild("", "hell", False)
        steuer = QHBoxLayout()
        steuer.setSpacing(12)
        steuer.addWidget(self.k_spiel)
        steuer.addWidget(self.zeit)
        steuer.addStretch(1)
        steuer.addWidget(knopf(T("Начало здесь"), lambda: self.band.setze(von=self.band.stelle), "nacht",
                               T("Поставить левую красную ручку туда, где сейчас видео")))
        steuer.addWidget(knopf(T("Конец здесь"), lambda: self.band.setze(bis=self.band.stelle), "nacht",
                               T("Поставить правую красную ручку туда, где сейчас видео")))
        links = QVBoxLayout()
        links.setSpacing(10)
        links.addWidget(self.wand, 1)
        links.addLayout(steuer)
        mitte = QHBoxLayout()
        mitte.setSpacing(18)
        mitte.addLayout(links, 1)
        mitte.addWidget(self._karte())

        self.band = Band()
        self.band.springe.connect(self.springe)
        self.band.geaendert.connect(self._zeige_stand)
        self.hinweis = schild("", "hell")
        self.k_nur = knopf(T("Оставить только это"), self.behalte, "nacht", T("Всё остальное будет убрано"))
        self.k_ohne = knopf(T("✂ Вырезать это"), self.entferne, "rot", T("Отмеченный кусок исчезнет"))
        unten = QHBoxLayout()
        unten.setSpacing(14)
        unten.addWidget(self.hinweis, 1)
        unten.addWidget(self.k_nur)
        unten.addWidget(self.k_ohne)
        l = QVBoxLayout(self)
        l.setContentsMargins(26, 18, 26, 22)
        l.setSpacing(12)
        l.addLayout(kopf)
        l.addLayout(mitte, 1)
        l.addWidget(self.band)
        l.addLayout(unten)
        self.takt = QTimer(self)
        self.takt.setInterval(25)
        self.takt.timeout.connect(self._takt)

    def _karte(self):
        k = QFrame()
        k.setObjectName("karte")
        k.setFixedWidth(374)
        g = QGridLayout(k)
        g.setContentsMargins(18, 14, 18, 16)
        g.setSpacing(6)
        g.addWidget(schild(T("Скорость"), "ueber"), 0, 0, 1, 2)
        self.l_tempo = schild("", None, False)
        self.l_tempo.setAlignment(Qt.AlignCenter)
        self.k_langsam = knopf(T("Медленнее"), lambda: self.stufe(-1))
        self.k_schnell = knopf(T("Быстрее"), lambda: self.stufe(1))
        g.addWidget(self.l_tempo, 1, 0, 1, 2)
        g.addWidget(self.k_langsam, 2, 0)
        g.addWidget(self.k_schnell, 2, 1)
        g.addWidget(schild(T("Видео"), "ueber"), 3, 0, 1, 2)
        self.k_stumm = knopf(T("Без звука"), lambda: self.ton.setMuted(self.k_stumm.isChecked()), an=True)
        self.k_spiegel = knopf(T("⇄ Отразить"), self.spiegle_bild, tipp=T("Как в зеркале: левая и правая стороны поменяются"), an=True)
        g.addWidget(knopf(T("↻ Повернуть"), self.drehe), 4, 0)
        g.addWidget(self.k_spiegel, 4, 1)
        self.k_rueck = knopf(T("Задом наперёд"), self.drehe_um, tipp=T("Видео пойдёт от конца к началу"), an=True)
        g.addWidget(self.k_stumm, 5, 0)
        g.addWidget(self.k_rueck, 5, 1)
        g.addWidget(schild(T("Размер файла"), "ueber"), 6, 0, 1, 2)
        self.g_klein = QButtonGroup(self)
        for i, (t, tipp) in enumerate(((T("Как было"), T("Лучшее качество")),
                                       (T("Поменьше"), T("Маленький файл, удобно отправлять")))):
            b = knopf(t, None, tipp=tipp, an=True)
            self.g_klein.addButton(b, i)
            g.addWidget(b, 7, i)
        g.setRowStretch(8, 1)
        return k

    # --- laden ---
    def lade(self, pfad, inf):
        self.halt()
        self.pfad, self.inf, self.alt, self.kaputt = pfad, inf, [], False
        self.nr += 1
        self.tempo = 1.0
        self._setze_lage(0, False)
        self.rueck, self.probe, self.probe_laeuft, self.will_spielen = False, None, False, False
        self.quelle_rueck = False
        self.k_rueck.setChecked(False)
        self.g_klein.button(0).setChecked(True)
        self.k_stumm.setChecked(False)
        self.k_stumm.setEnabled(inf["ton"])
        self.ton.setMuted(False)
        self.spieler.setPlaybackRate(1.0)
        self.wand.leer(T("Открываю видео…"))
        self.band.stelle = 0.0
        self.band.lade([(0.0, inf["dauer"])], False)
        self.spieler.setSource(QUrl.fromLocalFile(str(pfad)))
        self.spieler.pause()
        self.spieler.setPosition(0)
        n, nr = 36, self.nr
        for i in sorted(range(n), key=lambda i: (i % 4, i)):        # erst grob, dann fein
            self.helfer.submit(self._hole, nr, pfad, (i + .5) / n * inf["dauer"])

    def _hole(self, nr, pfad, t):
        if nr == self.nr:
            try:
                self._bild.emit(nr, t, werk.bildchen(pfad, t))
            except (OSError, RuntimeError):         # Fenster ist schon zu
                pass

    def _bildchen_da(self, nr, t, daten):
        q = QImage.fromData(daten) if daten else QImage()
        if nr == self.nr and not q.isNull():
            self.band.bilder[self.inf["dauer"] - t if self.rueck else t] = q
            self.band.update()
            if self.kaputt and self.wand.bild is None:
                self.wand.bild = q
                self.wand.update()

    def _spielfehler(self, _art, text):
        print("Vorschau:", text)
        self.kaputt = True
        self.wand.leer(T("Показать это видео не получается, но разрезать его можно."))

    # --- abspielen ---
    def laeuft(self):
        return self.takt.isActive()

    def umschalten(self):
        if self.laeuft():
            self.halt()
            return
        if self.kaputt or not self.pfad:
            return
        if self.will_spielen:                       # doch nicht warten
            self.halt()
            return
        if self.rueck and not self.quelle_rueck:
            self.will_spielen = True
            self.k_spiel.setText(T("Готовлю…"))
            self._mach_probe()
            return
        b = self.band
        self.stop_bei = None
        if not b.alles():                           # nur das Markierte zeigen
            if not b.von - .05 <= b.stelle < b.bis - .15:
                b.stelle = b.von
            self.stop_bei = b.bis
        elif b.stelle > b.dauer - .15:
            b.stelle = 0.0
        self._ort(b.stelle)
        self.spieler.play()
        self.takt.start()
        self.k_spiel.setText(T("❚❚  Пауза"))

    # --- rückwärts ---
    def _mach_probe(self):
        """Kleine Fassung rückwärts für die Vorschau: Abspielprogramme können selbst nicht rückwärts."""
        if self.probe_laeuft or self.probe:
            return
        self.probe_laeuft = True
        nr, pfad, inf = self.nr, self.pfad, self.inf
        ziel = Path(self.ordner.name) / f"{nr}.mp4"

        def melde(anteil):
            if nr != self.nr:
                raise werk.Abbruch
            if anteil is not None:
                self._probe.emit(nr, anteil, "")

        def arbeite():
            try:
                werk.speichere(pfad, inf, [(0.0, inf["dauer"])], ziel, melde, rueck=True, probe=True)
                self._probe.emit(nr, 1.0, str(ziel))
            except werk.Abbruch:
                pass
            except Exception:
                traceback.print_exc()
                if nr == self.nr:
                    self._probe.emit(nr, -1.0, "")
        self.probenfaden = threading.Thread(target=arbeite, daemon=True)
        self.probenfaden.start()

    def _probe_da(self, nr, anteil, datei):
        if nr != self.nr:
            return
        if datei:
            self.probe, self.probe_laeuft = datei, False
            self._waehle_quelle()
        elif anteil < 0:
            self.probe_laeuft = False
            self.halt()
            self.hinweis.setText(T("Показать задом наперёд не получилось, но сохранить можно."))
        elif self.will_spielen:
            self.k_spiel.setText(T("Готовлю {} %").format(int(anteil * 100)))

    def _waehle_quelle(self):
        """Lädt Original oder umgedrehte Fassung in den Spieler; weiter geht es in _status."""
        soll = self.rueck and bool(self.probe)
        if soll != self.quelle_rueck:
            self.quelle_rueck = soll
            self.spieler.setSource(QUrl.fromLocalFile(self.probe if soll else str(self.pfad)))
            self.spieler.setPlaybackRate(self.tempo)
            self.spieler.pause()
        elif self.pfad:
            self._ort(min(self.band.stelle, max(0, self.band.dauer - .05)))

    def _status(self, stand):
        if stand == QMediaPlayer.LoadedMedia and self.pfad:
            self._ort(min(self.band.stelle, max(0, self.band.dauer - .05)))
            if self.will_spielen and self.rueck == self.quelle_rueck:
                self.will_spielen = False
                QTimer.singleShot(0, self.umschalten)       # erst muss das pause() nach dem Laden durch sein

    def _spiegle(self):
        """Dreht die Leiste um: Stücke, Markierung, Stelle und Bildchen."""
        b, d = self.band, self.inf["dauer"]
        von, bis, stelle = b.dauer - b.bis, b.dauer - b.von, b.dauer - b.stelle
        b.teile = [(d - y, d - x) for x, y in reversed(b.teile)]
        b.bilder = {d - t: q for t, q in b.bilder.items()}
        b.von, b.bis, b.stelle = von, bis, stelle
        self.rueck = not self.rueck

    def drehe_um(self):
        self.halt()
        self.k_rueck.setChecked(not self.rueck)
        self.merke()
        self._spiegle()
        self.band.stelle = self.band.von
        self._waehle_quelle()
        if self.rueck:
            self._mach_probe()
        self._zeige_stand()

    def halt(self):
        self.will_spielen = False
        self.takt.stop()
        self.spieler.pause()
        self.k_spiel.setText(T("▶  Смотреть"))

    def _ort(self, t):
        s, self.stueck = 0.0, len(self.band.teile) - 1
        for i, (a, b) in enumerate(self.band.teile):
            if t < s + b - a:
                self.stueck = i
                break
            s += b - a
        self._hin(self.band.quelle(t))

    def _hin(self, q):
        """Stelle anzeigen; solange die Fassung rückwärts fehlt, kommt das Bild aus dem Original."""
        if self.rueck != self.quelle_rueck:
            q = self.inf["dauer"] - q
        self.spieler.setPosition(int(max(0.0, q) * 1000))

    def springe(self, t):
        self.band.stelle = t
        if self.laeuft():
            self.halt()
        if not self.kaputt:
            self._ort(min(t, max(0, self.band.dauer - .05)))
        self._zeige_zeit()

    def _takt(self):
        teile = self.band.teile
        q = self.spieler.position() / 1000
        a, b = teile[self.stueck]
        ende = self.spieler.mediaStatus() == QMediaPlayer.EndOfMedia
        davor = sum(y - x for x, y in teile[:self.stueck])
        t = davor + min(max(q, a), b) - a
        if self.stop_bei is not None and t >= self.stop_bei - .02:
            self.band.stelle = self.stop_bei
            self.halt()
        elif q >= b - .015 or ende:
            if self.stueck + 1 < len(teile):        # über die Lücke springen
                self.stueck += 1
                t = davor + b - a
                self._hin(teile[self.stueck][0])
                if ende:
                    self.spieler.play()
            else:
                t = self.band.dauer
                self.halt()
            self.band.stelle = t
        else:
            self.band.stelle = t
        self._zeige_zeit()

    # --- schneiden ---
    def merke(self):
        self.alt.append((self.band.teile, self.tempo, self.drehung, self.spiegel, self.rueck))

    def behalte(self):
        self._schnitt(nur)

    def entferne(self):
        self._schnitt(ohne)

    def _schnitt(self, wie):
        b = self.band
        if b.alles():
            return
        neu = wie(b.teile, b.von, b.bis)
        if not neu:
            return
        self.merke()
        self.halt()
        stelle = max(0.0, b.von - .5) if wie is ohne else 0.0
        b.stelle = 0.0
        b.lade(neu)
        self.springe(min(stelle, b.dauer))

    def nimm_zurueck(self):
        if not self.alt:
            return
        teile, tempo, drehung, spiegel, rueck = self.alt.pop()
        self.halt()
        self.tempo = tempo
        self._setze_lage(drehung, spiegel)
        self.spieler.setPlaybackRate(tempo)
        if rueck != self.rueck:
            self._spiegle()
            self.k_rueck.setChecked(rueck)
            self._waehle_quelle()
        if teile != self.band.teile:
            self.band.lade(teile)
        self.springe(min(self.band.stelle, self.band.dauer))
        self.wand.update()
        self._zeige_stand()

    def stufe(self, s):
        i = [w for w, _ in TEMPI].index(self.tempo) + s
        if 0 <= i < len(TEMPI):
            self.setze_tempo(TEMPI[i][0])

    def setze_tempo(self, w):
        if w != self.tempo:
            self.merke()
            self.tempo = w
            self.spieler.setPlaybackRate(w)
            self._zeige_stand()

    def drehe(self):
        self.merke()                                # gespiegelt läuft die Drehung andersherum, sichtbar immer nach rechts
        self._setze_lage((self.drehung + (-90 if self.spiegel else 90)) % 360, self.spiegel)
        self._zeige_stand()

    def spiegle_bild(self):
        self.merke()
        self._setze_lage(self.drehung, not self.spiegel)
        self._zeige_stand()

    def _setze_lage(self, drehung, spiegel):
        self.drehung = self.wand.drehung = drehung
        self.spiegel = self.wand.spiegel = spiegel
        self.k_spiegel.setChecked(spiegel)
        self.wand.update()

    def _zeige_zeit(self):
        self.zeit.setText(T("{}  из  {}").format(uhr(self.band.stelle, True), uhr(self.band.dauer, True)))
        self.band.update()

    def _zeige_stand(self):
        b = self.band
        frei = not b.alles()
        self.k_nur.setEnabled(frei)
        self.k_ohne.setEnabled(frei)
        self.k_zurueck.setEnabled(bool(self.alt))
        self.l_tempo.setText(dict(TEMPI)[self.tempo])
        self.k_langsam.setEnabled(self.tempo > TEMPI[0][0])
        self.k_schnell.setEnabled(self.tempo < TEMPI[-1][0])
        neu = b.dauer / self.tempo
        if frei:
            self.hinweis.setText(T("Отмечено: {} – {}. Что сделать с этим куском?").format(uhr(b.von, True), uhr(b.bis, True)))
        elif self.inf and abs(neu - self.inf["dauer"]) > .1:
            self.hinweis.setText(T("Было {}, станет {}. Можно резать дальше или сохранить.").format(uhr(self.inf['dauer']), uhr(neu)))
        else:
            self.hinweis.setText(T("Потяните красные ручки и отметьте кусок видео."))
        self._zeige_zeit()

    def auftrag(self, teile):
        if self.rueck:                              # die Leiste zählt rückwärts, ffmpeg braucht Originalzeiten
            d = self.inf["dauer"]
            teile = [(max(0.0, d - y), d - x) for x, y in reversed(teile)]
        return {"pfad": self.pfad, "inf": self.inf, "teile": teile, "rueck": self.rueck, "tempo": self.tempo, "drehung": self.drehung,
                "spiegel": self.spiegel, "stumm": self.k_stumm.isChecked(), "klein": self.g_klein.checkedId() == 1}

    def ende(self):
        self.nr += 1
        self.halt()
        self.spieler.stop()
        self.spieler.setSource(QUrl())
        self.helfer.shutdown(wait=True, cancel_futures=True)
        if self.probenfaden:
            self.probenfaden.join(10)
        self.ordner.cleanup()


class Mitnehmer(QFrame):
    """Die fertige Datei zum Herausziehen."""

    def __init__(self, eltern):
        super().__init__(eltern)
        self.setObjectName("karte")
        self.pfad = None
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip(T("Файл можно перетащить мышкой в другую папку или в письмо"))

    def paintEvent(self, e):
        super().paintEvent(e)
        if not self.pfad:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        h = self.height()
        male_film(p, QRectF(18, h * .16, h * .95, h * .68))
        f = QFont(self.font())
        f.setPixelSize(max(14, int(h * .25)))
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor("#2B2140"))
        r = QRectF(34 + h * .95, h * .12, self.width() - h * .95 - 50, h * .4)
        p.drawText(r, Qt.AlignLeft | Qt.AlignVCenter,
                   p.fontMetrics().elidedText(self.pfad.name, Qt.ElideMiddle, int(r.width())))
        f.setBold(False)
        f.setPixelSize(max(12, int(h * .21)))
        p.setFont(f)
        p.drawText(r.translated(0, h * .36), Qt.AlignLeft | Qt.AlignVCenter, T("Можно перетащить мышкой куда угодно"))

    def mouseMoveEvent(self, e):
        if self.pfad and e.buttons() & Qt.LeftButton:
            d, m = QDrag(self), QMimeData()
            m.setUrls([QUrl.fromLocalFile(str(self.pfad))])
            d.setMimeData(m)
            d.exec(Qt.CopyAction)


class Zauberseite(Buehne):
    zurueck = Signal()
    heim = Signal()

    def __init__(self):
        super().__init__()
        self.stand, self.post, self.stopp = "ruht", queue.Queue(), threading.Event()
        self.faden = self.pfad = self.arbeit = None
        self.echt = self.zeigt = 0.0
        self.k_stopp = knopf(T("Остановить"), self.halt_an, "nacht")
        self.k_schau = knopf(T("▶ Смотреть видео"), lambda: self.oeffne(self.pfad), "gold")
        self.k_laden = knopf(T("Скачать"), self.lade_herunter, "nacht", T("Сохранить копию в другое место"))
        self.k_ordner = knopf(T("Открыть папку"), lambda: self.oeffne(self.pfad.parent), "nacht")
        self.k_mehr = knopf(T("Изменить"), self.zurueck.emit, "nacht")
        self.k_heim = knopf(T("Другое видео"), self.heim.emit, "nacht")
        self.karte = Mitnehmer(self)
        self.text = schild("", "hell")
        self.text.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.alle = [self.k_stopp, self.k_schau, self.k_laden, self.k_ordner, self.k_mehr, self.k_heim]
        for w in (*self.alle, self.text):
            w.setParent(self)

    @staticmethod
    def oeffne(pfad):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(pfad)))

    def ordne(self):
        self.setze_auf(self.text, 56, 190, 500, 190)
        self.setze_auf(self.k_stopp, 56, 500, 220, 58)
        self.setze_auf(self.karte, 56, 392, 500, 84)
        self.setze_auf(self.k_schau, 56, 494, 500, 74)
        self.setze_auf(self.k_laden, 56, 582, 244, 56)
        self.setze_auf(self.k_ordner, 312, 582, 244, 56)
        self.setze_auf(self.k_mehr, 56, 650, 244, 56)
        self.setze_auf(self.k_heim, 312, 650, 244, 56)

    def zustand(self, stand):
        self.stand, self.zaubert = stand, stand == "zaubert"
        sicht = {"zaubert": [self.k_stopp], "fertig": self.alle[1:], "fehler": [self.k_mehr, self.k_heim]}.get(stand, [])
        for k in self.alle:
            k.setVisible(k in sicht)
        self.karte.setVisible(stand == "fertig")
        self.ordne()
        self.update()

    def beginne(self, a, bilder):
        self.stopp, self.post, self.arbeit = threading.Event(), queue.Queue(), None
        self.echt = self.zeigt = self.jubel = 0.0
        self.anfang, self.pfad, self.stuecke = time.monotonic(), None, []
        self.bilder = [q.scaledToHeight(100, Qt.SmoothTransformation) for q in bilder[::3]]
        self.vorher = a["inf"]["dauer"]
        self.nachher = sum(y - x for x, y in a["teile"]) / a["tempo"]
        self.text.setText(T("Волшебник режет ваше видео…"))
        self.zustand("zaubert")
        ordner = Path(QStandardPaths.writableLocation(QStandardPaths.MoviesLocation) or Path.home()) / NAME
        post, stopp = self.post, self.stopp

        def melde(anteil):
            if stopp.is_set():
                raise werk.Abbruch
            if anteil is not None:
                post.put(("stand", anteil))

        def arbeite():                              # Hintergrund: fasst das Fenster nie an
            try:
                ziel = werk.freier_name(ordner, a["pfad"].stem + (T(" (задом наперёд)") if a["rueck"] else T(" (новое)")))
                post.put(("fertig", werk.speichere(a["pfad"], a["inf"], a["teile"], ziel, melde, tempo=a["tempo"],
                                                   stumm=a["stumm"], rueck=a["rueck"], drehung=a["drehung"],
                                                   spiegel=a["spiegel"], klein=a["klein"])))
            except werk.Abbruch:
                post.put(("abbruch", None))
            except Exception as e:
                traceback.print_exc()
                post.put(("fehler", str(e) if isinstance(e, RuntimeError) else T("Не получилось сохранить видео.")))
        self.faden = threading.Thread(target=arbeite, daemon=True)
        self.faden.start()

    def halt_an(self):
        self.stopp.set()
        self.text.setText(T("Останавливаю…"))

    def ende(self):
        self.stopp.set()
        if self.faden:
            self.faden.join(10)

    def _takt(self):
        while not self.post.empty():
            art, w = self.post.get()
            if art == "stand":
                self.echt = max(self.echt, w)
            else:
                self.arbeit = (art, w)
        if self.stand == "zaubert":
            seit = time.monotonic() - self.anfang
            fertig = self.arbeit and self.arbeit[0] == "fertig"
            self.zeigt = min(1.0 if fertig else self.echt * .99, seit / MIN_SEKUNDEN)
            if self.echt > .03 and seit > 6 and not self.stopp.is_set():
                rest = seit / self.echt * (1 - self.echt)
                self.text.setText(T("Волшебник режет ваше видео…\n") + (
                    T("Осталось примерно {} мин.").format(round(rest / 60)) if rest > 90 else
                    T("Осталось около минуты.") if rest > 35 else T("Почти готово.")))
            if self.arbeit:
                art, w = self.arbeit
                if art == "abbruch":
                    self.zustand("ruht")
                    self.zurueck.emit()
                elif art == "fehler":
                    self.text.setText(w)
                    self.zustand("fehler")
                elif seit >= MIN_SEKUNDEN:
                    self.pfad = self.karte.pfad = Path(w)
                    mb = self.pfad.stat().st_size / 1e6
                    mb = komma(f"{max(.1, mb):.1f}")
                    self.text.setText(T("Было {}, стало {}. Размер файла: {} МБ.\nВидео лежит в папке «{}». Старое видео осталось как было.").format(uhr(self.vorher), uhr(self.nachher), mb, NAME))
                    self.zustand("fertig")
                    self.jubel = 5.0
        super()._takt()

    def male_text(self, p):
        kopf = {"zaubert": T("Чик-чик!"), "fertig": T("Готово!"), "fehler": T("Не получилось")}.get(self.stand, "")
        schreibe(p, kopf, 54, 140, 70)
        if self.stand == "zaubert":
            p.setPen(QPen(GOLD, 3))
            p.setBrush(NACHT)
            p.drawRoundedRect(QRectF(56, 408, 490, 48), 24, 24)
            b = 478 * self.zeigt
            if b > 1:
                weg, innen = QPainterPath(), QPainterPath()
                weg.addRoundedRect(QRectF(62, 414, 478, 36), 18, 18)
                innen.addRect(QRectF(62, 414, b, 36))
                p.fillPath(weg.intersected(innen), GOLD)
            schreibe(p, f"{int(self.zeigt * 100)} %", 464 if self.zeigt < 1 else 452, 396, 34, titel=False)

    def lade_herunter(self):
        ziel, _ = QFileDialog.getSaveFileName(self, T("Куда сохранить"), str(Path.home() / self.pfad.name), T("Видео (*.mp4)"))
        if not ziel or Path(ziel) == self.pfad:
            return
        ziel = Path(ziel if ziel.lower().endswith(".mp4") else ziel + ".mp4")
        try:
            shutil.copyfile(self.pfad, ziel)
            frage(self, T("Сохранено: {}").format(ziel.name), T("Хорошо"), None)
        except OSError:
            frage(self, T("Сюда сохранить не получилось. Выберите другую папку."), T("Понятно"), None)


class Haupt(QStackedWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(NAME)
        self.setMinimumSize(1130, 680)
        self.resize(1280, 800)
        self.setAcceptDrops(True)
        self.start, self.schnitt, self.zauber = Startseite(), Schnittseite(), Zauberseite()
        for s in (self.start, self.schnitt, self.zauber):
            self.addWidget(s)
        self.start.waehlen.connect(self.waehle)
        self.schnitt.zurueck.connect(self.heim)
        self.schnitt.fertig.connect(self.zaubere)
        self.zauber.zurueck.connect(lambda: self.setCurrentWidget(self.schnitt))
        self.zauber.heim.connect(lambda: self.setCurrentWidget(self.start))
        QShortcut(QKeySequence(QKeySequence.Paste), self, activated=self.einfuegen)
        QShortcut(QKeySequence(QKeySequence.Undo), self.schnitt, activated=self.schnitt.nimm_zurueck)
        for taste, s in ((Qt.Key_Left, -1), (Qt.Key_Right, 1)):
            QShortcut(QKeySequence(taste), self.schnitt, activated=lambda s=s: self.schnitt.springe(
                min(self.schnitt.band.dauer, max(0.0, self.schnitt.band.stelle + s))))

    def heim(self):
        self.schnitt.halt()
        if self.schnitt.alt and not frage(self, T("Уйти без сохранения? Старое видео останется как было."), T("Уйти"), T("Остаться")):
            return
        self.setCurrentWidget(self.start)

    def waehle(self):
        orte = QStandardPaths.standardLocations(QStandardPaths.MoviesLocation) or [str(Path.home())]
        endungen = " ".join(f"*{e} *{e.upper()}" for e in sorted(werk.VIDEO))
        pfad, _ = QFileDialog.getOpenFileName(self, T("Выберите видео"), orte[0], T("Видео ({});;Все файлы (*)").format(endungen))
        if pfad:
            self.oeffne(Path(pfad))

    def oeffne(self, pfad):
        if self.zauber.stand == "zaubert":
            return
        if self.currentWidget() is self.schnitt and self.schnitt.alt and not frage(
                self, T("Открыть другое видео? Это ещё не сохранено."), T("Открыть"), T("Остаться")):
            return
        try:
            inf = werk.info(pfad)
        except RuntimeError as e:
            frage(self, str(e), T("Понятно"), None)
            return
        self.setCurrentWidget(self.schnitt)
        self.schnitt.lade(pfad, inf)

    def zaubere(self):
        s = self.schnitt
        s.halt()
        teile = s.band.teile
        if not s.band.alles():                      # markiert, aber noch nicht entschieden
            w = frage(self, T("Вы отметили кусок видео. Что сохранить?"), T("Только этот кусок"), T("Всё видео"))
            if w is None:
                return
            if w:
                teile = nur(teile, s.band.von, s.band.bis)
        self.setCurrentWidget(self.zauber)
        self.zauber.beginne(s.auftrag(teile), [s.band.bilder[k] for k in sorted(s.band.bilder)])

    def einfuegen(self):
        pf = videos_aus(QApplication.clipboard().mimeData())
        if pf:
            self.oeffne(pf[0])
        elif self.currentWidget() is not self.zauber:
            frage(self, T("Скопированного видео нет. Скопируйте видео и нажмите Ctrl+V ещё раз."), T("Понятно"), None)

    def dragEnterEvent(self, e):
        if videos_aus(e.mimeData()) and self.zauber.stand != "zaubert":
            e.acceptProposedAction()

    def dropEvent(self, e):
        pf = videos_aus(e.mimeData())
        e.acceptProposedAction()
        QTimer.singleShot(0, lambda: self.oeffne(pf[0]))

    def closeEvent(self, e):
        if self.zauber.stand == "zaubert" and not frage(self, T("Видео ещё не готово. Всё равно закрыть?"), T("Закрыть"), T("Подождать")):
            e.ignore()
            return
        self.zauber.ende()
        self.schnitt.ende()
        e.accept()


def starte(argumente=()):
    global TITEL
    if sys.platform == "win32":                     # eigenes Symbol in der Taskleiste
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Volshebnik.Schere")
    app = QApplication.instance() or QApplication([])
    app.setApplicationName("Volshebnye-Nozhnitsy")
    app.setApplicationDisplayName(NAME)
    app.setWindowIcon(QIcon(str(HIER / "symbol.png")))
    sprache.richte_ein(app)
    TITEL = QFontDatabase.applicationFontFamilies(QFontDatabase.addApplicationFont(str(HIER / "daten/titel.ttf")))[0]
    app.setStyleSheet(STIL % TITEL)
    f = Haupt()
    pf = [Path(a) for a in argumente if os.path.isfile(a)]
    if pf:
        QTimer.singleShot(300, lambda: f.oeffne(pf[0]))
    return app, f


if __name__ == "__main__":
    app, fenster = starte(sys.argv[1:])
    fenster.showMaximized()
    sys.exit(app.exec())
