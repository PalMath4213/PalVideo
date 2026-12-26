# PalVideo

[English](README.md) · **Italiano**

Una finestra leggera per i video e gli Shorts di YouTube, su Linux e Windows. Senza un browser dentro.

- **Home, Shorts, Seguiti, Guarda dopo e Cronologia**, con ricerca e categorie.
- **I tuoi consigliati**, se li vuoi: colleghi l'accesso a YouTube che hai già in un browser. Funziona anche senza account.
- **Commenti**: li leggi accanto al video e, con l'account collegato, puoi scriverli e rispondere.
- **Segui i canali** senza account: restano salvati sul tuo computer.
- **Riprendi da dove eri rimasto**, scegli la qualità, usa sottotitoli, capitoli, velocità e schermo intero.
- **Aggiornamenti integrati**, per PalVideo e per yt-dlp, la parte che apre i video.
- **Italiano e inglese.**

## Installazione

| Sistema | File | Come |
|---|---|---|
| Bazzite, Fedora, qualsiasi Linux con Flatpak | `PalVideo-1.5.1.flatpak` | `flatpak install --user PalVideo-1.5.1.flatpak` |
| Debian 12+, Ubuntu 24.04+, Mint 22+ | `palvideo_1.5.1_amd64.deb` | `sudo apt install ./palvideo_1.5.1_amd64.deb` |
| Qualsiasi Linux, **senza installare** | `PalVideo-1.5.1-x86_64.AppImage` | rendilo eseguibile (proprietà del file, o `chmod +x`) e fai doppio clic |
| Windows 10/11 (sperimentale) | `PalVideo-1.5.1-setup.exe` | doppio clic |

I file sono nella pagina [Releases](../../releases/latest). Sono per PC a 64 bit (x86-64).

La versione per Windows finora è stata provata solo con Wine, non su un vero PC Windows. Il file non è firmato, quindi
SmartScreen può mostrare un avviso: scegli **Ulteriori informazioni** e poi **Esegui comunque**.

### Dal terminale

**Bazzite, Fedora e qualsiasi Linux con Flatpak**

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

**Senza installare (AppImage)**

```bash
curl -fLO https://github.com/PalMath4213/PalVideo/releases/download/v1.5.1/PalVideo-1.5.1-x86_64.AppImage
chmod +x PalVideo-1.5.1-x86_64.AppImage
./PalVideo-1.5.1-x86_64.AppImage
```

## Il tuo account e i tuoi dati

- PalVideo non chiede mai la password. **Collega account** legge i cookie di YouTube del browser che scegli: Firefox,
  Brave, Chrome, Chromium, Edge, Vivaldi, Opera e altri. Servono solo per parlare con YouTube.
- Su Windows i Chromium recenti non lasciano leggere i cookie agli altri programmi: usa Firefox.
- I video si riproducono senza account, quindi non entrano nella tua cronologia di YouTube.
- I commenti sono pubblici ed escono con il tuo nome su YouTube. Partono solo premendo **Pubblica**.
- Canali seguiti, cronologia e impostazioni restano sul tuo computer.

I tasti e gli altri dettagli sono in [LEGGIMI.txt](LEGGIMI.txt).

## Se i video smettono di aprirsi

YouTube cambia spesso. Scegli **Aggiorna yt-dlp** nel menu in alto a destra.

## Licenza

[GPL-3.0](LICENSE). I pacchetti contengono mpv, FFmpeg, Qt, yt-dlp e altro software libero: vedi
[LICENZE.txt](pacchetti/LICENZE.txt).

PalVideo non è collegato a YouTube o Google.
