"""Die Arbeit mit ffmpeg: Video ansehen, kleine Bilder holen, gekürzt speichern."""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg

from sprache import T

VIDEO = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".mpg", ".mpeg", ".3gp", ".wmv", ".mts", ".m2ts",
         ".vob", ".flv", ".ts"}
OHNE_FENSTER = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Abbruch(Exception):
    pass


def ffmpeg():
    return imageio_ffmpeg.get_ffmpeg_exe()


def info(pfad, kuerzest=0.5):
    """dauer, fps, ton, masse; RuntimeError, wenn es kein lesbares Video ist oder kürzer als kuerzest."""
    aus = subprocess.run([ffmpeg(), "-hide_banner", "-nostdin", "-i", str(pfad)], capture_output=True, text=True,
                         encoding="utf-8", errors="replace", creationflags=OHNE_FENSTER).stderr
    d = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", aus)
    bild = [z for z in aus.splitlines() if " Video: " in z and "attached pic" not in z]
    if not d or not bild:
        raise RuntimeError(T("Не получилось открыть это видео. Попробуйте другое."))
    dauer = int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3])
    if dauer < kuerzest:
        raise RuntimeError(T("Это видео слишком короткое, резать нечего."))
    f = re.search(r"([\d.]+) fps", bild[0])
    fps = float(f[1]) if f else 30.0
    m = re.search(r"(\d{2,5})x(\d{2,5})", bild[0].split(" Video: ")[1])
    return {"dauer": dauer, "fps": min(60.0, fps) if fps >= 5 else 30.0, "ton": " Audio: " in aus,
            "masse": (int(m[1]), int(m[2])) if m else (1920, 1080)}


def bildchen(pfad, zeit, hoehe=120):
    """Ein kleines Bild als JPEG-Bytes (leer, wenn es nicht klappt)."""
    return subprocess.run([ffmpeg(), "-loglevel", "error", "-nostdin", "-threads", "1", "-ss", f"{zeit:.3f}", "-i", str(pfad),
                           "-frames:v", "1", "-vf", f"scale=-2:{hoehe}", "-f", "image2pipe", "-c:v", "mjpeg",
                           "-pix_fmt", "yuvj420p", "-"], capture_output=True, creationflags=OHNE_FENSTER).stdout


def freier_name(ordner, stamm):
    ordner.mkdir(parents=True, exist_ok=True)
    n, ziel = 2, ordner / f"{stamm}.mp4"
    while ziel.exists():
        ziel, n = ordner / f"{stamm} {n}.mp4", n + 1
    return ziel


def tonkette(tempo):
    """atempo kann je Schritt nur 0,5 bis 2."""
    teile = []
    while tempo > 2:
        teile.append("atempo=2")
        tempo /= 2
    while tempo < .5:
        teile.append("atempo=0.5")
        tempo /= .5
    return ",".join(teile + [f"atempo={tempo}"])


