#!/usr/bin/python3
"""PalVideo: video e Shorts di YouTube in una finestra leggera.

La finestra è Qt, le ricerche le fa yt-dlp, i video li riproduce mpv dentro la
finestra. mpv viene avviato solo quando si apre un video e chiuso uscendo.
"""
import hashlib
import io
import json
import os
import re
import runpy
import shutil
import sys
import tempfile
import time
import zipfile
from importlib import metadata

VERSIONE = "1.7.0"
ID = "org.palvideo.PalVideo"
PACCHETTO = 1       # aumenta quando un aggiornamento ha bisogno anche di librerie nuove
PAGINA_VERSIONI = "https://github.com/PalMath4213/PalVideo/releases/latest"
NOVITA = "https://api.github.com/repos/PalMath4213/PalVideo/releases/latest"
QUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get("PALVIDEO_BASE") or QUI       # dove sono mpv e le librerie, anche dopo un aggiornamento
DA_LAUNCHER = os.path.isfile(os.path.join(BASE, "launcher"))    # edizione che aggiorna PalLauncher: niente aggiornatore
WINDOWS = os.name == "nt"
CASA = os.path.expanduser("~")


def cartella(variabile, predefinita):
    return os.path.join(os.environ.get("APPDATA" if WINDOWS else variabile) or os.path.join(CASA, predefinita),
                        "PalVideo" if WINDOWS else "palvideo")


DATI = os.path.join(cartella("XDG_CONFIG_HOME", ".config"), "dati.json")
MEMORIA = os.path.join(cartella("XDG_CACHE_HOME", ".cache"), "elenchi.json")
AGGIUNTE = cartella("XDG_DATA_HOME", ".local/share")

# Prima l'mpv del pacchetto, poi quello del sistema.
os.environ["PATH"] = os.pathsep.join([os.path.join(BASE, "bin"), os.environ.get("PATH", "/usr/bin"),
                                      "/home/linuxbrew/.linuxbrew/bin", "/usr/local/bin"])
if WINDOWS:
    # Qt usa l'OpenSSL che arriva con Python.
    os.environ["PATH"] = os.path.join(BASE, "python", "DLLs") + os.pathsep + os.environ["PATH"]
    import ctypes
    if hasattr(ctypes.WinDLL("ntdll"), "wine_get_version"):
        # Con Wine il motore di testo normale va in crash sui caratteri giapponesi.
        os.environ.setdefault("QT_QPA_PLATFORM", "windows:fontengine=freetype")
else:
    # mpv si può inserire in un'altra finestra solo con X11 (XWayland).
    os.environ["QT_QPA_PLATFORM"] = "xcb"
    # Altrimenti mpv sceglie Wayland e apre una finestra sua.
    os.environ.pop("WAYLAND_DISPLAY", None)


def numeri(versione):
    return tuple(int(x) for x in re.findall(r"\d+", versione))


def pulisci_tiktok():
    """Cancella l'accesso a TikTok e il motore web delle versioni che lo avevano."""
    try:
        for n in os.listdir(AGGIUNTE):
            c = os.path.join(AGGIUNTE, n)
            # Il motore web di «Accedi con Google» va via dopo l'accesso; se è rimasto lì, dopo un giorno.
            if n == "accesso-tiktok" or re.fullmatch(r"motore-[\d.]+(\.tmp)?", n) or (
                    re.fullmatch(r"web-[\d.]+(\.tmp)?", n) and time.time() - os.path.getmtime(c) > 86400):
                shutil.rmtree(c, ignore_errors=True)
    except OSError:
        pass


def programmi_scaricati():
    """[(versione, cartella)] degli aggiornamenti adatti a questo pacchetto, dal più nuovo."""
    try:
        nomi = [re.fullmatch(rf"programma-([\d.]+)-r{PACCHETTO}", n) for n in os.listdir(AGGIUNTE)]
    except OSError:
        return []
    return sorted(((numeri(m[1]), os.path.join(AGGIUNTE, m[0])) for m in nomi if m), reverse=True)


def scrivi_programma(versione, corpo):
    """Mette in AGGIUNTE i file di un aggiornamento già controllato."""
    finale = os.path.join(AGGIUNTE, f"programma-{versione}-r{PACCHETTO}")
    provvisoria = finale + ".tmp"
    with zipfile.ZipFile(io.BytesIO(corpo)) as z:
        nomi = z.namelist()
        if "palvideo.py" not in nomi or not all(re.fullmatch(r"[\w-]+\.\w+", n) for n in nomi):
            raise ValueError
        for vecchia in (provvisoria, finale):
            shutil.rmtree(vecchia, ignore_errors=True)
        os.makedirs(provvisoria)
        z.extractall(provvisoria)
    os.replace(provvisoria, finale)


def avvia_aggiornato():
    """Se c'è un programma scaricato più nuovo di quello del pacchetto parte quello. Se per due volte non arriva
    ad aprirsi (il file «prova» resta lì) viene tolto, e si torna al precedente."""
    for versione, dove in programmi_scaricati():
        prova = os.path.join(dove, "prova")
        try:
            tentativi = os.path.getsize(prova) if os.path.exists(prova) else 0
            if versione <= numeri(VERSIONE) or tentativi >= 2:
                shutil.rmtree(dove, ignore_errors=True)
                continue
            with open(prova, "a") as f:
                f.write(".")
        except OSError:
            continue
        os.environ["PALVIDEO_BASE"] = QUI
        sys.path.insert(0, dove)
        sys.argv[0] = os.path.join(dove, "palvideo.py")
        runpy.run_path(sys.argv[0], run_name="__main__")
        sys.exit()


if __name__ == "__main__" and "PALVIDEO_BASE" not in os.environ and not DA_LAUNCHER:
    avvia_aggiornato()


def prepara_ytdlp():
    """Usa lo yt-dlp aggiornato dal menu, se è più nuovo di quello installato. Restituisce la versione."""
    try:
        versione = metadata.version("yt-dlp")
    except metadata.PackageNotFoundError:
        versione = "0"
    try:
        scaricati = [f for f in os.listdir(AGGIUNTE) if re.fullmatch(r"yt_dlp-[\d.]+\.zip", f)]
    except OSError:
        scaricati = []
    nuovo = max(scaricati, key=lambda f: numeri(f[7:-4]), default="")
    resto = [x for x in os.environ.get("PYTHONPATH", "").split(os.pathsep) if x and not x.startswith(AGGIUNTE)]
    if nuovo and numeri(nuovo[7:-4]) > numeri(versione):
        versione = nuovo[7:-4]
        resto.insert(0, os.path.join(AGGIUNTE, nuovo))
    os.environ["PYTHONPATH"] = os.pathsep.join(resto)
    return versione


import PySide6
from PySide6.QtCore import (QAbstractListModel, QByteArray, QEvent, QLibraryInfo, QLocale, QModelIndex, QPoint,
                            QProcess, QProcessEnvironment, QRect, QRectF, QSize, QStringListModel, Qt, QTimer,
                            QTranslator, QUrl)
from PySide6.QtGui import (QColor, QCursor, QDesktopServices, QFont, QFontDatabase, QFontInfo, QIcon,
                           QImage, QPainter, QPainterPath, QPalette, QPen, QPixmap, QPixmapCache)
from PySide6.QtNetwork import QLocalSocket, QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication, QButtonGroup, QComboBox, QCompleter, QDialog, QHBoxLayout, QLabel, QLineEdit,
                               QListView, QMenu, QMessageBox, QPlainTextEdit, QProgressDialog, QPushButton,
                               QStackedWidget, QStyle, QStyledItemDelegate, QVBoxLayout, QWidget)

import accessi
import motore
import commenti
from impostazioni import SCORTE, Impostazioni
from lingue import LINGUE, T, imposta_lingua, lingua, nome_lingua

PAGINA = 30
PAESE = (re.findall("_([A-Z]{2})$", QLocale.system().name()) or ["US"])[0]
AGENTE = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"
VIDEO_INIZIALI = "video divertenti italiano"
SHORTS_INIZIALI = "shorts italia"
QUALITA = ["360", "480", "720", "1080", "1440", "2160"]
FORMATO = ("url", "protocol", "height", "width", "fps", "vcodec", "acodec", "format_id", "language",
           "language_preference")
ROLE = Qt.ItemDataRole.UserRole
COLORI = {"Blu": "#8ab4f8", "Rosso": "#ff5c5c", "Viola": "#c39bff", "Verde": "#6fdc9c", "Arancio": "#ffb155",
          "Rosa": "#ff8fc7"}
CATEGORIE = [("Per te", ""), ("Musica", "musica nuove uscite"), ("Gaming", "gameplay ita"),
             ("Motori", "auto e motori"), ("Comicità", "video comici italiani"), ("Notizie", "notizie di oggi"),
             ("Sport", "sport highlights"), ("Scienza", "scienza curiosità"), ("Tecnologia", "recensioni tecnologia"),
             ("Cucina", "ricette facili"), ("Animali", "animali divertenti")]
ICONE = {
    "casa": "M3 11 12 3l9 8M5 9.5V21h5v-6h4v6h5V9.5",
    "shorts": "M7 2.5h10a2 2 0 0 1 2 2v15a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-15a2 2 0 0 1 2-2zM10 9v6l5-3z",
    "seguiti": "M4 7h16M7 3h10M4 11h16v10H4zM10.5 13.5v5l4-2.5z",
    "dopo": "M12 3a9 9 0 1 0 .01 0M12 7.5V12l3.5 2",
    "cronologia": "M3 12a9 9 0 1 0 3-6.7M3 3.5V8h4.5M12 7.5V12l3.5 2",
    "menu": "M4 7h9M17 7h3M4 17h3M11 17h9M15 4.5v5M9 14.5v5",
}
SCHEDE = [("Home", "casa"), ("Shorts", "shorts"), ("Seguiti", "seguiti"), ("Guarda dopo", "dopo"),
          ("Cronologia", "cronologia")]


def lato_corto(f):
    """1080 per un video da 1080p, anche verticale."""
    return min(f["height"], f.get("width") or f["height"])


def carica_dati():
    dati = {"canali": [], "qualita": "720", "volume": 80, "ultime": {}, "account": "", "lingua": "",
            "aggiorna": True, "controllo": 0,
            "qualita_shorts": "", "audio": "", "fps30": False, "scheda": True, "velocita": "1", "scorta": "normale",
            "riprendi": True, "sottotitoli": False, "ricorda": True,
            "colore": "Blu", "successivo": True, "dopo": [], "cronologia": []}
    try:
        with open(DATI, encoding="utf-8") as f:
            dati.update(json.load(f))
    except (OSError, ValueError):
        pass
    # La 1.2-1.4 aveva anche TikTok: quei video e profili qui non si aprono più.
    dati.pop("tiktok", None)
    dati["canali"] = [c for c in dati["canali"] if "tiktok.com/" not in c["url"]]
    for elenco in ("dopo", "cronologia"):
        dati[elenco] = [v for v in dati[elenco] if not v.get("fonte")]
    if dati["qualita"] not in QUALITA:
        dati["qualita"] = "720"
    if dati["audio"] not in LINGUE:
        dati["audio"] = ""
    if dati["qualita_shorts"] not in QUALITA:
        dati["qualita_shorts"] = ""
    return dati


def icona(nome, colore, lato=22):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{colore}" '
           f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{ICONE[nome]}"/></svg>')
    pix = QPixmap(lato * 2, lato * 2)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    QSvgRenderer(QByteArray(svg.encode())).render(p, QRectF(0, 0, lato * 2, lato * 2))
    p.end()
    return QIcon(pix)


def scegli_carattere(app):
    """In Flatpak il carattere di sistema non arriva e resta DejaVu, molto più largo: se c'è, ne prende uno migliore."""
    if QFontInfo(app.font()).family() in ("DejaVu Sans", "Bitstream Vera Sans", "Verdana"):
        ci_sono = set(QFontDatabase.families())
        for nome in ("Noto Sans", "Inter", "Adwaita Sans", "Cantarell", "Ubuntu", "Open Sans", "Liberation Sans"):
            if nome in ci_sono:
                app.setFont(QFont(nome, app.font().pointSize()))
                break
    return QFontInfo(app.font()).family()


def salva_dati(dati):
    os.makedirs(os.path.dirname(DATI), exist_ok=True)
    with open(DATI + ".tmp", "w", encoding="utf-8") as f:
        json.dump(dati, f, ensure_ascii=False, indent=1)
    os.replace(DATI + ".tmp", DATI)


def durata(s):
    if not s:
        return ""
    s = int(s)
    h, m, s = s // 3600, s // 60 % 60, s % 60
    return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"


def data_scritta(s):
    if not s or not re.fullmatch(r"\d{8}", s):
        return ""
    mese = T("gen feb mar apr mag giu lug ago set ott nov dic").split()[int(s[4:6]) - 1]
    return f"{int(s[6:])} {mese} {s[:4]}"


def visualizzazioni(n):
    if n is None:
        return ""
    it = lingua() == "it"
    for soglia, nome in ((10**9, " Mrd" if it else "B"), (10**6, " Mln" if it else "M"), (10**3, " mila" if it else "K")):
        if n >= soglia:
            v = n / soglia
            testo = f"{v:.1f}" if v < 10 and soglia > 1000 else str(int(v))
            return f"{testo.replace('.', ',') if it else testo}{nome} {T('visualizzazioni')}"
    return f"{n} {T('visualizzazioni')}"


def migliaia(n):
    return f"{n:,}".replace(",", ".") if lingua() == "it" else f"{n:,}"


def senza_emoji(testo):
    """Qt qui non disegna le emoji e lascerebbe dei buchi."""
    return re.sub("[\U0001F000-\U0001FAFF\u2600-\u27BF\u200d\ufe0f\U000E0020-\U000E007F]+", " ", testo)


def id_da_link(testo):
    m = re.search(r"(?:youtu\.be/|youtube\.com/(?:shorts/|live/|embed/|watch\?(?:.*&)?v=))([\w-]{11})", testo)
    return m and m.group(1)


