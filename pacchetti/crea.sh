#!/usr/bin/env bash
# Crea i pacchetti in pacchetti/pronti.
#   ./pacchetti/crea.sh                    tutti
#   ./pacchetti/crea.sh flatpak deb        solo alcuni (flatpak deb appimage exe aggiornamento apk)
#   ./pacchetti/crea.sh flatpak-launcher appimage-launcher exe-launcher   quelli che installa PalLauncher
# Servono: python3 con pip, curl, podman, flatpak con org.freedesktop.Platform 25.08.
set -euo pipefail
ID=org.palvideo.PalVideo
RUNTIME=25.08
PYSIDE=6.12.1
PYSIDE_WIN=6.7.3    # dalla 6.8 in poi le finestre vanno in crash con Wine, e non si potrebbe più provare
YTDLP=2026.12.12
PBS=20261215 PY=3.13.18
PY_LINUX=ff74eb4cbfedf13968cb04545b4626bbcd1c05bf976f7dbaa625cb5143ef44b7
PY12=3.12.16    # per Windows: PySide6 6.7 non va oltre Python 3.12
PY12_LINUX=482ab7e324d42b0701f9ae88a8a86e9591b84a9a89d69e91d760796474609aad
PY12_WIN=51ce1061f62891598a63d3adefd55d4e6381ac82f2d2dbc7fe352511789831da
MPV_WIN=20261210 MPV_WIN_GIT=afd386480c
MPV_WIN_SHA=f91b579ecbbf620c7dcd4de100e5a79589fb5ea224e9d2e95c78c792d5eea63a

