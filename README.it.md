# PalVideo

[English](README.md) · **Italiano**

Una finestra leggera per i video e gli Shorts di YouTube, su Linux, Windows e Android. Senza un browser dentro.

- **Home, Shorts, Seguiti, Guarda dopo e Cronologia**, con ricerca e categorie.
- **I tuoi consigliati**, se li vuoi: usi l'accesso a YouTube che hai già in un browser, o accedi con
  Google. Funziona anche senza account.
- **Commenti**: li leggi accanto al video e, con l'account collegato, puoi scriverli e rispondere.
- **Segui i canali** senza account: restano salvati sul tuo computer.
- **Mi piace**: con l'account collegato lo metti e lo togli da video e Shorts.
- **Lingua dei video**: se un video è doppiato scegli la lingua, o l'originale, dall'ingranaggio nel lettore; quella preferita sta nelle Impostazioni.
- **Riprendi da dove eri rimasto**, scegli la qualità, anche solo per gli Shorts, usa sottotitoli, capitoli, velocità e schermo intero.
- **Aggiornamenti integrati** sul computer, per PalVideo e per yt-dlp, la parte che apre i video.
- **Italiano e inglese.**

## Installazione

| Sistema | File | Come |
|---|---|---|
| Bazzite, Fedora, qualsiasi Linux con Flatpak | `PalVideo-1.7.0.flatpak` | `flatpak install --user PalVideo-1.7.0.flatpak` |
| Debian 12+, Ubuntu 24.04+, Mint 22+ | `palvideo_1.7.0_amd64.deb` | `sudo apt install ./palvideo_1.7.0_amd64.deb` |
| Qualsiasi Linux, **senza installare** | `PalVideo-1.7.0-x86_64.AppImage` | rendilo eseguibile (proprietà del file, o `chmod +x`) e fai doppio clic |
| Windows 10/11 (sperimentale) | `PalVideo-1.7.0-setup.exe` | doppio clic |
| Android 8 o più recente, telefoni e tablet (sperimentale) | `PalVideo-1.7.0.apk` | aprilo sul telefono e permetti l'installazione |

I file sono nella pagina [Releases](../../releases/latest). Quelli per computer sono per PC a 64 bit (x86-64).

La versione per Windows finora è stata provata solo con Wine, non su un vero PC Windows. Il file non è firmato, quindi
SmartScreen può mostrare un avviso: scegli **Ulteriori informazioni** e poi **Esegui comunque**.

La versione per Android finora è stata provata solo su emulatori. Non si aggiorna da sola: installa il file nuovo sopra
quello vecchio, o usa [PalLauncher](https://github.com/PalMath4213/PalLauncher).

### Dal terminale

**Bazzite, Fedora e qualsiasi Linux con Flatpak**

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

**Senza installare (AppImage)**

```bash
curl -fLO https://github.com/PalMath4213/PalVideo/releases/download/v1.7.0/PalVideo-1.7.0-x86_64.AppImage
chmod +x PalVideo-1.7.0-x86_64.AppImage
./PalVideo-1.7.0-x86_64.AppImage
```

## Il tuo account e i tuoi dati

- PalVideo non vede mai la password. **Collega account** legge i cookie di YouTube del browser che scegli: Firefox,
  Brave, Chrome, Chromium, Edge, Vivaldi, Opera e altri. Servono solo per parlare con YouTube.
- Su Windows i Chromium recenti non lasciano leggere i cookie agli altri programmi: usa Firefox o accedi con Google.
- **Accedi con Google** apre la pagina vera di Google e tiene l'accesso a YouTube sul tuo dispositivo, finché non lo
  scolleghi. Sul computer scarica per questo un motore web di circa 100 MB, e poi lo cancella. È una novità: con alcuni
  account Google potrebbe rifiutare l'accesso.
- I video si riproducono senza account, quindi non entrano nella tua cronologia di YouTube.
- I commenti sono pubblici ed escono con il tuo nome su YouTube. Partono solo premendo **Pubblica**.
- Canali seguiti, cronologia e impostazioni restano sul tuo computer.

I tasti e gli altri dettagli sono in [LEGGIMI.txt](LEGGIMI.txt).

## Se i video smettono di aprirsi

YouTube cambia spesso. Scegli **Aggiorna yt-dlp** nelle impostazioni, in alto a destra. Su Android installa l'ultima versione.

## Licenza

[GPL-3.0](LICENSE). I pacchetti contengono mpv, FFmpeg, Qt, yt-dlp e altro software libero: vedi
[LICENZE.txt](pacchetti/LICENZE.txt).

PalVideo non è collegato a YouTube o Google.
