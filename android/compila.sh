#!/usr/bin/env bash
# Crea l'apk dentro un contenitore: compila.sh [assembleRelease|assembleDebug]. La versione è quella di palvideo.py.
# Gli strumenti di Google sono nell'immagine palvideo-apk: costruendola si accetta la licenza dell'SDK Android.
set -euo pipefail
qui="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
cache="${XDG_CACHE_HOME:-$HOME/.cache}/palvideo-pacchetti"
firma="$HOME/.local/share/palvideo-firma"
G=9.5.1 G_SHA=bafc141b619ad6350fd975fc903156dd5c151998cc8b058e8c1044ab5f7b031f
mkdir -p "$cache/gradle" "$cache/android"
podman image exists localhost/palvideo-apk || podman build -t localhost/palvideo-apk -f "$qui/Containerfile" "$qui"
if [ ! -x "$cache/gradle-$G/bin/gradle" ]; then
  curl -fsSL -o "$cache/gradle.zip" "https://services.gradle.org/distributions/gradle-$G-bin.zip"
  echo "$G_SHA  $cache/gradle.zip" | sha256sum -c --quiet
  unzip -q "$cache/gradle.zip" -d "$cache" && rm "$cache/gradle.zip"
fi
# Con un'altra chiave gli aggiornamenti non si installano sopra: tenerne una copia, mai pubblicarla.
if [ ! -f "$firma/chiave.p12" ]; then
  mkdir -p "$firma" && chmod 700 "$firma"
  (umask 077; head -c 24 /dev/urandom | base64 | tr -d '/+=' > "$firma/password")
  podman run --rm --security-opt label=disable -v "$firma:/firma" localhost/palvideo-apk keytool -genkeypair -storetype PKCS12 \
    -keystore /firma/chiave.p12 -storepass:file /firma/password -alias palvideo -keyalg RSA -keysize 4096 -validity 18250 -dname CN=PalVideo
  chmod 600 "$firma/chiave.p12"
fi
podman run --rm --security-opt label=disable -v "$(dirname "$qui"):/app" -v "$cache:/c" -v "$cache/android:/app/android/build" \
  -v "$firma:/firma:ro" -w /app/android -e GRADLE_USER_HOME=/c/gradle -e PALVIDEO_FIRMA=/firma -e LC_ALL=C.UTF-8 localhost/palvideo-apk \
  "/c/gradle-$G/bin/gradle" --no-daemon -q --project-cache-dir /c/progetto "${1:-assembleRelease}"