def cerca_nodi(nodo, chiave):
    """Tutti i valori di `chiave`, a qualsiasi profondità."""
    pila = [nodo]
    while pila:
        n = pila.pop()
        if isinstance(n, dict):
            if chiave in n:
                yield n[chiave]
            pila.extend(reversed(list(n.values())))
        elif isinstance(n, list):
            pila.extend(reversed(n))


class YtDlp(QProcess):
    """Un avvio di yt-dlp; chiama fatto(lista_json, errore)."""

    def __init__(self, padre, argomenti, fatto, programma=None, pezzo=None):
        super().__init__(padre)
        self.fatto = fatto
        self.annullato = False
        if pezzo:
            self.pezzo = pezzo
            self.readyReadStandardOutput.connect(self._pezzi)
        self.finished.connect(self._fine)
        self.errorOccurred.connect(self._errore)
        if programma:
            self.start(programma, argomenti)
        else:
            self.start(sys.executable, ["-m", "yt_dlp", "--no-warnings", "--ignore-config",
                                        "--socket-timeout", "15", "--extractor-args", "youtube:lang=" + lingua(),
                                        *argomenti])

    def _pezzi(self):
        while not self.annullato and self.canReadLine():
            try:
                self.pezzo(json.loads(bytes(self.readLine())))
            except ValueError:
                pass

    def _errore(self, e):
        if e == QProcess.ProcessError.FailedToStart and not self.annullato:
            self.fatto([], T("yt-dlp non è installato."))
            self.deleteLater()

    def _fine(self, *_):
        if not self.annullato:
            righe = []
            for riga in bytes(self.readAllStandardOutput()).splitlines():
                try:
                    r = json.loads(riga)
                except ValueError:
                    continue
                if r:
                    righe.append(r)
            errore = bytes(self.readAllStandardError()).decode("utf-8", "replace").strip()
            self.fatto(righe, errore.splitlines()[-1] if errore else "")
        self.deleteLater()

    def annulla(self):
        self.annullato = True
        self.kill()
        self.waitForFinished(300)


class Controllo:
    """Fa la stessa richiesta di mpv e si ferma alla risposta, per sapere se YouTube accetta."""

    def __init__(self, rete, indirizzi, fatto):
        self.fatto, self.mancano, self.risposte = fatto, len(indirizzi), []
        for u in indirizzi:
            q = QNetworkRequest(QUrl.fromEncoded(QByteArray(u.encode())))
            q.setRawHeader(b"Range", b"bytes=0-")
            q.setRawHeader(b"User-Agent", b"Lavf/62.0.100")
            q.setTransferTimeout(4000)
            r = rete.get(q)
            r.setReadBufferSize(16384)
            self.risposte.append(r)
            r.metaDataChanged.connect(lambda r=r: self._arrivata(r))
            r.finished.connect(lambda r=r: self._arrivata(r))

    def _arrivata(self, r):
        if r not in self.risposte:
            return
        self.risposte.remove(r)
        codice = r.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        if r.isRunning():
            r.abort()
        r.deleteLater()
        self.mancano -= 1
        if codice in (403, 404, 410) or not self.mancano:
            self.annulla()
            self.fatto(codice not in (403, 404, 410))

    def annulla(self):
        risposte, self.risposte = self.risposte, []
        for r in risposte:
            r.abort()
            r.deleteLater()


class Fonte:
    """Prende gli elenchi, una pagina alla volta. Un solo elenco attivo."""

    def __init__(self, finestra, rete):
        self.finestra, self.rete = finestra, rete
        self.proc = self.risposta = None
        self.giro = 0
        self.finito, self.occupato, self.account = True, False, ""

    def ferma(self):
        self.giro += 1
        self.finito = True
        if self.proc:
            self.proc.annulla()
            self.proc = None
        if self.risposta:
            self.risposta.abort()
            self.risposta = None

    def apri(self, tipo, valore, shorts, consegna, account=""):
        """tipo: "cerca" (testo), "liste" (indirizzi) o "account" (modo di account.py e canali)."""
        self.ferma()
        self.account = account
        self.tipo, self.valore, self.shorts, self.consegna = tipo, valore, shorts, consegna
        self.ripiego = self.riprovato = False
        self.pagina, self.seguito, self.finito, self.occupato = 0, None, False, False
        self.altri()

    def altri(self):
        if self.occupato or self.finito:
            return
        self.occupato = True
        self.pagina += 1
        if self.tipo == "cerca" and not self.ripiego:
            self._cerca()
            return
        giro = self.giro
        if self.tipo == "account":
            self.arrivate = 0
            self.proc = YtDlp(self.finestra, [os.path.join(QUI, "account.py"), accessi.percorso(self.account),
                                              *self.valore,
                                              *([self.seguito] if self.seguito else [])],
                              lambda r, e: self._account_finito(giro, e), sys.executable,
                              lambda r: self._account_pezzo(giro, r))
            return
        n = PAGINA
        if self.tipo == "cerca":
            indirizzi = [f"ytsearch{self.pagina * n}:{self.valore}"]
        else:
            if len(self.valore) > 1:
                n = 8
            indirizzi = self.valore
        self.proc = YtDlp(self.finestra, ["--flat-playlist", "-J", "-I",
                                          f"{(self.pagina - 1) * n + 1}:{self.pagina * n}", "--", *indirizzi],
                          lambda r, e: self._elenchi(giro, r, e))

    @staticmethod
    def _voce(e, r, shorts):
        return {"id": e["id"], "titolo": e.get("title") or "",
                "canale": e.get("channel") or r.get("channel") or "",
                "url_canale": e.get("channel_url") or r.get("channel_url") or "",
                "info": visualizzazioni(e.get("view_count")),
                "durata": "LIVE" if e.get("live_status") == "is_live" else durata(e.get("duration")),
                "shorts": shorts or "/shorts/" in (e.get("url") or "")}

    def _account_pezzo(self, giro, r):
        if giro == self.giro:
            if self.shorts:
                self.seguito = r.get("seguito")
            voci = [self._voce(e, r, self.shorts) for e in r["entries"]]
            self.consegna(voci, "", self.pagina == 1 and not self.arrivate)
            self.arrivate += len(voci)

    def _account_finito(self, giro, errore):
        if giro != self.giro:
            return
        self.proc = None
        self.occupato = False
        self.finito = not (self.shorts and self.seguito and self.arrivate)
        if not self.arrivate:
            self.consegna([], errore, self.pagina == 1)

    def _elenchi(self, giro, righe, errore):
        if giro != self.giro:
            return
        self.proc = None
        gruppi = []
        for r in righe:
            gruppi.append([self._voce(e, r, self.shorts) for e in r.get("entries") or []
                           if e and len(e.get("id") or "") == 11])
        # Un video per canale a turno, così un canale solo non riempie la pagina.
        misti = [g[i] for i in range(max(map(len, gruppi), default=0)) for g in gruppi if i < len(g)]
        self._consegna(misti, errore)

    def _cerca(self):
        base = "https://www.youtube.com/"
        if self.seguito:
            versione, gettone = self.seguito
            q = QNetworkRequest(QUrl(base + "youtubei/v1/search?prettyPrint=false"))
            q.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/json")
            corpo = json.dumps({"context": {"client": {"clientName": "WEB", "clientVersion": versione,
                                                       "hl": lingua(), "gl": PAESE}}, "continuation": gettone})
        else:
            cerca = bytes(QUrl.toPercentEncoding(self.valore)).decode()
            filtro = "EgIQCQ" if self.shorts else "EgIQAQ"
            q = QNetworkRequest(QUrl.fromEncoded(QByteArray(
                f"{base}results?search_query={cerca}&sp={filtro}%3D%3D&hl={lingua()}&gl={PAESE}".encode())))
            corpo = None
        q.setHeader(QNetworkRequest.KnownHeaders.UserAgentHeader, AGENTE)
        # Senza, YouTube risponde nella lingua del sistema e traduce anche i titoli.
        q.setRawHeader(b"Accept-Language", lingua().encode())
        # SOCS: risposta "rifiuta tutto" alla pagina dei cookie.
        q.setRawHeader(b"Cookie", f"SOCS=CAI; PREF=hl={lingua()}".encode())
        q.setTransferTimeout(15000)
        r = self.rete.post(q, corpo.encode()) if corpo else self.rete.get(q)
        self.risposta = r
        giro = self.giro
        r.finished.connect(lambda: self._trovati(giro, r))

    def _trovati(self, giro, r):
        r.deleteLater()
        if giro != self.giro:
            return
        self.risposta = None
        if r.error() != QNetworkReply.NetworkError.NoError:
            self._consegna([], r.errorString())
            return
        testo = bytes(r.readAll()).decode("utf-8", "replace")
        voci = []
        try:
            if self.seguito:
                versione, d = self.seguito[0], json.loads(testo)
            else:
                versione = re.search(r'"INNERTUBE_CLIENT_VERSION":"([^"]+)', testo).group(1)
                # YouTube sta passando dal primo modo di scrivere i dati nella pagina al secondo.
                inizio = re.search(r"""var ytInitialData = |<script\b[^>]*\bid=["']yt-initial-data["'][^>]*>\s*""",
                                   testo).end()
                d = json.JSONDecoder().raw_decode(testo, inizio)[0]
            for s in cerca_nodi(d, "shortsLockupViewModel"):
                ident = next((x.get("videoId") for x in cerca_nodi(s, "reelWatchEndpoint")), None)
                if not ident:
                    continue
                m = s.get("overlayMetadata") or {}
                voci.append({"id": ident, "titolo": (m.get("primaryText") or {}).get("content") or "Short",
                             "info": (m.get("secondaryText") or {}).get("content") or "",
                             "canale": "", "url_canale": "", "durata": "", "shorts": True})
            for v in cerca_nodi(d, "videoRenderer"):
                if not self.shorts and v.get("videoId"):
                    voci.append(self._video(v))
            gettoni = [c.get("token") for x in cerca_nodi(d, "continuationItemRenderer")
                       for c in cerca_nodi(x, "continuationCommand")]
            self.seguito = (versione, gettoni[-1]) if gettoni and gettoni[-1] else None
        except (AttributeError, ValueError, TypeError):
            voci, self.seguito = [], None
        if not voci and self.pagina == 1:
            if self.shorts:
                # Per gli Shorts yt-dlp non sa cercare: si riprova una volta.
                if self.riprovato:
                    self._consegna([], "")
                else:
                    self.riprovato = True
                    self._cerca()
                return
            # Pagina diversa dal solito: ci pensa yt-dlp, più lento ma aggiornato.
            self.ripiego, self.pagina, self.occupato = True, 0, False
            self.altri()
            return
        self._consegna(voci, "", ultimo=not self.seguito)

    @staticmethod
    def _video(v):
        def testo(n):
            n = n or {}
            return n.get("simpleText") or "".join(x.get("text", "") for x in n.get("runs") or [])
        chi = v.get("ownerText") or v.get("longBylineText") or {}
        canale = next((x.get("browseId") for x in cerca_nodi(chi, "browseEndpoint")), "")
        quante = testo(v.get("shortViewCountText")).replace("\xa0", " ")
        if quante and not re.search("[a-z]{5}", quante):
            quante += " " + T("visualizzazioni")
        return {"id": v["videoId"], "titolo": testo(v.get("title")), "canale": testo(chi),
                "url_canale": f"https://www.youtube.com/channel/{canale}" if canale else "",
                "info": " · ".join(x for x in (quante, testo(v.get("publishedTimeText"))) if x),
                "durata": testo(v.get("lengthText")) or "LIVE", "shorts": False}

    def _consegna(self, voci, errore, ultimo=False):
        self.occupato = False
        self.finito = ultimo or not voci
        self.consegna(voci, errore if not voci else "", self.pagina == 1)


class Elenco(QAbstractListModel):
    def __init__(self):
        super().__init__()
        self.voci, self.visti = [], set()

    def rowCount(self, _=QModelIndex()):
        return len(self.voci)

    def data(self, i, ruolo=Qt.ItemDataRole.DisplayRole):
        if ruolo == ROLE:
            return self.voci[i.row()]
        if ruolo in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.ToolTipRole):
            return self.voci[i.row()]["titolo"]

    def svuota(self):
        self.beginResetModel()
        self.voci, self.visti = [], set()
        self.endResetModel()

    def togli(self, riga):
        self.beginRemoveRows(QModelIndex(), riga, riga)
        self.visti.discard(self.voci.pop(riga)["id"])
        self.endRemoveRows()

    def aggiungi(self, voci):
        nuove = []
        for v in voci:
            if v["id"] not in self.visti:
                self.visti.add(v["id"])
                nuove.append(v)
        if nuove:
            n = len(self.voci)
            self.beginInsertRows(QModelIndex(), n, n + len(nuove) - 1)
            self.voci += nuove
            self.endInsertRows()