def befehl(pfad, inf, teile, ziel, tempo=1.0, stumm=False, drehung=0, spiegel=False, klein=False, zwischen=None):
    """spiegel: links und rechts tauschen, nach dem Drehen. zwischen: 'fein' oder 'probe' = Zwischenfassung fürs Umdrehen (Ton unverdichtet, damit nichts knackt)."""
    b = [ffmpeg(), "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
    for a, e in teile:                              # jedes Stück eigener Eingang: schnell und bildgenau
        b += ["-ss", f"{a:.3f}", "-t", f"{e - a:.3f}", "-i", str(pfad)]
    ton = inf["ton"] and not stumm
    kette, namen = [], ""
    for i in range(len(teile)):
        kette.append(f"[{i}:v:0]setpts=PTS-STARTPTS[v{i}]")
        namen += f"[v{i}]"
        if ton:
            kette.append(f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a{i}]")
            namen += f"[a{i}]"
    kette.append(f"{namen}concat=n={len(teile)}:v=1:a={int(ton)}[v]" + ("[a]" if ton else ""))
    grenze = 640 if zwischen == "probe" else 1280 if klein else 99999
    faktor = f"min(1\\,{grenze}/max(iw\\,ih))"
    drehen = {90: "transpose=1,", 180: "hflip,vflip,", 270: "transpose=2,"}.get(drehung % 360, "") + ("hflip," if spiegel else "")
    kette.append(f"[v]setpts=PTS/{tempo},fps={min(30.0, inf['fps']) if klein else inf['fps']},{drehen}"
                 f"scale=w=trunc(iw*{faktor}/2)*2:h=trunc(ih*{faktor}/2)*2,setsar=1,format=yuv420p[vz]")
    if ton:
        kette.append(f"[a]{tonkette(tempo)}[az]")
    b += ["-filter_complex", ";".join(kette), "-map", "[vz]"]
    if zwischen:
        return b + (["-map", "[az]", "-c:a", "pcm_s16le"] if ton else []) + [
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26" if zwischen == "probe" else "12", "-g", "15",
            "-progress", "pipe:1", "-f", "matroska", str(ziel)]
    if ton:
        b += ["-map", "[az]", "-c:a", "aac", "-b:a", "128k" if klein else "192k"]
    return b + ["-c:v", "libx264", "-preset", "veryfast", "-crf", "27" if klein else "19", "-map_metadata", "-1",
                "-movflags", "+faststart", "-progress", "pipe:1", "-f", "mp4", str(ziel)]


def lauf(bef, melde, laenge, von=0.0, bis=1.0):
    """Führt ffmpeg aus; melde(anteil) wird zwischen von und bis aufgerufen und darf Abbruch werfen."""
    with tempfile.TemporaryFile() as fehler:
        p = subprocess.Popen(bef, stdout=subprocess.PIPE, stderr=fehler, text=True, creationflags=OHNE_FENSTER)
        try:
            for z in p.stdout:
                t = re.match(r"out_time_us=(\d+)", z)
                melde(von + (bis - von) * min(1.0, int(t[1]) / 1e6 / laenge) if t else None)
            if p.wait():
                fehler.seek(0)
                text = fehler.read().decode("utf-8", "replace")
                print(text)
                raise RuntimeError(T("На диске не хватает места.") if "No space" in text or "quota" in text else
                                   T("Не получилось сохранить видео."))
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            p.stdout.close()


def dreh_um(quelle, inf, ziel, ordner, melde, von, klein, probe):
    """Dreht die Zwischenfassung in kleinen Stücken um: so reicht der Speicher auch bei langen Videos."""
    i = info(quelle, 0)                             # auch ein winziges Stück darf rückwärts
    b, h = i["masse"]
    bilder = max(12, min(240, int(5e8 / (b * h * 1.5))))
    stueck = bilder / i["fps"]
    n = max(1, int(-(-(i["dauer"] - .5 / i["fps"]) // stueck)))
    namen = []
    for k in range(n - 1, -1, -1):
        name = f"stueck{k}.mkv"
        # Ein halbes Bild früher ansetzen, damit an den Nähten nichts doppelt oder verloren ist
        ton = ["-af", "asetpts=PTS-STARTPTS,areverse,asetpts=PTS-STARTPTS", "-c:a", "pcm_s16le"] if i["ton"] else []
        bef = [ffmpeg(), "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
               # -t muss VOR -i stehen: sonst lädt reverse den ganzen Rest des Videos in den Speicher
               "-ss", f"{max(0, k * stueck - .5 / i['fps']):.6f}",
               "-t", f"{stueck - (0 if k else .5 / i['fps']):.6f}", "-i", str(quelle), "-vf", "setpts=PTS-STARTPTS,reverse,setpts=N/FRAME_RATE/TB", *ton,
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "ultrafast" if probe else "veryfast",
               "-crf", "28" if probe else "27" if klein else "19", "-f", "matroska", str(ordner / name)]
        lauf(bef, melde, 1)
        namen.append(f"file '{name}'")
        melde(von + (.97 - von) * len(namen) / n)
    (ordner / "liste.txt").write_text("\n".join(namen), encoding="utf-8")
    lauf([ffmpeg(), "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-f", "concat", "-i",
          str(ordner / "liste.txt"), "-c:v", "copy", "-c:a", "aac", "-b:a", "128k" if klein else "192k",
          "-map_metadata", "-1", "-movflags", "+faststart", "-f", "mp4", str(ziel)], melde, 1)


def speichere(pfad, inf, teile, ziel, melde, rueck=False, probe=False, **wie):
    """melde(anteil) darf Abbruch werfen. Erst wenn alles fertig ist, bekommt die Datei ihren Namen."""
    halb = ziel.with_name(ziel.stem + ".teil")
    laenge = sum(e - a for a, e in teile) / wie.get("tempo", 1.0)
    ordner = None
    try:
        if rueck:
            ordner = Path(tempfile.mkdtemp(prefix="umdrehen", dir=ziel.parent))
            zwischen = ordner / "vorwaerts.mkv"
            lauf(befehl(pfad, inf, teile, zwischen, zwischen="probe" if probe else "fein", **wie), melde, laenge, 0, .45)
            dreh_um(zwischen, inf, halb, ordner, melde, .45, wie.get("klein", False), probe)
        else:
            lauf(befehl(pfad, inf, teile, halb, **wie), melde, laenge)
        os.replace(halb, ziel)
    finally:
        halb.unlink(missing_ok=True)
        if ordner:
            shutil.rmtree(ordner, ignore_errors=True)
    return ziel