qui="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
radice="$(dirname "$qui")"
VERSIONE="$(sed -n 's/^VERSIONE = "\(.*\)"$/\1/p' "$radice/palvideo.py")"
[ -n "$VERSIONE" ]
pronti="$qui/pronti"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/palvideo-pacchetti"
work="$(mktemp -d -p "$HOME/.cache")"      # non in /tmp, che sta in RAM
trap 'rm -rf -- "${work:?}"' EXIT
mkdir -p "$pronti" "$cache"
[ $# -gt 0 ] || set -- flatpak deb appimage exe aggiornamento apk flatpak-launcher appimage-launcher exe-launcher

nel() {  # mpv|attrezzi, comando nel contenitore
  local immagine=localhost/palvideo-$1
  [ -f "$work/$1.immagine" ] || podman build -q --target "$1" -t "$immagine" -f "$qui/Containerfile" "$qui" > "$work/$1.immagine"
  shift
  podman run --rm --security-opt label=disable -v "$radice:/palvideo:ro" -v "$work:/work" -v "$pronti:/pronti" "$immagine" "$@"
}

scarica() {  # nome, impronta, indirizzo
  [ -f "$cache/$1" ] || { curl -fL --retry 3 -sS -o "$cache/$1.parte" "$3"; echo "$2  $cache/$1.parte" | sha256sum -c --quiet; mv "$cache/$1.parte" "$cache/$1"; }
}

python_per() {  # sistema, versione, impronta, destinazione
  scarica "python-$2-$1.tar.gz" "$3" \
    "https://github.com/astral-sh/python-build-standalone/releases/download/$PBS/cpython-$2%2B$PBS-x86_64-$1-install_only_stripped.tar.gz"
  mkdir -p "$4" && tar -xzf "$cache/python-$2-$1.tar.gz" -C "$4"
}

librerie() {  # destinazione, piattaforma, versione di PySide6 e di Python: PySide6 senza quello che non serve, yt-dlp, jeepney e certifi
  python3 -m pip install -q --disable-pip-version-check --no-compile --no-deps --only-binary :all: --target "$1" \
    --platform "$2" --python-version "$4" --implementation cp --abi abi3 --abi none --cache-dir "$cache/pip" \
    "PySide6_Essentials==$3" "shiboken6==$3" "yt-dlp==$YTDLP" jeepney==0.9.0 certifi
  python3 "$qui/sfoltisci.py" "$1"
}

FILE=(palvideo.py account.py accessi.py accesso.py motore.py lingue.py commenti.py leggi_yt.py impostazioni.py comandi.lua tasti.conf icona.svg freccia.svg spunta.svg LEGGIMI.txt README.txt)
programma() { (cd "$radice" && cp "${FILE[@]}" "$qui/LICENZE.txt" "$1/"); }

crea_aggiornamento() {  # solo il codice: lo scarica l'aggiornatore dell'app
  local fatto r
  r="$(sed -n 's/^PACCHETTO = \([0-9]*\).*/\1/p' "$radice/palvideo.py")"
  fatto="$pronti/PalVideo-$VERSIONE-update-r$r.zip"
  rm -f "$fatto"
  (cd "$radice" && python3 -m zipfile -c "$fatto" "${FILE[@]}")
}

segna() {  # cartella del programma, "-launcher" o niente: con il file «launcher» l'app non si aggiorna da sola
  rm -f "$1/launcher"
  [ -z "$2" ] || touch "$1/launcher"
}
crea_flatpak-launcher() { crea_flatpak -launcher; }
crea_appimage-launcher() { crea_appimage -launcher; }
crea_exe-launcher() { crea_exe -launcher; }

crea_apk() {  # Android 8 o più recente, telefoni e tablet
  "$radice/android/compila.sh" assembleRelease
  cp "$cache/android/outputs/apk/release/PalVideo-release.apk" "$pronti/PalVideo-$VERSIONE.apk"
}

base_linux() {  # uguale per flatpak, deb e AppImage
  [ ! -d "$work/linux" ] || return 0
  mkdir -p "$work/linux/bin"
  librerie "$work/linux/librerie" manylinux_2_34_x86_64 $PYSIDE 3.13
  nel mpv python3 /palvideo/pacchetti/linux/raccogli.py /work/linux/mpv /work/riserva /work/kerberos
  python_per unknown-linux-gnu $PY $PY_LINUX "$work"
  cp "$qui/linux/palvideo" "$work/linux/"
  cp "$qui/linux/mpv" "$work/linux/bin/"
  programma "$work/linux"
  chmod -R u=rwX,go=rX "$work/linux"
  chmod 755 "$work/linux/palvideo" "$work/linux/bin/mpv" "$work/linux/mpv/mpv"
}

compila() {  # Python già compilato: nei pacchetti non si può scrivere e ogni avvio sarebbe lento
  "${2:-$work/python/bin/python3}" -m compileall -q -j0 --invalidation-mode unchecked-hash "$1"
}

prepara_flatpak() {
  base_linux
  local d="$work/flatpak"
  flatpak build-init "$d" $ID org.freedesktop.Platform org.freedesktop.Platform $RUNTIME
  mkdir -p "$d"/files/{bin,share/applications,share/icons/hicolor/scalable/apps}
  cp -r "$work/linux" "$d/files/palvideo"
  rm -r "$d/files/palvideo/librerie"/certifi*
  cp "$work"/kerberos/* "$d/files/palvideo/librerie/PySide6/Qt/lib/"
  compila "$d/files/palvideo"
  ln -s ../palvideo/palvideo "$d/files/bin/palvideo"
  cp "$qui/linux/$ID.desktop" "$d/files/share/applications/"
  cp "$radice/icona.svg" "$d/files/share/icons/hicolor/scalable/apps/$ID.svg"
  # Dei file personali vede solo i profili dei browser, in lettura, e può chiedere al portafogli di KDE o al
  # portachiavi la chiave con cui i Chromium cifrano i cookie: servono a «Collega account».
  local permessi=(--talk-name=org.kde.kwalletd6 --talk-name=org.kde.kwalletd5 --talk-name=org.freedesktop.secrets) c
  while read -r c; do permessi+=("--filesystem=$c:ro"); done < <(python3 "$radice/accessi.py" --flatpak)
  flatpak build-finish "$d" --command=palvideo --share=network --share=ipc --socket=x11 --socket=pulseaudio --device=dri \
    "${permessi[@]}"
}

crea_flatpak() {  # [-launcher]
  [ -d "$work/flatpak" ] || prepara_flatpak
  segna "$work/flatpak/files/palvideo" "${1-}"
  flatpak build-export "$work/repo${1-}" "$work/flatpak" stable >/dev/null
  flatpak build-bundle "$work/repo${1-}" "$pronti/PalVideo-$VERSIONE${1-}.flatpak" $ID stable \
    --runtime-repo=https://dl.flathub.org/repo/flathub.flatpakrepo
}

crea_deb() {
  base_linux
  local d="$work/deb"
  mkdir -p "$d"/{DEBIAN,opt,usr/bin,usr/share/applications,usr/share/icons/hicolor/scalable/apps}
  cp -r "$work/linux" "$d/opt/palvideo"
  cp "$qui/linux/$ID.desktop" "$d/usr/share/applications/"
  cp "$radice/icona.svg" "$d/usr/share/icons/hicolor/scalable/apps/$ID.svg"
  cat > "$d/DEBIAN/control" <<C
Package: palvideo
Version: $VERSIONE
Architecture: amd64
Maintainer: PalVideo <palvideo@localhost>
Installed-Size: $(du -sk "$d/opt" | cut -f1)
Depends: python3 (>= 3.10), libc6 (>= 2.34), libva2, libva-drm2, libva-x11-2, libpulse0, libegl1, libgl1, libx11-6, libx11-xcb1, libxext6, libdrm2, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0, libxcb-render-util0, libxcb-shape0, libxcb-shm0, libxcb-sync1, libxcb-util1, libxcb-xfixes0, libxcb-xkb1, libxkbcommon0, libxkbcommon-x11-0, libfontconfig1, libfreetype6, libdbus-1-3, libglib2.0-0 | libglib2.0-0t64, libgssapi-krb5-2, libnss3, libnspr4, libasound2 | libasound2t64, libxcomposite1, libxdamage1, libxtst6, ca-certificates
Section: video
Priority: optional
Description: Lightweight player for YouTube videos and Shorts
 Search, Shorts, followed channels, history and watch later in a light window,
 without a browser. Not affiliated with YouTube.
C
  printf '#!/bin/sh\nset -e\npython3 -m compileall -q /opt/palvideo || true\n' > "$d/DEBIAN/postinst"
  printf '#!/bin/sh\nset -e\nfind /opt/palvideo -name __pycache__ -type d -prune -exec rm -rf {} +\n' > "$d/DEBIAN/prerm"
  chmod -R go=rX "$d" && chmod 755 "$d/DEBIAN/postinst" "$d/DEBIAN/prerm"
  ln -s /opt/palvideo/palvideo "$d/usr/bin/palvideo"
  nel attrezzi dpkg-deb --root-owner-group -Zxz --build /work/deb "/pronti/palvideo_${VERSIONE}_amd64.deb" >/dev/null
}

prepara_appimage() {
  base_linux
  local d="$work/appimage"
  scarica appimage-runtime-20251108 2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d \
    https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64
  cp -r "$work/linux" "$d"
  cp -r "$work/riserva" "$d/riserva"
  cp -r "$work/python" "$d/python"
  python3 "$qui/sfoltisci.py" --python "$d/python"
  cp "$work"/kerberos/* "$d/librerie/PySide6/Qt/lib/"
  cp "$work"/linux/mpv/lib{ssl,crypto}.so.3 "$d/librerie/PySide6/Qt/lib/"
  nel mpv sh -c 'cp -L /usr/lib/x86_64-linux-gnu/libxcb-cursor.so.0 /work/appimage/librerie/PySide6/Qt/lib/'
  compila "$d"
  { cat "$qui/linux/$ID.desktop"; echo "X-AppImage-Version=$VERSIONE"; } > "$d/$ID.desktop"
  cp "$radice/icona.svg" "$d/$ID.svg"
  ln -s $ID.svg "$d/.DirIcon"
  ln -s palvideo "$d/AppRun"
  chmod -R u=rwX,go=rX "$d"
}

crea_appimage() {  # [-launcher]: il runtime ufficiale (fisso) seguito dal programma compresso
  local fatto="$pronti/PalVideo-$VERSIONE-x86_64${1-}.AppImage"
  [ -d "$work/appimage" ] || prepara_appimage
  segna "$work/appimage" "${1-}"
  nel attrezzi mksquashfs /work/appimage /work/appimage.squashfs -root-owned -noappend -no-progress -quiet \
    -comp zstd -Xcompression-level 22 -b 1M
  cat "$cache/appimage-runtime-20251108" "$work/appimage.squashfs" > "$fatto"
  chmod 755 "$fatto"
}

prepara_exe() {
  local d="$work/win"
  mkdir -p "$d/bin"
  librerie "$d/librerie" win_amd64 $PYSIDE_WIN 3.12
  python_per pc-windows-msvc $PY12 $PY12_WIN "$d"
  python3 "$qui/sfoltisci.py" --python "$d/python"
  scarica "mpv-$MPV_WIN.7z" $MPV_WIN_SHA \
    "https://github.com/shinchiro/mpv-winbuild-cmake/releases/download/$MPV_WIN/mpv-x86_64-$MPV_WIN-git-$MPV_WIN_GIT.7z"
  cp "$cache/mpv-$MPV_WIN.7z" "$work/mpv.7z"
  programma "$d"
  sed -i 's/$/\r/' "$d/LEGGIMI.txt" "$d/README.txt" "$d/LICENZE.txt"
  # Stesso Python 3.12: i file compilati su Linux valgono anche su Windows.
  python_per unknown-linux-gnu $PY12 $PY12_LINUX "$work/py12"
  compila "$d" "$work/py12/python/bin/python3"
  nel attrezzi sh -ec '
    cd /work && 7z e -y -bso0 -owin/bin mpv.7z mpv.exe
    for l in 16 32 48 64 128 256; do rsvg-convert -w $l -h $l /palvideo/icona.svg -o i$l.png; done
    icotool -c -o palvideo.ico i16.png i32.png i48.png i64.png i128.png i256.png
    echo "1 ICON \"palvideo.ico\"" > r.rc && x86_64-w64-mingw32-windres r.rc r.o
    x86_64-w64-mingw32-gcc -O2 -s -municode -mwindows /palvideo/pacchetti/windows/avvio.c r.o -o win/PalVideo.exe'
}

crea_exe() {  # [-launcher]
  [ -d "$work/win" ] || prepara_exe
  segna "$work/win" "${1-}"
  nel attrezzi sh -ec '
    makensis -V2 -INPUTCHARSET UTF8 -DVERSIONE='"$VERSIONE"' -DSRC=/work/win -DICONA=/work/palvideo.ico \
      "-DOUT=/pronti/PalVideo-'"$VERSIONE"'-setup'"${1-}"'.exe" /palvideo/pacchetti/windows/palvideo.nsi'
}

for t in "$@"; do echo "== $t"; "crea_$t"; done
ls -lh "$pronti"
