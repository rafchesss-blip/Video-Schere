#!/usr/bin/env bash
# Baut die Windows-Version (läuft unter Linux).
# Aufruf: bauen.sh DOWNLOADS ZIEL
#   DOWNLOADS enthält py/embed.zip (python.org, 3.13 embed-amd64) und wheels/*.whl (pip download --platform win_amd64:
#   imageio-ffmpeg PySide6-Essentials PySide6-Addons)
# ZIG zeigt auf den Compiler, z. B. "python -m ziglang" (pip install ziglang)
set -euo pipefail
HIER="$(dirname "$(readlink -f "$0")")"
DL="$(readlink -f "$1")"; ZIEL="$2"
[ -e "$ZIEL" ] && { echo "$ZIEL gibt es schon"; exit 1; }
P="$ZIEL/programm"; L="$P/Lib"; mkdir -p "$L"
ROH="$(mktemp -d)"; trap 'rm -rf "$ROH"' EXIT
unzip -q "$DL/py/embed.zip" -d "$P"
for w in "$DL"/wheels/{imageio_ffmpeg,pyside6_essentials,pyside6_addons,shiboken6}-*.whl; do unzip -qo "$w" -d "$ROH"; done
printf 'python313.zip\n.\nLib\n' > "$P/python313._pth"

cp -r "$ROH/imageio_ffmpeg" "$L/"
find "$L" -depth \( -name tests -o -name '__pycache__' \) -type d -exec rm -rf {} \;
find "$L" -name '*.pyi' -delete

mkdir "$L/shiboken6" "$L/PySide6"
cp "$ROH"/shiboken6/*.{py,pyd,dll} "$L/shiboken6/"
Q="$ROH/PySide6"; Z="$L/PySide6"
cp -r "$Q/support" "$Z/"
cp "$Q"/*.py "$Q"/Qt{Core,Gui,Widgets,Network,Multimedia}.pyd "$Q"/pyside6.abi3.dll "$Q"/Qt6{Core,Gui,Widgets,Network,Multimedia}.dll "$Z/"
cp "$Q"/{avcodec,avformat,avutil,swresample,swscale}-*.dll "$Q"/{msvcp,vcruntime,concrt}140*.dll "$Z/"
cp "$Q"/msvcp140*.dll "$P/"                          # vcruntime bringt Python mit
mkdir -p "$Z"/plugins/{platforms,imageformats} "$Z/translations"
cp "$Q/plugins/platforms/qwindows.dll" "$Z/plugins/platforms/"
cp "$Q"/plugins/imageformats/q{ico,jpeg}.dll "$Z/plugins/imageformats/"
cp -r "$Q"/plugins/{styles,multimedia} "$Z/plugins/"
cp "$Q"/translations/qtbase_{de,en,ru}.qm "$Z/translations/"

for f in schere magier sprache werk; do cp "$HIER/../$f.py" "$P/"; done
cp "$HIER/../symbol.png" "$HIER/start.pyw" "$P/"
cp -r "$HIER/../daten" "$P/"
(cd "$HIER" && $ZIG cc -target x86_64-windows-gnu -Os -s -municode -Wl,--subsystem,windows \
    starter.c starter.rc -o "$(readlink -f "$ZIEL")/Волшебные ножницы.exe")