class Scheda(QStyledItemDelegate):
    """Disegna una scheda; le miniature si scaricano solo quando si vedono."""

    def __init__(self, vista, rete, stato):
        super().__init__(vista)
        self.vista, self.rete, self.stato = vista, rete, stato
        self.in_corso, self.fallite = set(), set()
        self.shorts = False
        self.larghezza = 260

    def immagine(self):
        w = self.larghezza - 16
        return QSize(w, w * 16 // 9 if self.shorts else w * 9 // 16)

    def sizeHint(self, *_):
        return QSize(self.larghezza, self.immagine().height() + 24
                     + self.vista.fontMetrics().height() * (3 if self.shorts else 4))

    def miniatura(self, ident):
        dim = self.immagine() * self.vista.devicePixelRatioF()
        chiave = f"{ident}/{dim.width()}x{dim.height()}"
        pix = QPixmapCache.find(chiave)
        if pix and not pix.isNull():
            return pix
        if chiave not in self.in_corso and chiave not in self.fallite:
            self.in_corso.add(chiave)
            nomi = ["oardefault" if self.shorts else "mqdefault" if dim.width() <= 330 else "hqdefault",
                    "hqdefault" if self.shorts else "mqdefault"]
            self._scarica(ident, chiave, dim, nomi)
        return None

    def _scarica(self, ident, chiave, dim, nomi):
        r = self.rete.get(QNetworkRequest(QUrl(f"https://i.ytimg.com/vi/{ident}/{nomi[0]}.jpg")))

        def arrivata():
            r.deleteLater()
            img = QImage()
            if r.error() == QNetworkReply.NetworkError.NoError:
                img.loadFromData(r.readAll())
            if img.isNull():
                if len(nomi) > 1:
                    self._scarica(ident, chiave, dim, nomi[1:])
                else:
                    self.in_corso.discard(chiave)
                    self.fallite.add(chiave)
                return
            img = img.scaled(dim, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                             Qt.TransformationMode.SmoothTransformation)
            img = img.copy((img.width() - dim.width()) // 2, (img.height() - dim.height()) // 2,
                           dim.width(), dim.height())
            QPixmapCache.insert(chiave, QPixmap.fromImage(img))
            self.in_corso.discard(chiave)
            self.vista.viewport().update()
        r.finished.connect(arrivata)

    def zona_dopo(self, rett):
        """L'orologio in alto a destra, che appare passando sulla scheda."""
        return QRect(rett.left() + self.immagine().width() - 30, rett.top() + 15, 32, 32)

    def copertina(self, p, v, q):
        forma = QPainterPath()
        forma.addRoundedRect(q, 9, 9)
        p.setClipPath(forma)
        p.fillRect(q, QColor("#2b2b31"))
        pix = self.miniatura(v["id"])
        if pix:
            p.drawPixmap(q, pix)
        visto = self.stato.avanzamento(v["id"])
        if visto:
            p.fillRect(QRect(q.left(), q.bottom() - 3, q.width(), 4), QColor(255, 255, 255, 90))
            p.fillRect(QRect(q.left(), q.bottom() - 3, max(4, int(q.width() * visto)), 4), self.stato.colore())
        p.setClipping(False)
        if v.get("durata"):
            largo = p.fontMetrics().horizontalAdvance(v["durata"]) + 12
            e = QRect(q.right() - largo - 5, q.bottom() - 28, largo, 21)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#d32f2f") if v["durata"] == "LIVE" else QColor(0, 0, 0, 200))
            p.drawRoundedRect(e, 4, 4)
            p.setPen(QColor("white"))
            p.drawText(e, Qt.AlignmentFlag.AlignCenter, v["durata"])

    def testo(self, p, testo, x, y, largo, righe):
        """Scrive il testo a capo su al massimo `righe` righe; restituisce la y finale."""
        fm = p.fontMetrics()
        parole = senza_emoji(testo).split()
        for n in range(righe):
            if not parole:
                break
            riga = ""
            while parole and n < righe - 1 and fm.horizontalAdvance((riga + " " + parole[0]).strip()) <= largo:
                riga = (riga + " " + parole.pop(0)).strip()
            if n == righe - 1 or not riga:
                riga, parole = " ".join(parole), []
            p.drawText(QRect(x, y, largo, fm.height()), Qt.AlignmentFlag.AlignVCenter,
                       fm.elidedText(riga, Qt.TextElideMode.ElideRight, largo))
            y += fm.height()
        return y

    def paint(self, p, opz, indice):
        v = indice.data(ROLE)
        p.save()
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        if opz.state & (QStyle.StateFlag.State_MouseOver | QStyle.StateFlag.State_Selected):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#26262b"))
            p.drawRoundedRect(opz.rect.adjusted(1, 1, -1, -1), 12, 12)
        q = QRect(opz.rect.topLeft(), self.immagine()).translated(8, 8)
        self.copertina(p, v, q)
        dopo = self.stato.salvato(v["id"])
        if dopo or opz.state & QStyle.StateFlag.State_MouseOver:
            z = self.zona_dopo(opz.rect)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(self.stato.colore() if dopo else QColor(0, 0, 0, 190))
            p.drawEllipse(z)
            p.setPen(QPen(QColor("#17171a") if dopo else QColor("white"), 1.8))
            c = z.center()
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(c, 9, 9)
            p.drawLine(c, c - QPoint(0, 5))
            p.drawLine(c, c + QPoint(4, 2))
        p.setPen(QColor("#f2f2f2"))
        y = self.testo(p, v["titolo"], q.left(), q.bottom() + 7, q.width(), 2)
        p.setPen(QColor("#a0a0a8"))
        for riga in ([v.get("info")] if self.shorts else [v.get("canale"), v.get("info")]):
            y = self.testo(p, riga or "", q.left(), y, q.width(), 1)
        p.restore()


class Riga(Scheda):
    """La scheda bassa e larga dell'elenco accanto al video."""

    def immagine(self):
        alta = max(84, self.vista.fontMetrics().height() * 4)
        return QSize(alta * 16 // 9, alta)

    def sizeHint(self, *_):
        return QSize(200, self.immagine().height() + 14)

    def paint(self, p, opz, indice):
        v = indice.data(ROLE)
        p.save()
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        attuale = self.stato.voce and self.stato.voce["id"] == v["id"]
        if attuale or opz.state & QStyle.StateFlag.State_MouseOver:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#34343c" if attuale else "#26262b"))
            p.drawRoundedRect(opz.rect.adjusted(2, 1, -2, -1), 10, 10)
        q = QRect(opz.rect.topLeft() + QPoint(8, 7), self.immagine())
        self.copertina(p, v, q)
        x = q.right() + 11
        largo = opz.rect.right() - x - 6
        p.setPen(self.stato.colore() if attuale else QColor("#f2f2f2"))
        y = self.testo(p, v["titolo"], x, q.top(), largo, 2 if v.get("canale") and v.get("info") else 3)
        p.setPen(QColor("#a0a0a8"))
        for riga in (v.get("canale"), v.get("info")):
            y = self.testo(p, riga or "", x, y, largo, 1)
        p.restore()


class Griglia(QListView):
    def __init__(self, rete, stato):
        super().__init__()
        self.setViewMode(QListView.ViewMode.IconMode)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setMovement(QListView.Movement.Static)
        self.setUniformItemSizes(True)
        self.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.setMouseTracking(True)
        self.verticalScrollBar().setSingleStep(40)
        self.modello = Elenco()
        self.carica = False
        self.setModel(self.modello)
        self.scheda = Scheda(self, rete, stato)
        self.setItemDelegate(self.scheda)

    def imposta(self, shorts):
        self.scheda.shorts = shorts
        self.disponi()

    def disponi(self):
        largo = self.viewport().width() - 2
        # Su uno schermo grande schede più grandi, non solo di più.
        minimo, massimo, quante = (190, 290, 8) if self.scheda.shorts else (270, 430, 5)
        colonne = max(1, largo // max(minimo, min(massimo, largo // quante)))
        self.scheda.larghezza = largo // colonne
        self.setGridSize(self.scheda.sizeHint())

    def paintEvent(self, e):
        super().paintEvent(e)
        if not self.carica or self.modello.voci:
            return
        # Sagome grigie al posto delle schede, finché non arrivano.
        p = QPainter(self.viewport())
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#222227"))
        passo, img = self.gridSize(), self.scheda.immagine()
        for y in range(0, self.viewport().height(), passo.height()):
            for x in range(0, self.viewport().width() - passo.width() + 4, passo.width()):
                p.drawRoundedRect(x + 8, y + 8, img.width(), img.height(), 9, 9)
                p.drawRoundedRect(x + 8, y + img.height() + 18, img.width() * 4 // 5, 13, 5, 5)
                p.drawRoundedRect(x + 8, y + img.height() + 40, img.width() // 2, 13, 5, 5)

    def resizeEvent(self, e):
        self.disponi()
        super().resizeEvent(e)


class Lettore(QWidget):
    """mpv dentro un riquadro, comandato con il suo canale JSON."""

    def __init__(self, evento):
        super().__init__()
        if not WINDOWS:     # su Windows il riquadro nativo nasce al primo video, con winId()
            self.setAttribute(Qt.WidgetAttribute.WA_NativeWindow)
            self.setAttribute(Qt.WidgetAttribute.WA_DontCreateNativeAncestors)
        self.setStyleSheet("background:black")
        self.evento = evento
        self.proc = self.presa = None
        self.coda, self.tentativi = [], 0

    def avvia(self, volume, colore, regole):
        if self.proc:
            return
        self.cartella = tempfile.mkdtemp(prefix="palvideo-", dir=os.environ.get("XDG_RUNTIME_DIR"))
        canale = rf"\\.\pipe\{os.path.basename(self.cartella)}" if WINDOWS else os.path.join(self.cartella, "mpv")
        self.proc = p = QProcess(self)
        p.setStandardOutputFile(QProcess.nullDevice())
        p.setStandardErrorFile(QProcess.nullDevice())
        p.finished.connect(lambda *_: self._morto(p))
        p.errorOccurred.connect(lambda e: e == QProcess.ProcessError.FailedToStart and self._morto(p))
        p.start("mpv", ["--no-config", "--idle=yes", "--force-window=yes", f"--wid={int(self.winId())}",
                        f"--input-ipc-server={canale}", f"--input-conf={os.path.join(QUI, 'tasti.conf')}",
                        "--ytdl=no", "--audio-fallback-to-null=yes", "--vo=gpu", "--keep-open=yes",
                        "--demuxer-max-bytes=48MiB", "--demuxer-max-back-bytes=16MiB",
                        "--osd-bar=no", "--osd-font-size=24", f"--osd-font={QFontInfo(QApplication.font()).family()}",
                        f"--sub-font={QFontInfo(QApplication.font()).family()}", "--volume-max=100", f"--volume={volume}",
                        *(f"--{k}={v}" for k, v in regole.items()),
                        "--osc=no", f"--script={os.path.join(QUI, 'comandi.lua')}",
                        f"--script-opts=palvideo-colore={colore[5:7]}{colore[3:5]}{colore[1:3]}"
                        + ("" if lingua() == "it" else ",palvideo-virgola=no")])
        self.presa = QLocalSocket(self)
        self.presa.connected.connect(self._collegato)
        self.presa.readyRead.connect(self._leggi)
        self.tentativi = 0
        self._collega(self.presa, canale)

    def _collega(self, presa, canale):
        if presa is not self.presa or presa.state() == QLocalSocket.LocalSocketState.ConnectedState:
            return
        self.tentativi += 1
        if self.tentativi > 200:
            self.evento("errore", T("mpv non risponde."))
            return
        presa.abort()
        presa.connectToServer(canale)
        QTimer.singleShot(50, lambda: self._collega(presa, canale))

    def _collegato(self):
        for i, nome in enumerate(("fullscreen", "volume", "vo-configured", "pause"), 1):
            self._scrivi(["observe_property", i, nome])
        coda, self.coda = self.coda, []
        for c in coda:
            self._scrivi(c)

    def _scrivi(self, comando):
        self.presa.write(json.dumps({"command": comando}).encode() + b"\n")

    def comando(self, *c):
        if self.presa and self.presa.state() == QLocalSocket.LocalSocketState.ConnectedState:
            self._scrivi(list(c))
        elif self.proc:
            self.coda.append(list(c))

    def _leggi(self):
        while self.presa and self.presa.canReadLine():
            try:
                m = json.loads(bytes(self.presa.readLine()))
            except ValueError:
                continue
            if m.get("event") == "property-change":
                self.evento(m["name"], m.get("data"))
            elif m.get("event") == "client-message" and m.get("args"):
                self.evento("messaggio", m["args"])
            elif m.get("event") == "file-loaded":
                self.evento("aperto", None)
            elif m.get("event") == "end-file" and m.get("reason") == "error":
                self.evento("errore", T("Il video non si apre: ") + str(m.get("file_error", "")))

    def _morto(self, p):
        if p is self.proc:
            self.chiudi()
            self.evento("chiuso", None)

    def chiudi(self):
        p, self.proc = self.proc, None
        self.coda = []
        if self.presa:
            if self.presa.state() == QLocalSocket.LocalSocketState.ConnectedState:
                self._scrivi(["quit"])
                self.presa.flush()
            self.presa.abort()
            self.presa.deleteLater()
            self.presa = None
        if p:
            if p.state() != QProcess.ProcessState.NotRunning:
                if not WINDOWS:
                    p.terminate()
                if not p.waitForFinished(1500):
                    p.kill()
                    p.waitForFinished(500)
            p.deleteLater()
            shutil.rmtree(self.cartella, ignore_errors=True)


class Finestra(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PalVideo")
        schermo = QApplication.primaryScreen().availableGeometry()
        # Le scritte crescono con lo schermo: a 1440p quelle da 1080p sono minuscole.
        self.scala = k = max(1, min(1.6, schermo.height() / 1040))
        self.resize(min(schermo.width(), int(1280 * k)), min(schermo.height(), int(800 * k)))
        self.dati = carica_dati()
        self.voce = None
        self.in_pausa = self.sospeso = False
        self.da = self.punto = 0        # da dove far ripartire il video, e dove è arrivato
        self.lingue_scelte = {}         # la lingua scelta per un video solo
        self.piace, self.mette_piace, self.legge_piace = {}, None, None
        self.attesa_piace = QTimer(self, singleShot=True, interval=2500)
        self.attesa_piace.timeout.connect(self.leggi_piace)
        self.accesso = None
        imposta_lingua(self.dati["lingua"] or QLocale.system().name())
        self.carattere = scegli_carattere(QApplication.instance())
        self.traduci_qt()
        self.ytdlp = prepara_ytdlp()
        self.visti = {v["id"]: v for v in self.dati["cronologia"]}
        self.rete = QNetworkAccessManager(self)
        self.fonte = Fonte(self, self.rete)
        self.risolti, self.risolvo = {}, {}
        self.riga = -1
        self.voce = None
        self.riprove = 0
        self.in_uso = {}
        self.ultimo_salto = 0
        self.era_massima = False
        self.scheda_attuale = 0
        # Ultimi elenchi visti: compaiono subito, mentre arrivano quelli nuovi.
        self.elenchi = {}
        self.shorts_pronti = False
        try:
            with open(MEMORIA, encoding="utf-8") as f:
                self.elenchi = dict(json.load(f))
        except (OSError, ValueError, TypeError):
            pass
        self.sosta = QTimer(self, interval=180, singleShot=True)
        self.sosta.timeout.connect(self.prepara)

        # In alto: nome, ricerca, qualità, account, menu.
        self.barra = QWidget(objectName="barra")
        b = QHBoxLayout(self.barra)
        b.setContentsMargins(16, 10, 12, 10)
        b.setSpacing(8)
        self.nome = QLabel(objectName="nome", textFormat=Qt.TextFormat.RichText)
        self.nome.setFixedWidth(int(150 * k))
        b.addWidget(self.nome)
        b.addStretch(1)
        self.campo = QLineEdit(placeholderText=T("Cerca o incolla un link di YouTube"), clearButtonEnabled=True)
        self.campo.setMaximumWidth(int(620 * k))
        self.campo.returnPressed.connect(self.cerca)
        self.campo.textEdited.connect(lambda: self.attesa.start())
        self.attesa = QTimer(self, interval=220, singleShot=True)
        self.attesa.timeout.connect(self.suggerisci)
        self.idee = QStringListModel(self)
        completa = QCompleter(self.idee, self)
        completa.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
        completa.activated.connect(lambda _: QTimer.singleShot(0, self.cerca))
        self.campo.setCompleter(completa)
        b.addWidget(self.campo, 6)
        b.addStretch(1)
        self.scelta = QComboBox(toolTip=T("Qualità massima"))
        for q in QUALITA:
            self.scelta.addItem(q + "p", q)
        self.scelta.setCurrentIndex(QUALITA.index(self.dati["qualita"]))
        self.scelta.currentIndexChanged.connect(self.qualita_in_alto)
        b.addWidget(self.scelta)
        self.novita = None
        self.tasto_novita = QPushButton(objectName="forte", visible=False)
        self.tasto_novita.clicked.connect(self.installa_novita)
        b.addWidget(self.tasto_novita)
        self.tasto_account = QPushButton()
        self.tasto_account.clicked.connect(self.cambia_account)
        b.addWidget(self.tasto_account)
        self.tasto_menu = QPushButton(toolTip=T("Impostazioni"), objectName="tondo")
        self.tasto_menu.setIcon(icona("menu", "#ececef"))
        self.tasto_menu.setIconSize(QSize(int(20 * k), int(20 * k)))
        self.tasto_menu.clicked.connect(self.apri_impostazioni)
        b.addWidget(self.tasto_menu)

        # A sinistra: le sezioni.
        self.lato = QWidget(objectName="lato")
        self.lato.setFixedWidth(int(178 * k))
        l = QVBoxLayout(self.lato)
        l.setContentsMargins(10, 12, 10, 12)
        l.setSpacing(4)
        self.gruppo = QButtonGroup(self)
        for i, (nome, _) in enumerate(SCHEDE):
            t = QPushButton(T(nome), checkable=True, objectName="scheda")
            t.setIconSize(QSize(int(20 * k), int(20 * k)))
            self.gruppo.addButton(t, i)
            l.addWidget(t)
        l.addStretch(1)
        self.gruppo.button(0).setChecked(True)
        self.gruppo.idClicked.connect(self.cambia_scheda)
        self.gruppo.idToggled.connect(self.colora_scheda)

        # Al centro: categorie ed elenco.
        self.categorie = QWidget()
        c = QHBoxLayout(self.categorie)
        c.setContentsMargins(8, 10, 8, 6)
        c.setSpacing(8)
        self.pillole = []
        for nome, ricerca in ((T(n), T(r)) for n, r in CATEGORIE):
            t = QPushButton(nome, checkable=True, objectName="pillola")
            t.clicked.connect(lambda _, x=ricerca: self.apri_categoria(x))
            self.pillole.append((t, ricerca))
            c.addWidget(t)
        c.addStretch(1)
        # Non impone una larghezza minima alla finestra: se è stretta le ultime si tagliano.
        c.setSizeConstraint(QHBoxLayout.SizeConstraint.SetNoConstraint)
        self.categorie.setMinimumWidth(0)
        self.categorie.setFixedHeight(int(54 * k))
        self.intestazione = QLabel(objectName="intestazione")

        self.griglia = Griglia(self.rete, self)
        self.griglia.clicked.connect(self.cliccata)
        self.griglia.entered.connect(self.sopra)
        self.griglia.activated.connect(lambda i: self.pagine.currentIndex() == 0
                                       and self.griglia.hasFocus() and not self.preme_mouse() and self.apri_riga(i.row()))
        self.griglia.verticalScrollBar().valueChanged.connect(self.forse_altri)
        self.griglia.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.griglia.customContextMenuRequested.connect(self.menu_scheda)
        self.stato = QLabel(objectName="stato", alignment=Qt.AlignmentFlag.AlignCenter, wordWrap=True)

        elenco = QWidget()
        e = QVBoxLayout(elenco)
        e.setContentsMargins(8, 0, 0, 0)
        e.setSpacing(0)
        for w in (self.categorie, self.intestazione, self.stato):
            e.addWidget(w)
        e.addWidget(self.griglia, 1)

        # Il lettore, con sotto titolo e pulsanti e a destra i prossimi video.
        self.lettore = Lettore(self.da_mpv)
        self.sotto = QWidget(objectName="barra")
        s = QHBoxLayout(self.sotto)
        s.setContentsMargins(12, 9, 12, 9)
        s.setSpacing(8)
        indietro = QPushButton(T("← Indietro"), toolTip="Esc")
        indietro.clicked.connect(self.torna)
        s.addWidget(indietro)
        s.addSpacing(6)
        scritte = QVBoxLayout()
        scritte.setSpacing(1)
        self.titolo = QLabel(textFormat=Qt.TextFormat.PlainText)
        self.dettagli = QLabel(textFormat=Qt.TextFormat.PlainText, objectName="dettagli")
        for w in (self.titolo, self.dettagli):
            w.setMinimumWidth(50)
            scritte.addWidget(w)
        s.addLayout(scritte, 1)
        self.del_canale = QPushButton(toolTip=T("Altri video di questo canale"))
        self.del_canale.clicked.connect(self.apri_canale)
        self.segui = QPushButton(T("Segui"), objectName="forte")
        self.segui.clicked.connect(self.cambia_segui)
        self.tasto_piace = QPushButton(toolTip=T("Mette o toglie il tuo «Mi piace» su YouTube"))
        self.tasto_piace.clicked.connect(self.cambia_piace)
        self.tasto_dopo = QPushButton(toolTip=T("Aggiungi a Guarda dopo o toglilo"))
        self.tasto_dopo.clicked.connect(lambda: self.cambia_dopo(self.voce))
        self.prec = QPushButton("↑", toolTip=T("Short precedente"))
        self.succ = QPushButton("↓", toolTip=T("Short successivo"))
        self.prec.clicked.connect(lambda: self.salta(-1))
        self.succ.clicked.connect(lambda: self.salta(1))
        self.tasto_lato = QPushButton(T("Elenco"), checkable=True, checked=True, objectName="pillola",
                                      toolTip=T("Mostra o nasconde i prossimi video"))
        self.tasto_lato.toggled.connect(lambda _: self.aggiorna_accanto())
        self.tasto_commenti = QPushButton(T("Commenti"), checkable=True, objectName="pillola",
                                          toolTip=T("Mostra o nasconde i commenti"))
        self.tasto_commenti.toggled.connect(lambda _: self.aggiorna_accanto())
        for w in (self.del_canale, self.segui, self.tasto_piace, self.tasto_dopo, self.tasto_commenti, self.prec,
                  self.succ, self.tasto_lato):
            s.addWidget(w)

        self.accanto = QWidget(objectName="lato")
        self.accanto.setFixedWidth(int(370 * k))
        a = QVBoxLayout(self.accanto)
        a.setContentsMargins(6, 8, 0, 0)
        riga = QHBoxLayout()
        self.gruppo_lato = QButtonGroup(self)
        for i, nome in enumerate((T("Prossimi"), T("Descrizione"), T("Commenti"))):
            t = QPushButton(nome, checkable=True, checked=not i, objectName="pillola")
            self.gruppo_lato.addButton(t, i)
            riga.addWidget(t)
        riga.addStretch(1)
        a.addLayout(riga)
        self.prossimi = QListView()
        self.prossimi.setModel(self.griglia.modello)
        self.prossimi.setItemDelegate(Riga(self.prossimi, self.rete, self))
        self.prossimi.setMouseTracking(True)
        self.prossimi.setUniformItemSizes(True)
        self.prossimi.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.prossimi.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.prossimi.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.prossimi.entered.connect(self.sopra)
        self.prossimi.clicked.connect(lambda i: self.apri_riga(i.row()))
        self.prossimi.verticalScrollBar().valueChanged.connect(self.forse_altri)
        self.descrizione = QPlainTextEdit(readOnly=True)
        self.descrizione.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        fogli = QStackedWidget()
        fogli.addWidget(self.prossimi)
        fogli.addWidget(self.descrizione)
        self.commenti = commenti.Commenti(self.rete, AGENTE, PAESE, senza_emoji, k)
        self.scrivi = commenti.Scrivi()
        self.commenti.rispondi.connect(self.scrivi.rispondi)
        self.scrivi.collega.connect(self.cambia_account)
        self.scrivi.pubblica.connect(self.pubblica)
        foglio = QWidget(objectName="commento")
        c = QVBoxLayout(foglio)
        c.setContentsMargins(0, 0, 0, 0)
        c.setSpacing(0)
        c.addWidget(self.scrivi)
        c.addWidget(self.commenti, 1)
        fogli.addWidget(foglio)
        self.fogli = fogli
        self.gruppo_lato.idClicked.connect(lambda _: self.aggiorna_accanto())
        a.addWidget(fogli, 1)

        guarda = QWidget()
        g = QVBoxLayout(guarda)
        g.setContentsMargins(0, 0, 0, 0)
        g.setSpacing(0)
        alto = QHBoxLayout()
        alto.setSpacing(0)
        alto.addWidget(self.lettore, 1)
        alto.addWidget(self.accanto)
        g.addLayout(alto, 1)
        g.addWidget(self.sotto)

        self.pagine = QStackedWidget()
        self.pagine.addWidget(elenco)
        self.pagine.addWidget(guarda)
        tutto = QVBoxLayout(self)
        tutto.setContentsMargins(0, 0, 0, 0)
        tutto.setSpacing(0)
        tutto.addWidget(self.barra)
        centro = QHBoxLayout()
        centro.setSpacing(0)
        centro.addWidget(self.lato)
        centro.addWidget(self.pagine, 1)
        tutto.addLayout(centro, 1)
        for w in self.findChildren(QPushButton):
            w.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.applica_colore()
        QApplication.instance().installEventFilter(self)
        self.aggiorna_account()
        self.cambia_scheda(0)

    @staticmethod
    def traduci_qt():
        """I testi che scrive Qt, come il menu delle caselle di testo."""
        app = QApplication.instance()
        if getattr(app, "testi_qt", None):
            app.removeTranslator(app.testi_qt)
        app.testi_qt = QTranslator(app)
        if lingua() == "it" and app.testi_qt.load("qtbase_it", QLibraryInfo.path(
                QLibraryInfo.LibraryPath.TranslationsPath)):
            app.installTranslator(app.testi_qt)

    # --- elenchi ---------------------------------------------------------
    def cambia_scheda(self, n, ricerca=""):
        # Ripremere la scheda già aperta torna alla sua pagina iniziale.
        if n == self.scheda_attuale and self.sender() is self.gruppo:
            self.campo.clear()
            self.dati["ultime"].pop(str(n), None)
        self.scheda_attuale = n
        testo = self.campo.text().strip()
        account = self.dati["account"]
        fine = "/shorts" if n == 1 else "/videos"
        canali = [c["url"] + fine for c in self.dati["canali"]]
        self.categorie.setVisible(n < 2)
        self.intestazione.setVisible(n >= 2)
        self.intestazione.setText(T(SCHEDE[n][0]))
        scelta = ricerca or testo
        for t, x in self.pillole:
            t.setChecked(x == scelta)
        if n >= 2:
            self.campo.clear()
        if ricerca:
            self.mostra("cerca", ricerca, n == 1)
        elif n >= 3:
            self.mostra_locale()
        elif n == 2:
            if account or canali:
                if account:
                    self.mostra("account", ["seguiti", *canali], False, account)
                else:
                    self.mostra("liste", canali, False)
            else:
                self.torna()
                self.fonte.ferma()
                self.griglia.carica = False
                self.griglia.modello.svuota()
                self.scrivi_stato(T("Non segui ancora nessun canale: apri un video e premi «Segui», "
                                    "oppure collega il tuo account."))
        elif testo and not id_da_link(testo):
            self.dati["ultime"][str(n)] = testo
            self.mostra("cerca", testo, n == 1)
        elif account:
            self.mostra("account", ["shorts" if n == 1 else "home"], n == 1, account)
        elif n == 1 and canali:
            self.mostra("liste", canali, True)
        else:
            # Senza account "Per te" parte dall'ultima ricerca fatta.
            self.mostra("cerca", self.dati["ultime"].get(str(n)) or T(SHORTS_INIZIALI if n else VIDEO_INIZIALI),
                        n == 1)

    def apri_categoria(self, ricerca):
        self.campo.clear()
        self.cambia_scheda(self.gruppo.checkedId(), ricerca)

    def mostra_locale(self):
        dopo = self.gruppo.checkedId() == 3
        voci = self.dati["dopo"] if dopo else self.dati["cronologia"]
        self.griglia.carica = False
        self.torna()
        self.fonte.ferma()
        self.griglia.modello.svuota()
        self.griglia.imposta(False)
        self.griglia.modello.aggiungi([dict(v) for v in voci])
        self.scrivi_stato("" if voci else T("Passa il mouse su un video e premi l'orologio: lo ritrovi qui.")
                          if dopo else T("Qui trovi i video che guardi, e riprendi da dove eri rimasto."))

    def suggerisci(self):
        testo = self.campo.text().strip()
        if len(testo) < 2 or "://" in testo or id_da_link(testo):
            self.idee.setStringList([])
            return
        q = bytes(QUrl.toPercentEncoding(testo)).decode()
        r = self.rete.get(QNetworkRequest(QUrl.fromEncoded(QByteArray(
            f"https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&hl={lingua()}&oe=utf-8&q={q}"
            .encode()))))

        def arrivati():
            r.deleteLater()
            try:
                idee = [x for x in json.loads(bytes(r.readAll()).decode("utf-8", "replace"))[1] if isinstance(x, str)]
            except (ValueError, IndexError, TypeError):
                return
            if self.campo.hasFocus() and self.campo.text().strip() == testo:
                self.idee.setStringList(idee[:8])
                self.campo.completer().complete()
        r.finished.connect(arrivati)

    # --- aspetto e impostazioni -------------------------------------------
    def colore(self):
        return QColor(COLORI.get(self.dati["colore"], COLORI["Blu"]))

    def applica_colore(self):
        c = self.colore().name()
        stile = re.sub(r"font-size:(\d+)px", lambda m: f"font-size:{round(int(m[1]) * self.scala)}px", STILE)
        emoji = f',"{self.commenti.emoji}"' if self.commenti.emoji else ""
        for segno, valore in (("@COLORE@", c), ("@CARATTERE@", self.carattere), ("@EMOJI@", emoji),
                              ("@QUI@", QUI.replace("\\", "/"))):
            stile = stile.replace(segno, valore)
        QApplication.instance().setStyleSheet(stile)
        self.nome.setText(f'Pal<span style="color:{c}">Video</span>')
        for b in self.gruppo.buttons():
            self.colora_scheda(self.gruppo.id(b), b.isChecked())

    def colora_scheda(self, n, attiva):
        self.gruppo.button(n).setIcon(icona(SCHEDE[n][1], self.colore().name() if attiva else "#c8c8ce"))

    def apri_impostazioni(self):
        d = Impostazioni(self, QUALITA, COLORI, VERSIONE, DA_LAUNCHER)
        d.exec()
        d.deleteLater()

    def imposta(self, chiave, valore):
        self.dati[chiave] = valore
        salva_dati(self.dati)

    def cambia_lingua(self, codice):
        """Rifà la finestra nella lingua scelta."""
        if codice == self.dati["lingua"]:
            return
        self.dati["lingua"] = codice
        self.elenchi.clear()        # i titoli e i tempi degli elenchi erano nell'altra lingua
        self.salva_tutto()
        QApplication.instance().removeEventFilter(self)
        nuova = Finestra()
        nuova.setGeometry(self.geometry())
        nuova.showMaximized() if self.isMaximized() else nuova.show()
        QApplication.instance().finestra = nuova
        self.fonte.ferma()
        self.torna()
        self.hide()
        self.deleteLater()

    # --- aggiornamenti ------------------------------------------------------
    def scarica(self, url, poi, fallito):
        q = QNetworkRequest(QUrl(url))
        q.setHeader(QNetworkRequest.KnownHeaders.UserAgentHeader, "PalVideo")
        q.setTransferTimeout(30000)
        r = self.rete.get(q)

        def finito():
            r.deleteLater()
            if r.error() != QNetworkReply.NetworkError.NoError:
                fallito(T("Non riesco a scaricare l'aggiornamento: ") + r.errorString())
            else:
                poi(bytes(r.readAll()))
        r.finished.connect(finito)

    def controllo_automatico(self):
        """Una volta al giorno: yt-dlp si aggiorna da solo, PalVideo lo propone."""
        if self.dati["aggiorna"] and abs(time.time() - self.dati["controllo"]) > 20 * 3600:
            self.dati["controllo"] = int(time.time())
            salva_dati(self.dati)
            if not DA_LAUNCHER:
                self.cerca_aggiornamenti(lambda _: None)
            self.aggiorna_ytdlp(lambda _: None)

    def cerca_aggiornamenti(self, avviso=None):
        avviso = avviso or (lambda testo: QMessageBox.information(self, "PalVideo", testo))

        def arrivato(corpo):
            try:
                d = json.loads(corpo)
                versione = d["tag_name"].lstrip("v")
                if not re.fullmatch(r"\d+(\.\d+){1,3}", versione):
                    raise ValueError
                file = next((f for f in d["assets"] if f["name"] == f"PalVideo-{versione}-update-r{PACCHETTO}.zip"), None)
                url, impronta = (file["browser_download_url"], file["digest"]) if file else ("", "")
            except (ValueError, KeyError, TypeError, AttributeError):
                avviso(T("La risposta di GitHub non è quella prevista."))
                return
            if numeri(versione) <= numeri(VERSIONE):
                avviso(T("PalVideo è già aggiornato ({}).").format(VERSIONE))
                return
            self.novita = (versione, url, impronta)
            self.tasto_novita.setText(T("Aggiorna alla {}").format(versione))
            self.tasto_novita.show()
            avviso(T("C'è PalVideo {}: premi il pulsante in alto per aggiornare.").format(versione))
        self.scarica(NOVITA, arrivato, avviso)

    def installa_novita(self):
        """Il primo clic scarica, il secondo riavvia. Se cambiano anche le librerie serve il pacchetto intero."""
        versione, url, impronta = self.novita
        if not url:
            QDesktopServices.openUrl(QUrl(PAGINA_VERSIONI))
            return
        if url == "pronto":
            self.riavvia()
            return

        def fallito(testo):
            self.tasto_novita.setEnabled(True)
            self.tasto_novita.setText(T("Aggiorna alla {}").format(versione))
            QMessageBox.warning(self, "PalVideo", testo)

        def arrivato(corpo):
            try:
                if "sha256:" + hashlib.sha256(corpo).hexdigest() != impronta:
                    raise ValueError
                scrivi_programma(versione, corpo)
            except (ValueError, zipfile.BadZipFile):
                fallito(T("Il file scaricato è rovinato: riprova."))
                return
            except OSError as e:
                fallito(str(e))
                return
            self.novita = (versione, "pronto", "")
            self.tasto_novita.setEnabled(True)
            self.tasto_novita.setText(T("Riavvia per aggiornare"))
        self.tasto_novita.setEnabled(False)
        self.tasto_novita.setText(T("Scarico…"))
        self.scarica(url, arrivato, fallito)

    def riavvia(self):
        self.close()
        for nome in ("PALVIDEO_BASE", "PALVIDEO_LINGUA"):
            os.environ.pop(nome, None)
        if WINDOWS:
            QProcess.startDetached(os.path.join(BASE, "PalVideo.exe"), [], BASE)
            QApplication.quit()
        else:
            # Prende il posto di questo processo: così restano aperti la sandbox di Flatpak e l'AppImage.
            os.execv(sys.executable, [sys.executable, os.path.join(BASE, "palvideo.py")])

    def aggiorna_ytdlp(self, avviso=None):
        """yt-dlp apre i video: va aggiornato quando YouTube cambia. Arriva da PyPI, con controllo SHA-256."""
        if not callable(avviso):
            def avviso(testo):
                QMessageBox.information(self, "yt-dlp", testo)

        def elenco(corpo):
            try:
                d = json.loads(corpo)
                versione = d["info"]["version"]
                ruota = next(u for u in d["urls"] if u["packagetype"] == "bdist_wheel")
                url, impronta = ruota["url"], ruota["digests"]["sha256"]
            except (ValueError, KeyError, StopIteration):
                avviso(T("La risposta di PyPI non è quella prevista."))
                return
            if numeri(versione) <= numeri(self.ytdlp):
                avviso(T("yt-dlp è già aggiornato ({}).").format(self.ytdlp))
                return
            self.scarica(url, lambda dati: salva(versione, impronta, dati), avviso)

        def salva(versione, impronta, dati):
            if hashlib.sha256(dati).hexdigest() != impronta or not re.fullmatch(r"[\d.]+", versione):
                avviso(T("Il file scaricato è rovinato: riprova."))
                return
            os.makedirs(AGGIUNTE, exist_ok=True)
            destinazione = os.path.join(AGGIUNTE, f"yt_dlp-{versione}.zip")
            with open(destinazione + ".tmp", "wb") as f:
                f.write(dati)
            os.replace(destinazione + ".tmp", destinazione)
            self.ytdlp = prepara_ytdlp()
            avviso(T("yt-dlp aggiornato alla versione {}.").format(versione))
        self.scarica("https://pypi.org/pypi/yt-dlp/json", elenco, avviso)

    def cancella_cronologia(self):
        if QMessageBox.question(self, T("Cronologia"), T("Cancello la cronologia di PalVideo? Non si può annullare.")
                                ) == QMessageBox.StandardButton.Yes:
            self.dati["cronologia"].clear()
            self.visti.clear()
            salva_dati(self.dati)
            if self.gruppo.checkedId() == 4 and not self.voce:
                self.mostra_locale()

    # --- cronologia e guarda dopo -----------------------------------------
    def avanzamento(self, ident):
        v = self.visti.get(ident)
        return min(1, v.get("pos", 0) / v["dur"]) if v and v.get("dur") else 0

    def salvato(self, ident):
        return any(v["id"] == ident for v in self.dati["dopo"])

    def ricorda(self, voce):
        """Mette il video in cima alla cronologia, conservando il punto raggiunto."""
        vecchio = self.visti.get(voce["id"], {})
        nuovo = {k: voce.get(k, "") for k in ("id", "titolo", "canale", "url_canale", "info", "durata", "shorts")}
        nuovo.update(pos=vecchio.get("pos", 0), dur=vecchio.get("dur", 0))
        self.visti[voce["id"]] = nuovo
        if not self.dati["ricorda"]:
            return
        self.dati["cronologia"] = ([nuovo] + [v for v in self.dati["cronologia"] if v["id"] != voce["id"]])[:300]
        self.visti = {v["id"]: v for v in self.dati["cronologia"]}
        salva_dati(self.dati)

    def cambia_dopo(self, voce):
        if self.salvato(voce["id"]):
            self.dati["dopo"] = [v for v in self.dati["dopo"] if v["id"] != voce["id"]]
        else:
            self.dati["dopo"].insert(0, {k: voce.get(k, "") for k in (
                "id", "titolo", "canale", "url_canale", "info", "durata", "shorts")})
        salva_dati(self.dati)
        self.griglia.viewport().update()
        if self.voce:
            self.aggiorna_sotto()
        elif self.gruppo.checkedId() == 3:
            self.mostra_locale()

    def preme_mouse(self):
        # Il clic singolo è già gestito da cliccata(): qui interessa solo Invio.
        return self.griglia.viewport().underMouse() and self.griglia.style().styleHint(
            QStyle.StyleHint.SH_ItemView_ActivateItemOnSingleClick)

    def cliccata(self, indice):
        dove = self.griglia.viewport().mapFromGlobal(QCursor.pos())
        if self.griglia.scheda.zona_dopo(self.griglia.visualRect(indice)).contains(dove):
            self.cambia_dopo(indice.data(ROLE))
        elif self.pagine.currentIndex() == 0:
            self.apri_riga(indice.row())

    def menu_scheda(self, dove):
        i = self.griglia.indexAt(dove)
        if not i.isValid():
            return
        v = i.data(ROLE)
        m = QMenu(self)
        m.addAction(T("Guarda")).triggered.connect(lambda: self.apri_riga(i.row()))
        m.addAction(T("Togli da Guarda dopo") if self.salvato(v["id"]) else T("Guarda dopo")).triggered.connect(
            lambda: self.cambia_dopo(v))
        if v.get("url_canale"):
            m.addAction(T("Vai al canale")).triggered.connect(lambda: self.vai_al_canale(v))
        m.addAction(T("Copia il link")).triggered.connect(lambda: QApplication.clipboard().setText(
            f"https://youtu.be/{v['id']}"))
        if v["id"] in self.visti:
            m.addAction(T("Togli dalla cronologia")).triggered.connect(lambda: self.dimentica(i.row(), v))
        m.exec(self.griglia.viewport().mapToGlobal(dove))
        m.deleteLater()

    def dimentica(self, riga, v):
        self.dati["cronologia"] = [x for x in self.dati["cronologia"] if x["id"] != v["id"]]
        self.visti.pop(v["id"], None)
        salva_dati(self.dati)
        if self.gruppo.checkedId() == 4:
            self.griglia.modello.togli(riga)
        self.griglia.viewport().update()

    def aggiorna_account(self):
        c = self.dati["account"]
        self.tasto_account.setText(T("Account ✓") if c else T("Collega account"))
        self.tasto_account.setToolTip(T("Scollega l'account") if c else T("Per vedere i tuoi consigliati"))

    def cambia_account(self):
        collegato = self.dati["account"]
        d = QDialog(self)
        d.setWindowTitle(T("Account YouTube"))
        l = QVBoxLayout(d)
        l.setContentsMargins(22, 20, 22, 18)
        l.setSpacing(14)

        def scritta(testo, nome=""):
            e = QLabel(testo, wordWrap=True, objectName=nome)
            e.setMinimumWidth(int(430 * self.scala))
            l.addWidget(e)
            return e

        def distendi():
            """Ogni scritta alta quanto serve: da sola la finestra ne taglierebbe la fine."""
            for e in d.findChildren(QLabel):
                e.ensurePolished()
                e.setMinimumHeight(0)
                e.setMinimumHeight(e.heightForWidth(e.minimumWidth()))
            d.adjustSize()
        scelta = None
        if collegato:
            scritta(T("Vuoi scollegare l'account?"), "domanda")
            scritta(T("I consigliati spariscono da PalVideo e l'accesso viene cancellato da questo PC.")
                    if collegato == "google" else
                    T("I consigliati spariscono da PalVideo. In {} non cambia niente.").format(
                        accessi.nome_di(collegato)))
        else:
            trovati, bloccati = accessi.trova()
            scritta(T("Vuoi vedere i tuoi consigliati?"), "domanda")
            google = (T("Accedi con Google"), "google")
            scelte = [(nome, account) for account, nome in trovati]
            # Con Firefox basta il suo accesso; per gli altri la strada sicura è entrare con Google.
            scelte = [*scelte, google] if any(a == "firefox" for a, _ in trovati) else [google, *scelte]
            scelta = QComboBox()
            for nome, account in scelte:
                scelta.addItem(nome, account)
            spiega = scritta("")
            l.addWidget(scelta)

            def cambia(*_):
                if scelta.currentData() == "google":
                    spiega.setText(T("Si apre la pagina di Google: la password la vede solo Google. PalVideo tiene su "
                                     "questo PC l'accesso a YouTube e lo manda solo a YouTube.\n\nPer mostrare la pagina "
                                     "scarica un motore web, circa 100 MB, e lo cancella appena hai finito."))
                else:
                    spiega.setText(T("PalVideo userà l'accesso a YouTube che hai già nel browser, leggendone i cookie "
                                     "ogni volta che carica consigliati, iscrizioni e Shorts. Non li salva e li manda "
                                     "solo a YouTube; la password non la vede."))
                distendi()
            scelta.currentIndexChanged.connect(cambia)
            cambia()
            if bloccati:
                scritta(T("{}: su Windows protegge i cookie e nessun altro programma li può leggere. Accedi con Google.")
                        .format(", ".join(dict.fromkeys(bloccati))))
        riga = QHBoxLayout()
        riga.addStretch(1)
        annulla = QPushButton(T("Annulla") if collegato or scelta else T("Chiudi"))
        annulla.clicked.connect(d.reject)
        riga.addWidget(annulla)
        if collegato or scelta:
            si = QPushButton(T("Scollega") if collegato else T("Collega"), objectName="forte", default=True)
            si.clicked.connect(d.accept)
            riga.addWidget(si)
        l.addLayout(riga)
        distendi()
        fatto = d.exec() == QDialog.DialogCode.Accepted
        account = scelta.currentData() if scelta else ""
        d.deleteLater()
        if fatto and account == "google":
            self.accedi_google()
        elif fatto:
            self.usa_account(account)

    def usa_account(self, account):
        if self.dati["account"] == "google" and account != "google" and os.path.exists(accessi.file_google()):
            os.remove(accessi.file_google())
        self.dati["account"] = account
        self.piace.clear()
        self.elenchi.clear()
        self.shorts_pronti = False
        salva_dati(self.dati)
        self.aggiorna_account()
        if self.voce:
            self.commenti.ferma()
            self.aggiorna_accanto()
            self.aggiorna_sotto()
            self.leggi_piace()
            return
        self.campo.clear()
        self.cambia_scheda(self.gruppo.checkedId())

    def accedi_google(self):
        """Scarica il motore web, apre la pagina di Google (accesso.py) e, finito l'accesso, cancella il motore."""
        if self.accesso:
            return
        dove = motore.cartella(AGGIUNTE)
        if os.path.isdir(dove):
            self.pagina_google(dove)
            return
        avanza = QProgressDialog(T("Scarico il motore web…"), T("Annulla"), 0, 0, self)
        avanza.setWindowTitle(T("Accedi con Google"))
        avanza.setMinimumWidth(int(380 * self.scala))
        avanza.setMinimumDuration(0)
        avanza.setAutoClose(False)
        avanza.setAutoReset(False)
        self.accesso = p = QProcess(self)
        fermato = []

        def righe():
            while p.canReadLine():
                n, totale = map(int, bytes(p.readLine()).split())
                avanza.setMaximum(max(1, totale >> 10))
                avanza.setValue(n >> 10)
                avanza.setLabelText(T("Scarico il motore web… {} MB di {}").format(n >> 20, totale >> 20))

        def finito(*_):
            if self.accesso is not p:
                return
            self.accesso = None
            avanza.close()
            avanza.deleteLater()
            p.deleteLater()
            if os.path.isdir(dove):
                self.pagina_google(dove)
            else:
                shutil.rmtree(dove + ".tmp", ignore_errors=True)
                if not fermato:
                    self.avviso_google(T("Non sono riuscito a scaricare il motore web. Controlla la connessione e "
                                         "riprova."))

        def ferma():
            fermato.append(1)
            p.kill()
        p.readyReadStandardOutput.connect(righe)
        p.finished.connect(finito)
        p.errorOccurred.connect(lambda e: e == QProcess.ProcessError.FailedToStart and finito())
        avanza.canceled.connect(ferma)
        avanza.show()
        librerie = os.path.dirname(os.path.dirname(PySide6.__file__))
        p.start(sys.executable, [os.path.join(QUI, "motore.py"), dove, librerie])

    def pagina_google(self, dove):
        self.accesso = p = QProcess(self)
        a = QProcessEnvironment.systemEnvironment()
        a.insert("PYTHONPATH", dove)
        a.insert("PYTHONNOUSERSITE", "1")
        p.setProcessEnvironment(a)
        p.setStandardErrorFile(QProcess.nullDevice())

        def finito(*_):
            if self.accesso is not p:
                return
            self.accesso = None
            bene = b"fatto" in bytes(p.readAllStandardOutput())
            rotto = p.error() == QProcess.ProcessError.FailedToStart or p.exitCode()
            p.deleteLater()
            if bene:
                shutil.rmtree(dove, ignore_errors=True)
                self.usa_account("google")
            elif rotto:
                shutil.rmtree(dove, ignore_errors=True)
                self.avviso_google(T("La pagina di Google non si è aperta. Riprova; se hai installato il .deb, "
                                     "installa quello nuovo da GitHub."))
        p.finished.connect(finito)
        p.errorOccurred.connect(lambda e: e == QProcess.ProcessError.FailedToStart and finito())
        p.start(sys.executable, [os.path.join(QUI, "accesso.py"), accessi.file_google(), lingua()])

    def avviso_google(self, testo):
        QMessageBox.information(self, T("Accedi con Google"), testo)

    def chiudi_accesso(self):
        p, self.accesso = self.accesso, None
        if p:
            p.kill()
            p.waitForFinished(1000)
            shutil.rmtree(motore.cartella(AGGIUNTE) + ".tmp", ignore_errors=True)

    def cerca(self):
        testo = self.campo.text().strip()
        ident = id_da_link(testo)
        if ident:
            self.riga = -1
            self.apri({"id": ident, "titolo": T("Apro il video…"), "canale": "", "url_canale": "",
                       "shorts": "/shorts/" in testo})
            return
        if self.gruppo.checkedId() >= 2 and testo:
            self.gruppo.button(0).setChecked(True)
        self.cambia_scheda(self.gruppo.checkedId())

    def mostra(self, tipo, valore, shorts, account=""):
        self.torna()
        self.griglia.modello.svuota()
        self.griglia.imposta(shorts)
        self.griglia.scrollToTop()
        self.chiave = json.dumps([tipo, valore, shorts])
        vecchi = self.elenchi.get(self.chiave)
        self.provvisorio = bool(vecchi)
        if vecchi:
            self.griglia.modello.aggiungi([dict(v) for v in vecchi])
        self.scrivi_stato("")
        self.griglia.carica = not vecchi
        self.griglia.viewport().update()
        self.fonte.apri(tipo, valore, shorts, self.arrivati, account)

    def arrivati(self, voci, errore, prima):
        self.griglia.carica = False
        self.griglia.viewport().update()
        if prima and voci:
            self.elenchi.pop(self.chiave, None)
            self.elenchi[self.chiave] = []
            while len(self.elenchi) > 12:
                self.elenchi.pop(next(iter(self.elenchi)))
            # Non cambia le schede sotto il naso a chi sta già scorrendo o guardando.
            if self.provvisorio and not self.voce and self.griglia.verticalScrollBar().value() == 0:
                self.griglia.modello.svuota()
        memoria = self.elenchi.get(self.chiave)
        if memoria is not None and len(memoria) < 40:
            memoria += [dict(v) for v in voci[:40 - len(memoria)]]
        self.griglia.modello.aggiungi(voci)
        if voci and prima:
            QTimer.singleShot(2500, self.prepara_shorts)
        if voci:
            self.scrivi_stato("")
            QTimer.singleShot(0, self.forse_altri)
        elif prima and not (self.provvisorio and not self.fonte.account):
            if self.provvisorio:
                self.griglia.modello.svuota()
            if self.fonte.account:
                self.scrivi_stato(
                    self.accesso_perso(self.fonte.account)
                    + ("" if "no-access" in errore else "\n" + errore.replace("ERROR: ", "")[:160]))
            else:
                self.scrivi_stato(T("Non riesco a caricare.") + " " + errore if errore else T("Nessun risultato."))

    @staticmethod
    def accesso_perso(account):
        if account == "google":
            return T("L'accesso con Google è scaduto. Scollega l'account e accedi di nuovo.")
        return T("Non riesco a leggere il tuo account. Apri youtube.com in {}, controlla di aver fatto l'accesso e "
                 "riprova.").format(accessi.nome_di(account))

    def prepara_shorts(self):
        """Con l'account il primo caricamento degli Shorts è lento: lo fa in anticipo, una volta."""
        account = self.dati["account"]
        chiave = json.dumps(["account", ["shorts"], True])
        if not account or chiave in self.elenchi or self.shorts_pronti:
            return
        self.shorts_pronti = True
        voci = []

        def fine(*_):
            if voci and self.dati["account"] == account:
                self.elenchi.setdefault(chiave, voci)
        YtDlp(self, [os.path.join(QUI, "account.py"), accessi.percorso(account), "shorts"], fine, sys.executable,
              lambda r: voci.extend(Fonte._voce(e, r, True) for e in r["entries"]))

    def sopra(self, indice):
        self.candidato = indice.data(ROLE)
        self.sosta.start()

    def prepara(self):
        """Il mouse si è fermato su una scheda: prepara il video prima del clic."""
        if len(self.risolvo) < 2 and self.candidato and self.isActiveWindow():
            self.risolvi(self.candidato)

    def scrivi_stato(self, testo):
        self.stato.setText(testo)
        self.stato.setVisible(bool(testo))

    def forse_altri(self, *_):
        s = (self.prossimi if self.voce else self.griglia).verticalScrollBar()
        if self.griglia.modello.voci and s.value() > s.maximum() - 500:
            self.fonte.altri()

    # --- riproduzione ----------------------------------------------------
    def apri_riga(self, riga):
        voci = self.griglia.modello.voci
        if 0 <= riga < len(voci):
            self.riga = riga
            self.griglia.setCurrentIndex(self.griglia.modello.index(riga))
            self.apri(voci[riga])

    def apri(self, voce, da=0):
        self.voce = voce
        self.riprove = 0
        self.da = self.punto = da
        self.attesa_piace.start()
        self.info = {}
        self.finito = False
        self.lato.hide()
        self.descrizione.setPlainText("")
        self.aggiorna_accanto()
        self.pagine.setCurrentIndex(1)
        if self.riga >= 0:
            self.prossimi.scrollTo(self.griglia.modello.index(self.riga), QListView.ScrollHint.PositionAtTop)
        self.setFocus()
        self.aggiorna_sotto()
        self.lettore.avvia(self.dati["volume"], self.colore().name(), self.regole())
        self.in_uso = self.regole()
        self.lettore.comando("stop")
        self.lettore.comando("script-message", "carica", "si")
        self.risolvi(voce, True)

    def risolvi(self, voce, subito=False, prove=0, rifiuto=""):
        """Trova gli indirizzi del video; per gli Shorts anche in anticipo. rifiuto: l'errore del primo tentativo."""
        ident = voce["id"]
        gia = self.risolti.get(ident)
        if gia and time.time() - gia[0] < 3600:
            if subito:
                self.riproduci(voce, *gia[1:])
            return
        if subito:
            for altro in [i for i in self.risolvo if i != ident]:
                self.risolvo.pop(altro).annulla()
        if ident in self.risolvo:
            return

        def fatto(righe, errore):
            self.risolvo.pop(ident, None)
            parti = (self.scegli_hls(righe[0], voce) or self.scegli_diretti(righe[0], voce)) if righe else []
            if parti:
                self.risolvo[ident] = Controllo(self.rete, parti, lambda buono: controllato(buono, righe))
            elif errore and not rifiuto and lingua() != "en":
                # I video per bambini yt-dlp li riconosce solo dalla risposta in inglese.
                self.risolvi(voce, False, prove, errore)
            else:
                pronto([], rifiuto or errore)

        def controllato(buono, righe):
            self.risolvo.pop(ident, None)
            if buono or prove >= 2:
                pronto(righe, "")
            elif self.scegli_hls(righe[0], voce):
                pronto(righe, "", True)
            else:
                self.risolvi(voce, False, prove + 1, rifiuto)

        def pronto(righe, errore, scambia=False):
            attuale = self.voce and self.voce["id"] == ident
            if righe:
                r = righe[0]
                voce.update(titolo=rifiuto and voce["titolo"] or r.get("title") or "",
                            canale=r.get("channel") or voce["canale"],
                            url_canale=r.get("channel_url") or voce["url_canale"])
                scelte = [x for x in (self.scegli_hls(r, voce), self.scegli_diretti(r, voce)) if x]
                if scambia:
                    scelte.reverse()
                if not voce.get("durata") and not voce["shorts"]:
                    voce["durata"] = "LIVE" if r.get("is_live") else durata(r.get("duration"))
                voce["info"] = voce.get("info") or visualizzazioni(r.get("view_count"))
                self.risolti[ident] = (time.time(), scelte[0], {
                    "riserva": scelte[1] if len(scelte) > 1 else [],
                    "voce": voce, "lingue": self.lingue_audio(r),
                    # Bastano questi per cambiare lingua o qualità senza richiedere tutto a YouTube.
                    "formati": [{k: f.get(k) for k in FORMATO} for f in r.get("formats") or []
                                if f.get("protocol") == "m3u8_native" and f.get("url")],
                    "altezze": {lato_corto(f) for f in r.get("formats") or [] if f.get("height")},
                    "dettagli": " · ".join(x for x in (visualizzazioni(r.get("view_count")),
                                                       data_scritta(r.get("upload_date")),
                                                       migliaia(r["like_count"]) + " " + T("mi piace")
                                                       if r.get("like_count") else "") if x),
                    "descrizione": r.get("description") or "",
                    "capitoli": [[c.get("start_time") or 0, c.get("title") or ""] for c in r.get("chapters") or []],
                    "sottotitoli": self.scegli_sottotitoli(r)})
                while len(self.risolti) > 40:
                    self.risolti.pop(next(iter(self.risolti)))
                if attuale:
                    self.riproduci(voce, *self.risolti[ident][1:])
            elif attuale:
                self.errore(errore.replace("ERROR: ", "") or T("Il video non si apre."))
        # A parità di qualità preferisce H.264, il più leggero da decodificare.
        self.risolvo[ident] = YtDlp(self, ["-J", "--no-playlist", "-f", "bv*+ba/b", "-S",
                                           f"res:{self.limite(voce)}," + "fps:30," * self.dati["fps30"] + "vcodec:h264",
                                           *(["--extractor-args", "youtube:lang=en"] if rifiuto else []),
                                           "--", f"https://www.youtube.com/watch?v={ident}"], fatto)

    @staticmethod
    def lingue_audio(r):
        """{codice: è l'originale}, solo per i video che ne hanno più di una."""
        lingue = {}
        for f in r.get("formats") or []:
            if f.get("vcodec") == "none" and f.get("language") and f.get("url"):
                c = f["language"]
                lingue[c] = lingue.get(c, False) or (f.get("language_preference") or 0) >= 10
        return lingue if len(lingue) > 1 else {}

    def lingua_di(self, voce, lingue):
        """Quella scelta per questo video, poi la preferita, poi l'originale."""
        for voluta in (self.lingue_scelte.get(voce["id"]), self.dati["audio"]):
            # Una lingua può arrivare come «en» o «en-US»; a parità vince l'originale.
            uguali = voluta and [c for c in lingue if c == voluta or c.split("-")[0] == voluta]
            if uguali:
                return max(uguali, key=lambda c: (lingue[c], c == voluta))
        return next((c for c in lingue if lingue[c]), "")

    def scegli_diretti(self, r, voce):
        scelti = [f for f in r.get("requested_formats") or [r] if f.get("url")]
        lingua = self.lingua_di(voce, self.lingue_audio(r))
        if len(scelti) == 2 and lingua and scelti[1].get("language") != lingua:
            altri = [f for f in r["formats"] if f.get("vcodec") == "none" and f.get("language") == lingua
                     and f.get("url") and f.get("protocol") == "https"]
            if altri:
                scelti[1] = max(altri, key=lambda f: f.get("abr") or 0)
        return [f["url"] for f in scelti]

    def limite(self, voce):
        return voce["shorts"] and self.dati["qualita_shorts"] or self.dati["qualita"]

    def scegli_hls(self, r, voce):
        """Video e audio in HLS: YouTube rallenta molto i file diretti quando si parte da metà."""
        hls = [f for f in r.get("formats") or [] if f.get("protocol") == "m3u8_native" and f.get("url")]
        video = [f for f in hls if f.get("height") and f.get("acodec") == "none"
                 and lato_corto(f) <= int(self.limite(voce))]
        audio = [f for f in hls if f.get("vcodec") == "none"]
        lingua = self.lingua_di(voce, self.lingue_audio(r))
        audio = [f for f in audio if f.get("language") == lingua] or audio
        if not video or not audio:
            return []
        lento = self.dati["fps30"]
        return [max(video, key=lambda f: (f["height"], not lento or (f.get("fps") or 0) <= 31,
                                          (f.get("vcodec") or "").startswith("avc1")))["url"],
                max(audio, key=lambda f: (f.get("language_preference") or -1, f["format_id"][:3]))["url"]]

    @staticmethod
    def scegli_sottotitoli(r):
        """Nella lingua dell'app se ci sono, anche automatici, poi nell'altra."""
        veri, auto = r.get("subtitles") or {}, r.get("automatic_captions") or {}
        ordine = [("it", "it-IT"), ("en", "en-US", "en-GB")]
        if lingua() != "it":
            ordine.reverse()
        for gruppo, lingue in ((g, x) for lingue in ordine
                               for g, x in ((veri, lingue), (auto, (lingue[0] + "-orig", lingue[0])))):
            for codice in lingue:
                for f in gruppo.get(codice) or []:
                    if f.get("ext") == "vtt":
                        return f["url"]
        return ""

    def riproduci(self, voce, indirizzi, info):
        if len(indirizzi) > 1:
            url = "edl://" + ";".join(f"!new_stream;!no_clip;!no_chapters;%{len(u.encode())}%{u}" for u in indirizzi)
        else:
            url = indirizzi[0]
        self.info = info
        self.aggiorna_sotto()
        self.descrizione.setPlainText(re.sub("[\U0001F000-\U0001FAFF\ufe0f\u200d]", "", info["descrizione"])
                                      or T("Nessuna descrizione."))
        self.ricorda(voce)
        self.lettore.comando("script-message", "capitoli", json.dumps(info["capitoli"]))
        self.lettore.comando("set_property", "loop-file", "inf" if voce["shorts"] else "no")
        self.lettore.comando("set_property", "force-media-title", voce["titolo"])
        self.sospeso = self.isMinimized()       # ridotto a icona non parte: aspetta che si riapra la finestra
        self.lettore.comando("set_property", "pause", self.sospeso)
        self.lettore.comando("show-text", "", 1)
        visto = self.visti[voce["id"]]
        riprende = self.dati["riprendi"] and not voce["shorts"]
        inizio = self.da or (visto["pos"] if riprende and 15 < visto["pos"] < visto["dur"] - 20 else 0)
        self.lettore.comando("loadfile", url, "replace", -1, {"start": str(inizio)})
        if voce["shorts"] and self.riga >= 0:
            voci = self.griglia.modello.voci
            for v in voci[self.riga + 1:self.riga + 3]:
                self.risolvi(v)
            if self.riga > len(voci) - 6:
                self.fonte.altri()

    def salta(self, passo):
        # Una rotellata manda molti scatti: ne conta uno solo.
        if self.voce and self.voce["shorts"] and time.time() - self.ultimo_salto > 0.35:
            self.ultimo_salto = time.time()
            self.apri_riga(self.riga + passo if self.riga >= 0 else -1)

    def errore(self, testo):
        self.lettore.comando("script-message", "carica", "no")
        self.lettore.comando("show-text", testo + "\n" + T("Se succede con tutti i video, aggiorna yt-dlp "
                                                           "dalle impostazioni in alto a destra."), 20000)

    def changeEvent(self, e):
        """Ridotto a icona il video si ferma, e riprende quando si riapre la finestra."""
        super().changeEvent(e)
        if e.type() == QEvent.Type.WindowStateChange and self.voce:
            if self.isMinimized():
                if not self.in_pausa:
                    self.sospeso = True
                    self.lettore.comando("set_property", "pause", True)
            elif self.sospeso:
                self.sospeso = False
                self.lettore.comando("set_property", "pause", False)

    def torna(self):
        if self.isFullScreen():
            self.schermo_intero(False)
        if self.voce:
            salva_dati(self.dati)
        self.voce = None
        self.ferma_piace()
        self.commenti.ferma()
        self.lato.show()
        self.setWindowTitle("PalVideo")
        for p in self.risolvo.values():
            p.annulla()
        self.risolvo.clear()
        self.lettore.chiudi()
        self.pagine.setCurrentIndex(0)

    def da_mpv(self, nome, valore):
        if nome == "fullscreen":
            self.schermo_intero(bool(valore))
        elif nome == "pause":
            self.in_pausa = bool(valore)
        elif nome == "volume" and valore is not None:
            self.dati["volume"] = round(valore)
        elif nome == "messaggio":
            {"giu": lambda: self.rotella(1), "su": lambda: self.rotella(-1), "indietro": self.torna,
             "posizione": lambda: self.segna(*valore[1:3]), "sottotitoli": self.sottotitoli,
             "impostazioni": lambda: QTimer.singleShot(0, self.menu_lettore),
             "fine": self.alla_fine}.get(valore[0], lambda: None)()
        elif nome == "errore":
            if self.voce:
                pronto = self.risolti.pop(self.voce["id"], None)
                if pronto and pronto[2].get("riserva"):
                    info = dict(pronto[2], riserva=[])
                    self.risolti[self.voce["id"]] = (pronto[0], pronto[2]["riserva"], info)
                    self.riproduci(self.voce, pronto[2]["riserva"], info)
                    return
                # YouTube a volte dà un indirizzo che poi rifiuta: basta chiederne un altro.
                if self.riprove < 4:
                    self.riprove += 1
                    self.risolvi(self.voce, True)
                    return
            self.errore(valore)
        elif nome == "aperto":
            if self.voce and self.dati["sottotitoli"] and self.info.get("sottotitoli"):
                self.sottotitoli()
        elif nome == "chiuso":
            self.torna()
            if not shutil.which("mpv"):
                self.scrivi_stato(T("mpv non è installato."))

    def segna(self, pos, dur):
        self.punto = float(pos)
        visto = self.voce and self.visti.get(self.voce["id"])
        if visto and not self.voce["shorts"] and not self.finito:
            visto["pos"], visto["dur"] = round(float(pos)), round(float(dur))

    def menu_lettore(self):
        """Il menu dell'ingranaggio: qualità e lingua del video aperto."""
        if not self.voce:
            return
        m = QMenu(self)

        def ramo(nome, voci, ora, fai):
            r = m.addMenu(nome)
            for valore, scritta in voci:
                a = r.addAction(scritta)
                a.setCheckable(True)
                a.setChecked(valore == ora)
                a.triggered.connect(lambda _=False, x=valore: x != ora and fai(x))
        massima = max(self.info.get("altezze") or [0])
        # Dalla migliore; un video largo da 800 righe chiede comunque 1080p.
        qualita = [q for q, sotto in zip(QUALITA, [0, *QUALITA]) if int(sotto) < massima or q == QUALITA[0]][::-1]
        ora = next((q for q in qualita if int(q) <= int(self.limite(self.voce))), qualita[-1])
        ramo(T("Qualità: ") + ora + "p", [(q, q + "p") for q in qualita], ora, self.qualita_dal_lettore)
        lingue = self.info.get("lingue")
        if lingue:
            ora = self.lingua_di(self.voce, lingue)
            nomi = {c: nome_lingua(c) + (f" ({T('originale')})" if si else "") for c, si in lingue.items()}
            ramo(T("Lingua: ") + nomi.get(ora, "?"), sorted(nomi.items(), key=lambda v: (not lingue[v[0]], v[1])), ora,
                 self.lingua_dal_lettore)
        else:
            m.addAction(T("Lingua: solo l'originale")).setEnabled(False)
        m.addSeparator()
        m.addAction(T("Impostazioni…")).triggered.connect(self.apri_impostazioni)
        dove, largo = QCursor.pos(), m.sizeHint()
        m.exec(QPoint(dove.x() - largo.width() // 2, dove.y() - largo.height() - int(24 * self.scala)))
        m.deleteLater()

    def qualita_dal_lettore(self, q):
        self.imposta("qualita_shorts" if self.voce["shorts"] and self.dati["qualita_shorts"] else "qualita", q)
        self.cambia_qualita()

    def lingua_dal_lettore(self, codice):
        self.lingue_scelte[self.voce["id"]] = codice
        self.cambia_qualita()

    def cambia_lingua_video(self):
        """La nuova lingua preferita vale anche per i video dove se n'era scelta un'altra."""
        self.lingue_scelte.clear()
        self.cambia_qualita(solo_se_cambia=True)

    def cambia_piace(self):
        """Mette o toglie il «Mi piace» con l'account collegato: succede solo premendo il pulsante."""
        account, ident = self.dati["account"], self.voce["id"]
        if not account:
            self.cambia_account()
            return
        if self.mette_piace:
            return
        self.ferma_piace()
        prima = self.piace.get(ident)
        self.piace[ident] = not prima

        def fatto(righe, errore):
            self.mette_piace = None
            if not righe:
                self.piace[ident] = prima
                self.lettore.comando("show-text", self.accesso_perso(account) if errore == "no-access" else
                                     T("Non riesco a salvare il «Mi piace»: ") + errore[:160], 6000)
            if self.voce:
                self.aggiorna_sotto()
        self.mette_piace = YtDlp(self, [os.path.join(QUI, "account.py"), accessi.percorso(account), "piace", ident,
                                        "no" if prima else "si"], fatto, sys.executable)
        self.aggiorna_sotto()

    def ferma_piace(self):
        self.attesa_piace.stop()
        if self.legge_piace:
            self.legge_piace.annulla()
            self.legge_piace = None

    def leggi_piace(self):
        """Se il video aperto piace già all'account; dopo un attimo, per non chiederlo di quelli solo sfogliati."""
        self.ferma_piace()
        account = self.dati["account"]
        if not self.voce or not account or self.voce["id"] in self.piace:
            return
        ident = self.voce["id"]

        def fatto(righe, _):
            self.legge_piace = None
            if righe and account == self.dati["account"]:
                self.piace[ident] = bool(righe[0].get("piace"))
                if self.voce:
                    self.aggiorna_sotto()
        self.legge_piace = YtDlp(self, [os.path.join(QUI, "account.py"), accessi.percorso(account), "piace", ident],
                                 fatto, sys.executable)

    def sottotitoli(self):
        if self.info.get("sottotitoli"):
            self.lettore.comando("show-text", T("Sottotitoli"), 1500)
            self.lettore.comando("sub-add", self.info["sottotitoli"], "select", T("Sottotitoli"))
        else:
            self.lettore.comando("show-text", T("Questo video non ha sottotitoli"), 2500)

    def alla_fine(self):
        if not self.voce or self.voce["shorts"] or self.finito:
            return
        visto = self.visti.get(self.voce["id"])
        if visto:
            visto["pos"] = visto["dur"]
        self.finito = True
        voci = self.griglia.modello.voci
        if self.dati["successivo"] and 0 <= self.riga < len(voci) - 1 and not self.scrivi.testo.toPlainText().strip():
            ident = self.voce["id"]
            self.risolvi(voci[self.riga + 1])
            self.lettore.comando("show-text", T("Tra poco: ") + voci[self.riga + 1]["titolo"], 4000)
            # Solo se intanto non si è cambiato video o tornati indietro nel filmato.
            QTimer.singleShot(4000, lambda: self.voce and self.voce["id"] == ident and self.finito
                              and self.apri_riga(self.riga + 1))

    def rotella(self, verso):
        if self.voce and self.voce["shorts"]:
            self.salta(verso)
        else:
            self.lettore.comando("osd-msg", "add", "volume", -3 * verso)

    def aggiorna_accanto(self, intero=None):
        """Accanto ai video ci sono prossimi, descrizione e commenti; accanto agli Shorts solo i commenti."""
        if not self.voce:
            self.commenti.ferma()
            return
        shorts = self.voce["shorts"]
        scelto = 2 if shorts else self.gruppo_lato.checkedId()
        for t in self.gruppo_lato.buttons():
            t.setVisible(not shorts)
        self.fogli.setCurrentIndex(scelto)
        visibile = (self.tasto_commenti if shorts else self.tasto_lato).isChecked() and not (
            self.isFullScreen() if intero is None else intero)
        self.accanto.setVisible(visibile)
        self.commenti.si_scrive = bool(self.dati["account"])
        self.scrivi.permetti(self.commenti.si_scrive)
        self.scrivi.per(self.voce["id"])
        if scelto == 2 and visibile:
            self.commenti.mostra(self.voce)

    def pubblica(self, testo, verso):
        """Pubblica un commento con l'account collegato: succede solo premendo «Pubblica»."""
        video, account = self.voce["id"], self.dati["account"]

        def fatto(righe, errore):
            if not righe:
                codice, _, resto = errore.partition(":")
                errore = {
                    "no-access": self.accesso_perso(account),
                    "chiusi": T("Qui non si può commentare."),
                    "rifiutato": T("YouTube non l'ha pubblicato: ") + resto.strip(),
                    "incerto": T("Non so se è stato pubblicato: controlla prima di riprovare.")
                }.get(codice) or T("Non riesco a pubblicare: ") + errore[:160]
            self.scrivi.finito(video, "" if righe else errore, testo)
            if righe and righe[0].get("commento") and self.commenti.voce == video:
                nuovo = righe[0]["commento"]
                if not verso:
                    self.commenti.aggiungi(nuovo)
                else:
                    (verso.padre or verso).aggiungi(nuovo)
        p = YtDlp(self, [os.path.join(QUI, "account.py"), accessi.percorso(account), "commenta", video,
                         verso.dati["id"] if verso else ""], fatto, sys.executable)
        # Il testo passa da stdin: tra gli argomenti lo vedrebbero gli altri programmi.
        p.write(testo.encode())
        p.closeWriteChannel()

    def schermo_intero(self, si):
        if si == self.isFullScreen():
            return
        self.barra.setVisible(not si)
        self.sotto.setVisible(not si)
        self.aggiorna_accanto(si)
        if si:
            self.era_massima = self.isMaximized()
            self.showFullScreen()
        elif self.era_massima:
            self.showMaximized()
        else:
            self.showNormal()

    def eventFilter(self, chi, e):
        if (e.type() == QEvent.Type.KeyPress and self.pagine.currentIndex() == 1
                and self.isActiveWindow() and not QApplication.activePopupWidget() and not self.campo.hasFocus()
                and not self.scrivi.testo.hasFocus()):
            return self.tasto(e)
        return super().eventFilter(chi, e)

    def tasto(self, e):
        k, K = e.key(), Qt.Key
        shorts = self.voce and self.voce["shorts"]
        if k == K.Key_Escape:
            if self.isFullScreen():
                self.lettore.comando("set_property", "fullscreen", False)
            else:
                self.torna()
        elif shorts and k in (K.Key_Down, K.Key_PageDown):
            self.salta(1)
        elif shorts and k in (K.Key_Up, K.Key_PageUp):
            self.salta(-1)
        elif k == K.Key_F11:
            self.lettore.comando("cycle", "fullscreen")
        else:
            nomi = {K.Key_Space: "SPACE", K.Key_Left: "LEFT", K.Key_Right: "RIGHT", K.Key_Up: "UP",
                    K.Key_Down: "DOWN", K.Key_Home: "HOME"}
            tasto = nomi.get(k) or (e.text() if e.text().isprintable() else "")
            if not tasto or e.modifiers() & Qt.KeyboardModifier.ControlModifier:
                return False
            self.lettore.comando("keypress", tasto)
        return True

    # --- canali ----------------------------------------------------------
    def seguito(self):
        return any(c["url"] == self.voce["url_canale"] for c in self.dati["canali"])

    def aggiorna_sotto(self):
        v = self.voce
        self.titolo.setText(" ".join(senza_emoji(v["titolo"]).split()))
        self.titolo.setToolTip(v["titolo"])
        self.setWindowTitle(v["titolo"] + " — PalVideo")
        self.dettagli.setText(self.info.get("dettagli", ""))
        self.dettagli.setVisible(bool(self.dettagli.text()))
        self.tasto_piace.setText(T("Mi piace ✓") if self.piace.get(v["id"]) else T("Mi piace"))
        self.tasto_dopo.setText(T("Salvato ✓") if self.salvato(v["id"]) else T("Guarda dopo"))
        self.tasto_lato.setVisible(not v["shorts"])
        self.tasto_commenti.setVisible(v["shorts"])
        self.del_canale.setText(v["canale"][:30])
        self.del_canale.setVisible(bool(v["url_canale"]))
        self.segui.setVisible(bool(v["url_canale"]))
        self.segui.setText(T("Seguito ✓") if self.seguito() else T("Segui"))
        for w in (self.prec, self.succ):
            w.setVisible(v["shorts"] and self.riga >= 0)

    def cambia_segui(self):
        url = self.voce["url_canale"]
        if self.seguito():
            self.dati["canali"] = [c for c in self.dati["canali"] if c["url"] != url]
        else:
            self.dati["canali"].append({"nome": self.voce["canale"], "url": url})
        salva_dati(self.dati)
        self.aggiorna_sotto()

    def apri_canale(self):
        self.vai_al_canale(self.voce)

    def vai_al_canale(self, v):
        self.campo.clear()
        self.gruppo.button(1 if v["shorts"] else 0).setChecked(True)
        self.scheda_attuale = self.gruppo.checkedId()
        self.categorie.hide()
        self.intestazione.setText(v["canale"] or T("Canale"))
        self.intestazione.show()
        self.mostra("liste", [v["url_canale"] + ("/shorts" if v["shorts"] else "/videos")], v["shorts"])

    def qualita_in_alto(self):
        self.imposta("qualita", self.scelta.currentData())
        self.cambia_qualita()

    def cambia_qualita(self, solo_se_cambia=False):
        """Riscegliee gli indirizzi per la qualità e la lingua volute; il video aperto riparte da dov'era."""
        self.scelta.blockSignals(True)
        self.scelta.setCurrentIndex(QUALITA.index(self.dati["qualita"]))
        self.scelta.blockSignals(False)
        prima = self.voce and self.risolti.get(self.voce["id"])
        for ident, (quando, _, info) in list(self.risolti.items()):
            nuovi = self.scegli_hls({"formats": info["formati"]}, info["voce"])
            if nuovi:
                self.risolti[ident] = (quando, nuovi, dict(info, riserva=[]))
            else:
                del self.risolti[ident]
        for ident in list(self.risolvo):
            self.risolvo.pop(ident).annulla()
        if self.voce:
            dopo = self.risolti.get(self.voce["id"])
            if not (solo_se_cambia and prima and dopo and prima[1] == dopo[1]):
                self.apri(self.voce, 0 if self.voce.get("durata") == "LIVE" else self.punto)

    def regole(self):
        """Le opzioni di mpv che dipendono dalle impostazioni."""
        scorta = SCORTE.get(self.dati["scorta"], SCORTE["normale"])
        r = {"hwdec": "auto-safe" if self.dati["scheda"] else "no", "speed": self.dati["velocita"],
             "audio-buffer": str(max(1, scorta / 1000))}
        if sys.platform.startswith("linux"):
            r["pulse-buffer"] = str(scorta)
        return r

    def regola_lettore(self):
        """Le applica anche al video aperto."""
        prima, self.in_uso = self.in_uso, self.regole()
        cambiate = {k: v for k, v in self.in_uso.items() if prima.get(k) != v}
        for k, v in cambiate.items():
            self.lettore.comando("set_property", k, v)
        if any("buffer" in k for k in cambiate):
            self.lettore.comando("ao-reload")

    def closeEvent(self, e):
        self.fonte.ferma()
        self.chiudi_accesso()
        self.torna()
        self.salva_tutto()
        super().closeEvent(e)

    def salva_tutto(self):
        salva_dati(self.dati)
        os.makedirs(os.path.dirname(MEMORIA), exist_ok=True)
        with open(MEMORIA, "w", encoding="utf-8") as f:
            json.dump(self.elenchi, f, ensure_ascii=False)


STILE = """
QWidget { background:#141417; color:#ececef; font-family:"@CARATTERE@"@EMOJI@; font-size:14px; }
#barra, #lato { background:#1b1b1f; }
#lato QListView, #lato QPlainTextEdit, #lato QStackedWidget { background:#1b1b1f; border:none; }
#barra QLabel { background:transparent; font-weight:600; }
#barra #nome { font-size:21px; font-weight:800; }
#barra #dettagli { color:#a0a0a8; font-weight:400; font-size:12px; }
#intestazione { font-size:22px; font-weight:700; padding:14px 8px 8px 8px; }
#domanda { font-size:18px; font-weight:700; }
#stato { color:#a0a0a8; padding:28px; }
#nota { color:#a0a0a8; font-size:12px; }
QCheckBox { spacing:10px; padding:3px 0; }
QCheckBox::indicator { width:18px; height:18px; border:1px solid #55555e; border-radius:5px; background:#26262b; }
QCheckBox::indicator:checked { background:@COLORE@; border-color:@COLORE@; image:url("@QUI@/spunta.svg"); }
QPushButton { background:#2d2d33; border:none; border-radius:9px; padding:8px 14px; }
QPushButton:hover { background:#3a3a42; }
QPushButton#tondo { padding:7px 9px; }
QPushButton#scheda { background:transparent; text-align:left; padding:10px 12px; }
QPushButton#scheda:hover { background:#26262b; }
QPushButton#scheda:checked { background:#2d2d33; color:@COLORE@; font-weight:700; }
/* Lo spessore non cambia da scelta a non scelta: il pulsante non si allargherebbe e taglierebbe le lettere. */
#commenti { background:#1b1b1f; border:none; }
#commento, #commento QLabel { background:#1b1b1f; }
#commento #chi, #commento #autore { font-weight:600; font-size:13px; }
#commento #autore { color:@COLORE@; }
#commento #tenue { color:#a0a0a8; font-size:12px; }
#lato QPlainTextEdit#scrivi { background:#26262b; border:1px solid #3a3a42; border-radius:10px; padding:5px 7px; }
#lato QPlainTextEdit#scrivi:focus { border-color:@COLORE@; }
QPushButton:disabled, QPushButton#forte:disabled { background:#26262b; color:#77777f; }
QPushButton#risposte { background:transparent; color:@COLORE@; font-size:12px; font-weight:600; padding:0; }
QPushButton#risposte:hover { background:transparent; text-decoration:underline; }
QPushButton#pillola { border-radius:15px; padding:7px 14px; font-weight:600; }
QPushButton#pillola:checked, QPushButton#forte { background:@COLORE@; color:#141417; font-weight:600; }
QLineEdit { background:#26262b; border:1px solid #3a3a42; border-radius:18px; padding:8px 16px; }
QLineEdit:focus { border-color:@COLORE@; }
QComboBox { background:#2d2d33; border:none; border-radius:9px; padding:8px 12px; }
QComboBox::drop-down { border:none; width:26px; }
QComboBox::down-arrow { image:url("@QUI@/freccia.svg"); width:12px; height:12px; }
QMenu, QAbstractItemView { background:#26262b; }
QMenu { border:1px solid #3a3a42; padding:5px; }
QMenu::item { background:transparent; padding:8px 26px 8px 14px; border-radius:6px; }
QMenu::item:selected { background:#3a3a42; }
QListView { background:#141417; border:none; outline:none; }
QToolTip { background:#26262b; color:#ececef; border:1px solid #3a3a42; padding:4px; }
QScrollBar:vertical { background:transparent; width:12px; }
QScrollBar::handle:vertical { background:#4a4a52; border-radius:4px; margin:2px; min-height:40px; }
QScrollBar::add-line, QScrollBar::sub-line { height:0; }
"""


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("PalVideo")
    app.setDesktopFileName(ID)
    app.setWindowIcon(QIcon(os.path.join(QUI, "icona.svg")))
    app.setStyle("Fusion")
    colori = QPalette()
    colori.setColor(QPalette.ColorRole.PlaceholderText, QColor("#8f8f98"))
    colori.setColor(QPalette.ColorRole.Highlight, QColor("#3d5a80"))
    app.setPalette(colori)
    QPixmapCache.setCacheLimit(40 * 1024)
    app.finestra = f = Finestra()
    f.show()

    def partito():
        """La finestra c'è: l'aggiornamento funziona."""
        prova = os.path.join(QUI, "prova")
        if QUI != BASE and os.path.exists(prova):
            os.remove(prova)
    QTimer.singleShot(1500, partito)
    app.aboutToQuit.connect(partito)
    QTimer.singleShot(3000, pulisci_tiktok)
    QTimer.singleShot(5000, lambda: app.finestra.controllo_automatico())
    if len(sys.argv) > 1:
        f.campo.setText(sys.argv[1])
        f.cerca()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
