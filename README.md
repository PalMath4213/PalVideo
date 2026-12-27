# PalVideo

**English** · [Italiano](README.it.md)

A lightweight window for YouTube videos and Shorts, on Linux, Windows and Android. No browser inside.

- **Home, Shorts, Following, Watch later and History**, with search and categories.
- **Your recommendations**, if you want them: use the YouTube sign-in you already have in a browser, or sign in
  with Google. It works without an account too.
- **Comments**: read them next to the video, and write or reply once your account is connected.
- **Follow channels** without an account: they are saved on your computer.
- **Likes**: with your account connected, like and unlike videos and Shorts.
- **Video language**: pick a dubbed language, or the original, from the gear in the player; your preferred one is in Settings.
- **Resume where you left off**, choose the quality, also for Shorts only, use subtitles, chapters, speed and full screen.
- **Built-in updates** on computers, for PalVideo and for yt-dlp, the part that opens the videos.
- **English and Italian.**

## Install

| System | File | How |
|---|---|---|
| Bazzite, Fedora, any Linux with Flatpak | `PalVideo-1.7.0.flatpak` | `flatpak install --user PalVideo-1.7.0.flatpak` |
| Debian 12+, Ubuntu 24.04+, Mint 22+ | `palvideo_1.7.0_amd64.deb` | `sudo apt install ./palvideo_1.7.0_amd64.deb` |
| Any Linux, **without installing** | `PalVideo-1.7.0-x86_64.AppImage` | make it executable (file properties, or `chmod +x`), then double-click |
| Windows 10/11 (experimental) | `PalVideo-1.7.0-setup.exe` | double-click |
| Android 8 or later, phones and tablets (experimental) | `PalVideo-1.7.0.apk` | open it on the phone and allow the installation |

All files are on the [Releases](../../releases/latest) page. The computer versions are for 64-bit PCs (x86-64).

The Windows version has only been tested with Wine so far, not on a real Windows PC. The file is not signed, so
SmartScreen may show a warning: choose **More info**, then **Run anyway**.

The Android version has only been tested on emulators so far. It doesn't update itself: install the new file over the
old one, or use [PalLauncher](https://github.com/PalMath4213/PalLauncher).

### From the terminal

**Bazzite, Fedora and any Linux with Flatpak**

```bash
curl -fLO https://github.com/PalMath4213/PalVideo/releases/download/v1.7.0/PalVideo-1.7.0.flatpak
flatpak install --user ./PalVideo-1.7.0.flatpak
flatpak run org.palvideo.PalVideo
```

**Debian, Ubuntu, Mint**

```bash
curl -fLO https://github.com/PalMath4213/PalVideo/releases/download/v1.7.0/palvideo_1.7.0_amd64.deb
sudo apt install ./palvideo_1.7.0_amd64.deb
```

**Without installing (AppImage)**

```bash
curl -fLO https://github.com/PalMath4213/PalVideo/releases/download/v1.7.0/PalVideo-1.7.0-x86_64.AppImage
chmod +x PalVideo-1.7.0-x86_64.AppImage
./PalVideo-1.7.0-x86_64.AppImage
```

## Your account and your data

- PalVideo never sees your password. **Connect account** reads the YouTube cookies of the browser you choose:
  Firefox, Brave, Chrome, Chromium, Edge, Vivaldi, Opera and others. They are only used to talk to YouTube.
- On Windows, recent Chromium browsers don't let other programs read their cookies: use Firefox or sign in with Google.
- **Sign in with Google** opens Google's own page and keeps the YouTube sign-in on your device, until you disconnect it.
  On a computer it downloads a web engine of about 100 MB for this, and deletes it afterwards. It is new: Google may
  refuse the sign-in on some accounts.
- Videos play without the account, so they don't end up in your YouTube history.
- Comments are public and appear under your YouTube name. They are sent only when you press **Post**.
- Followed channels, history and settings stay on your computer.

## Keys

| Key | What it does |
|---|---|
| Space or click | pause |
| ← / → | back / forward (J and L: 10 seconds) |
| Wheel, ↑ / ↓ | volume in videos, previous / next in Shorts |
| F or double click | full screen |
| M | mute |
| [ and ] | speed |
| Esc | back to the list |

## If videos stop opening

YouTube changes often. Choose **Update yt-dlp** in the settings, at the top right. On Android, install the latest
version.

## Run from source

You need Python 3 with PySide6, yt-dlp and jeepney, plus mpv. Then:

```bash
./avvia.sh
```

`pacchetti/crea.sh` builds the files of the Releases page; the Android app is in `android/`. The code and its comments are in Italian.

## License

[GPL-3.0](LICENSE). The downloads include mpv, FFmpeg, Qt, yt-dlp and other free software: see
[LICENZE.txt](pacchetti/LICENZE.txt).

PalVideo is not affiliated with YouTube or Google.
