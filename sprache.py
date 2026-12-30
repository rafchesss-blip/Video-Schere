"""Sprache der Oberfläche (Deutsch, Englisch, Russisch).

T(text) übersetzt: Der russische Text ist der Schlüssel, TEXTE liefert dazu (deutsch, englisch).
Gespeicherte Namen (Stile, Übergänge ...) bleiben russisch und werden erst beim Anzeigen übersetzt.
Ein Zusatz nach | trennt gleiche Texte mit verschiedener Bedeutung und wird nie gezeigt.
Standard ist die Systemsprache, sonst Englisch; eine Wahl im Programm wird gemerkt und gilt nach dem Neustart.
"""
import os
import sys

PROGRAMM = "Schere"
NAMEN = {"de": "Deutsch", "en": "English", "ru": "Русский"}


def _einstellung():
    from PySide6.QtCore import QSettings
    return QSettings("Volshebnik", PROGRAMM)


def _ermittle():
    try:
        from PySide6.QtCore import QLocale
        wunsch = [_einstellung().value("sprache"), *QLocale.system().uiLanguages()]
    except ImportError:                             # im Terminal geht es auch ohne Qt
        wunsch = [os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG")]
    return next((w[:2] for w in wunsch if w and w[:2] in NAMEN), "en")


SPRACHE = _ermittle()


def T(text):
    if SPRACHE != "ru" and text in TEXTE:
        return TEXTE[text][SPRACHE == "en"]
    return text.split("|")[0]


def komma(zahl):
    """Dezimalkomma, im Englischen Punkt."""
    return zahl if SPRACHE == "en" else zahl.replace(".", ",")


def richte_ein(app):
    """Eigene Texte von Qt (Dateifenster, Kontextmenüs) in derselben Sprache."""
    from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator
    QLocale.setDefault(QLocale({"de": QLocale.German, "en": QLocale.English, "ru": QLocale.Russian}[SPRACHE]))
    ueb = QTranslator(app)
    if ueb.load("qtbase_" + SPRACHE, QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        app.installTranslator(ueb)


def waehle(sprache, fenster):
    """Merkt die Sprache und startet das Programm neu, so ist wirklich alles übersetzt."""
    from PySide6.QtCore import QProcess
    e = _einstellung()
    e.setValue("sprache", sprache)
    e.sync()
    if fenster.close():
        QProcess.startDetached(sys.executable, sys.orig_argv[1:len(sys.orig_argv) - len(sys.argv) + 1])


def sprachwahl(eltern):
    """Drei kleine Knöpfe für die Startseite."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget
    w = QWidget(eltern)
    r = QHBoxLayout(w)
    r.setContentsMargins(0, 0, 0, 0)
    r.setSpacing(6)
    for kurz, name in NAMEN.items():
        k = QPushButton(name)
        k.setCursor(Qt.PointingHandCursor)
        k.setCheckable(True)
        k.setChecked(kurz == SPRACHE)
        k.setStyleSheet("QPushButton { background: #101A52; color: #FFF3D6; border: 2px solid #8FB9DE; border-radius: 14px;"
                        " padding: 4px 12px; font-size: 16px; } QPushButton:hover, QPushButton:focus { border-color: #F5C451; }"
                        "QPushButton:checked { background: #F5C451; color: #5E1010; border-color: #F5C451; }")
        k.clicked.connect(lambda _=0, k=k, kurz=kurz: k.setChecked(True) if kurz == SPRACHE else waehle(kurz, eltern.window()))
        r.addWidget(k)
    w.adjustSize()
    return w


TEXTE = {
    "Волшебные ножницы": ("Video-Schere", "Video Scissors"),
    "Волшебные": ("Video-", "Video"),
    "ножницы": ("Schere", "Scissors"),
    # --- Startseite ---
    "Выбрать видео": ("Video auswählen", "Choose a video"),
    "Здесь можно укоротить видео: убрать лишнее в начале, в конце или в середине. А ещё ускорить, замедлить или пустить задом наперёд.\n\nНажмите на кнопку или просто перетащите видео сюда.": (
        "Hier kannst du ein Video kürzen: am Anfang, am Ende oder in der Mitte. Du kannst es auch schneller, langsamer oder rückwärts laufen lassen.\n\nKlicke auf den Knopf oder ziehe ein Video hierher.",
        "Here you can shorten a video: at the start, at the end or in the middle. You can also speed it up, slow it down or play it backwards.\n\nClick the button or simply drag a video here."),
    "Выберите видео": ("Video auswählen", "Choose a video"),
    "Видео ({});;Все файлы (*)": ("Videos ({});;Alle Dateien (*)", "Videos ({});;All files (*)"),
    # --- Schneiden ---
    "↶ Отменить": ("↶ Rückgängig", "↶ Undo"),
    "Вернуть как было (Ctrl+Z)": ("Zurück zum vorigen Stand (Strg+Z)", "Go back one step (Ctrl+Z)"),
    "Сохранить видео": ("Video speichern", "Save video"),
    "◀ Назад": ("◀ Zurück", "◀ Back"),
    "▶  Смотреть": ("▶  Abspielen", "▶  Play"),
    "❚❚  Пауза": ("❚❚  Pause", "❚❚  Pause"),
    "Начало здесь": ("Anfang hier", "Start here"),
    "Конец здесь": ("Ende hier", "End here"),
    "Поставить левую красную ручку туда, где сейчас видео": (
        "Setzt den linken roten Griff an die aktuelle Stelle", "Puts the left red handle at the current position"),
    "Поставить правую красную ручку туда, где сейчас видео": (
        "Setzt den rechten roten Griff an die aktuelle Stelle", "Puts the right red handle at the current position"),
    "Оставить только это": ("Nur das behalten", "Keep only this"),
    "Всё остальное будет убрано": ("Alles andere wird entfernt", "Everything else is removed"),
    "✂ Вырезать это": ("✂ Das herausschneiden", "✂ Cut this out"),
    "Отмеченный кусок исчезнет": ("Das markierte Stück verschwindet", "The marked piece disappears"),
    "Скорость": ("Tempo", "Speed"),
    "В 4 раза медленнее": ("4-mal langsamer", "4 times slower"),
    "В 2 раза медленнее": ("2-mal langsamer", "2 times slower"),
    "Чуть медленнее": ("Etwas langsamer", "A little slower"),
    "Обычная": ("Normal", "Normal"),
    "Чуть быстрее": ("Etwas schneller", "A little faster"),
    "В 2 раза быстрее": ("2-mal schneller", "2 times faster"),
    "В 3 раза быстрее": ("3-mal schneller", "3 times faster"),
    "В 4 раза быстрее": ("4-mal schneller", "4 times faster"),
    "Медленнее": ("Langsamer", "Slower"),
    "Быстрее": ("Schneller", "Faster"),
    "Видео": ("Video", "Video"),
    "Без звука": ("Ohne Ton", "No sound"),
    "⇄ Отразить": ("⇄ Spiegeln", "⇄ Mirror"),
    "Как в зеркале: левая и правая стороны поменяются": (
        "Wie im Spiegel: links und rechts tauschen", "Like in a mirror: left and right swap"),
    "↻ Повернуть": ("↻ Drehen", "↻ Rotate"),
    "Задом наперёд": ("Rückwärts", "Backwards"),
    "Видео пойдёт от конца к началу": ("Das Video läuft vom Ende zum Anfang", "The video plays from end to start"),
    "Размер файла": ("Dateigröße", "File size"),
    "Как было": ("Wie bisher", "As before"),
    "Лучшее качество": ("Beste Qualität", "Best quality"),
    "Поменьше": ("Kleiner", "Smaller"),
    "Маленький файл, удобно отправлять": ("Kleine Datei, gut zum Verschicken", "Small file, easy to send"),
    "Открываю видео…": ("Video wird geöffnet …", "Opening the video…"),
    "Показать это видео не получается, но разрезать его можно.": (
        "Dieses Video lässt sich nicht anzeigen, aber schneiden.", "This video cannot be shown, but it can be cut."),
    "Готовлю…": ("Moment …", "Preparing…"),
    "Готовлю {} %": ("Moment {} %", "Wait… {} %"),
    "Показать задом наперёд не получилось, но сохранить можно.": (
        "Die Vorschau rückwärts hat nicht geklappt, speichern geht trotzdem.",
        "The backwards preview did not work, but you can still save."),
    "{}  из  {}": ("{}  von  {}", "{}  of  {}"),
    "Отмечено: {} – {}. Что сделать с этим куском?": (
        "Markiert: {} – {}. Was soll mit diesem Stück passieren?", "Marked: {} – {}. What should happen to this piece?"),
    "Было {}, станет {}. Можно резать дальше или сохранить.": (
        "Vorher {}, jetzt {}. Du kannst weiter schneiden oder speichern.", "It was {}, now it is {}. Keep cutting or save it."),
    "Потяните красные ручки и отметьте кусок видео.": (
        "Ziehe an den roten Griffen und markiere ein Stück vom Video.", "Drag the red handles to mark a piece of the video."),
    # --- Speichern ---
    "Чик-чик!": ("Schnipp!", "Snip!"),
    "Готово!": ("Fertig!", "Done!"),
    "Не получилось": ("Fehlgeschlagen", "It failed"),
    "Файл можно перетащить мышкой в другую папку или в письмо": (
        "Du kannst die Datei mit der Maus in einen anderen Ordner oder in eine E-Mail ziehen",
        "You can drag the file into another folder or an email"),
    "Можно перетащить мышкой куда угодно": ("Mit der Maus herausziehen", "Drag it anywhere you like"),
    "Остановить": ("Anhalten", "Stop"),
    "▶ Смотреть видео": ("▶ Video ansehen", "▶ Watch the video"),
    "Скачать": ("Kopie speichern", "Save a copy"),
    "Сохранить копию в другое место": ("Eine Kopie an einem anderen Ort speichern", "Save a copy in another place"),
    "Открыть папку": ("Ordner öffnen", "Open folder"),
    "Изменить": ("Ändern", "Change"),
    "Другое видео": ("Anderes Video", "Another video"),
    "Волшебник режет ваше видео…": ("Der Zauberer schneidet dein Video …", "The wizard is cutting your video…"),
    "Волшебник режет ваше видео…\n": ("Der Zauberer schneidet dein Video …\n", "The wizard is cutting your video…\n"),
    " (задом наперёд)": (" (rückwärts)", " (backwards)"),
    " (новое)": (" (neu)", " (new)"),
    "Не получилось сохранить видео.": ("Das Video ließ sich nicht speichern.", "The video could not be saved."),
    "Останавливаю…": ("Wird angehalten …", "Stopping…"),
    "Осталось примерно {} мин.": ("Noch etwa {} Min.", "About {} min left."),
    "Осталось около минуты.": ("Noch etwa eine Minute.", "About a minute left."),
    "Почти готово.": ("Gleich fertig.", "Almost done."),
    "Было {}, стало {}. Размер файла: {} МБ.\nВидео лежит в папке «{}». Старое видео осталось как было.": (
        "Vorher {}, jetzt {}. Dateigröße: {} MB.\nDas Video liegt im Ordner „{}“. Das alte Video ist unverändert.",
        "It was {}, now it is {}. File size: {} MB.\nThe video is in the folder “{}”. The old video is unchanged."),
    "Куда сохранить": ("Wohin speichern?", "Where to save"),
    "Видео (*.mp4)": ("Video (*.mp4)", "Video (*.mp4)"),
    "Сохранено: {}": ("Gespeichert: {}", "Saved: {}"),
    "Сюда сохранить не получилось. Выберите другую папку.": (
        "Hier ließ es sich nicht speichern. Wähle einen anderen Ordner.", "It could not be saved here. Choose another folder."),
    # --- Fragen ---
    "Да": ("Ja", "Yes"),
    "Нет": ("Nein", "No"),
    "Хорошо": ("Gut", "OK"),
    "Понятно": ("Verstanden", "Got it"),
    "Уйти без сохранения? Старое видео останется как было.": (
        "Ohne Speichern zurück? Das alte Video bleibt unverändert.", "Leave without saving? The old video stays as it was."),
    "Уйти": ("Zurück", "Leave"),
    "Остаться": ("Hier bleiben", "Stay"),
    "Открыть другое видео? Это ещё не сохранено.": (
        "Anderes Video öffnen? Dieses ist noch nicht gespeichert.", "Open another video? This one is not saved yet."),
    "Открыть": ("Öffnen", "Open"),
    "Вы отметили кусок видео. Что сохранить?": (
        "Du hast ein Stück markiert. Was soll gespeichert werden?", "You marked a piece of the video. What should be saved?"),
    "Только этот кусок": ("Nur dieses Stück", "Only this piece"),
    "Всё видео": ("Das ganze Video", "The whole video"),
    "Скопированного видео нет. Скопируйте видео и нажмите Ctrl+V ещё раз.": (
        "Es ist kein Video kopiert. Kopiere ein Video und drücke noch einmal Strg+V.",
        "No video has been copied. Copy a video and press Ctrl+V again."),
    "Видео ещё не готово. Всё равно закрыть?": (
        "Das Video ist noch nicht fertig. Trotzdem schließen?", "The video is not finished yet. Close anyway?"),
    "Закрыть": ("Schließen", "Close"),
    "Подождать": ("Warten", "Wait"),
    # --- Fehler ---
    "Не получилось открыть это видео. Попробуйте другое.": (
        "Dieses Video ließ sich nicht öffnen. Versuche ein anderes.", "This video could not be opened. Try another one."),
    "Это видео слишком короткое, резать нечего.": (
        "Dieses Video ist zu kurz, da gibt es nichts zu schneiden.", "This video is too short, there is nothing to cut."),
    "На диске не хватает места.": ("Auf dem Datenträger ist nicht genug Platz.", "There is not enough space on the disk."),
    "Программа не запустилась.\n\n": ("Das Programm ist nicht gestartet.\n\n", "The program did not start.\n\n"),
}
