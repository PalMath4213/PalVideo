# PalVideo

**English** · [Italiano](README.it.md)

A lightweight window for YouTube videos and Shorts, on Linux and Windows. No browser inside.

- **Home, Shorts, Following, Watch later and History**, with search and categories.
- **Your recommendations**, if you want them: connect the YouTube sign-in you already have in a browser. It works
  without an account too.
- **Comments**: read them next to the video, and write or reply once your account is connected.
- **Follow channels** without an account: they are saved on your computer.
- **Resume where you left off**, choose the quality, use subtitles, chapters, speed and full screen.
- **Built-in updates**, for PalVideo and for yt-dlp, the part that opens the videos.
- **English and Italian.**

## Install

| System | File | How |
|---|---|---|
| Bazzite, Fedora, any Linux with Flatpak | `PalVideo-1.5.1.flatpak` | `flatpak install --user PalVideo-1.5.1.flatpak` |
| Debian 12+, Ubuntu 24.04+, Mint 22+ | `palvideo_1.5.1_amd64.deb` | `sudo apt install ./palvideo_1.5.1_amd64.deb` |
| Any Linux, **without installing** | `PalVideo-1.5.1-x86_64.AppImage` | make it executable (file properties, or `chmod +x`), then double-click |
| Windows 10/11 (experimental) | `PalVideo-1.5.1-setup.exe` | double-click |

All files are on the [Releases](../../releases/latest) page. They are for 64-bit PCs (x86-64).

The Windows version has only been tested with Wine so far, not on a real Windows PC. The file is not signed, so
SmartScreen may show a warning: choose **More info**, then **Run anyway**.

### From the terminal

**Bazzite, Fedora and any Linux with Flatpak**

```bash
curl -fLO https://github.com/PalMath4213/PalVideo/releases/download/v1.5.1/PalVideo-1.5.1.flatpak
flatpak install --user ./PalVideo-1.5.1.flatpak
flatpak run org.palvideo.PalVideo
```

**Debian, Ubuntu, Mint**

```bash
curl -fLO https://github.com/PalMath4213/PalVideo/releases/download/v1.5.1/palvideo_1.5.1_amd64.deb
sudo apt install ./palvideo_1.5.1_amd64.deb
```

**Without installing (AppImage)**

```bash
curl -fLO https://github.com/PalMath4213/PalVideo/releases/download/v1.5.1/PalVideo-1.5.1-x86_64.AppImage
chmod +x PalVideo-1.5.1-x86_64.AppImage
./PalVideo-1.5.1-x86_64.AppImage
```

## Your account and your data

- PalVideo never asks for your password. **Connect account** reads the YouTube cookies of the browser you choose:
  Firefox, Brave, Chrome, Chromium, Edge, Vivaldi, Opera and others. They are only used to talk to YouTube.
- On Windows, recent Chromium browsers don't let other programs read their cookies: use Firefox.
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

YouTube changes often. Choose **Update yt-dlp** in the menu at the top right.

## Run from source

You need Python 3 with PySide6, yt-dlp and jeepney, plus mpv. Then:

```bash
./avvia.sh
```

`pacchetti/crea.sh` builds the files of the Releases page. The code and its comments are in Italian.

## License

[GPL-3.0](LICENSE). The downloads include mpv, FFmpeg, Qt, yt-dlp and other free software: see
[LICENZE.txt](pacchetti/LICENZE.txt).

PalVideo is not affiliated with YouTube or Google.
