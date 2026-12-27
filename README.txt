PalVideo - YouTube videos and Shorts in a lightweight window

Run from source: ./avvia.sh [YouTube link]
  Needs python3 with PySide6, yt-dlp and jeepney, plus mpv. The packages already include everything.

Sections
  Home          categories and, with an account, your recommendations
  Shorts        mouse wheel or arrow keys to move to the next one
  Following     channels you follow and your account's subscriptions
  Watch later   the clock that appears when you hover over a video
  History       resumes videos where you left off
  Right-click a video: channel, copy link, remove from history
  Button at the top right: color, language, autoplay, clear history

Comments: next to videos in the "Comments" tab, for Shorts with the button at the bottom. Reading them needs
  no account; writing does. They appear under your name on YouTube, visible to everyone, and are sent only
  when you press "Post" (or Ctrl+Enter).

Gear in the player: video quality and language, if dubbed. Your preferred language is in Settings.
Like: with your account connected, the button under the video.

Keys while watching
  Space or click        pause
  Left / right arrow    back / forward (J and L: 10 seconds)
  Wheel, up / down      volume in videos, previous / next in Shorts
  Double click, F       full screen
  M                     mute
  [ and ]               speed
  Esc                   back to the list

Recommendations
  "Connect account" uses the YouTube sign-in you already have in a browser: Firefox, Brave, Chrome,
  Chromium, Edge, Vivaldi, Opera and other Chromium browsers.
  Videos play without the account, so they don't end up in your YouTube history.
  With a Chromium browser on Linux, KDE Wallet may ask for permission: the cookie key is needed.
  On Windows, recent Chromium browsers don't let other programs read their cookies: use "Sign in with Google".
  "Sign in with Google" is for people without Firefox: it opens Google's own page (only Google sees your password) and
  keeps the YouTube sign-in on this PC until you press Disconnect. It downloads a web engine of about 100 MB, then
  deletes it. If you minimize PalVideo the video pauses, and resumes when you reopen the window.

Updates: once a day PalVideo checks GitHub for a new version and offers it with a button at the top;
  yt-dlp, which opens the videos, updates itself from PyPI. Turn this off with "Automatic updates" in
  the settings. If you installed PalVideo from PalLauncher, PalLauncher updates it.

If videos stop opening, YouTube has changed something: use "Update yt-dlp" in the settings, at the top
right. It downloads the new version from PyPI.

Channels, history, Watch later and settings stay on your computer:
  Linux    ~/.config/palvideo/dati.json
  Flatpak  ~/.var/app/org.palvideo.PalVideo/config/palvideo/dati.json
  Windows  %APPDATA%\PalVideo\dati.json
