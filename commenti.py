"""I commenti di un video, in un elenco che si allunga scorrendo, con la casella per scriverne.

Per leggerli non serve l'account; a pubblicarli pensa account.py, con l'accesso già collegato.
"""
import json
import re

from PySide6.QtCore import QEvent, QRectF, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QImage, QPainter, QPainterPath, QPixmap
from PySide6.QtNetwork import QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy,
                               QVBoxLayout, QWidget)

import leggi_yt
from lingue import T, lingua

YOUTUBE = "https://www.youtube.com/youtubei/v1/next?prettyPrint=false"
VERSIONE_YT = "2.20261215.01.00"


def carattere_emoji():
    """Il primo carattere con le emoji che Qt riesce davvero a disegnare; alcuni a colori restano vuoti."""
    ci_sono = QFontDatabase.families()
    for nome in ("Twemoji", "Segoe UI Emoji", "Noto Color Emoji", "Noto Emoji"):
        if nome not in ci_sono:
            continue
        img = QImage(40, 40, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(0)
        p = QPainter(img)
        f = QFont(nome)
        f.setPixelSize(24)
        p.setFont(f)
        p.drawText(img.rect(), Qt.AlignmentFlag.AlignCenter, "\U0001F602")
        p.end()
        if any(img.pixelColor(x, y).alpha() for x in range(0, 40, 3) for y in range(0, 40, 3)):
            return nome
    return ""


class Commento(QWidget):
    def __init__(self, elenco, c, foto, padre=None):
        """padre: il commento di cui è una risposta."""
        super().__init__(objectName="commento")
        self.elenco, self.dentro, self.dati, self.padre = elenco, None, c, padre
        self.seguito = c["risposte"]
        r = QHBoxLayout(self)
        r.setContentsMargins(0, 6, 0, 6)
        r.setSpacing(10)
        self.foto = QLabel()
        self.foto.setFixedSize(foto, foto)
        r.addWidget(self.foto, 0, Qt.AlignmentFlag.AlignTop)
        self.colonna = l = QVBoxLayout()
        l.setSpacing(3)
        r.addLayout(l, 1)
        nome = QLabel(elenco.pulito(c["chi"]) + (" · " + T("autore") if c["autore"] else ""),
                      objectName="autore" if c["autore"] else "chi", textFormat=Qt.TextFormat.PlainText)
        tempo = QLabel(c["quando"], objectName="tenue")
        riga = QHBoxLayout()
        riga.setSpacing(8)
        nome.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        nome.setMinimumWidth(30)
        riga.addWidget(nome)
        riga.addWidget(tempo)
        riga.addStretch(1)
        l.addLayout(riga)
        testo = QLabel(spezza(elenco.pulito(c["testo"])), wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        testo.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        testo.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        l.addWidget(testo)
        sotto = QHBoxLayout()
        sotto.setSpacing(12)
        if c["mi_piace"]:
            sotto.addWidget(QLabel("♥ " + c["mi_piace"], objectName="tenue"))
        if elenco.si_scrive and c["id"]:
            rispondi = QPushButton(T("Rispondi"), objectName="risposte", focusPolicy=Qt.FocusPolicy.NoFocus)
            rispondi.clicked.connect(lambda: elenco.rispondi.emit(self))
            sotto.addWidget(rispondi)
        self.tasto = None
        if c["risposte"]:
            self.scritta = T("Risposte ({})").format(c["quante"]) if c["quante"] else T("Risposte")
            self.tasto = QPushButton(self.scritta + " ▾", objectName="risposte", focusPolicy=Qt.FocusPolicy.NoFocus)
            self.tasto.clicked.connect(self.apri_chiudi)
            sotto.addWidget(self.tasto)
        sotto.addStretch(1)
        l.addLayout(sotto)
        elenco.prendi_foto(self.foto, c["foto"], foto)

    def apri_chiudi(self):
        if self.dentro:
            si = self.dentro.isHidden()
            self.dentro.setVisible(si)
            self.tasto.setText(self.scritta + (" ▴" if si else " ▾"))
            return
        self.tasto.setText(self.scritta + " ▴")
        self.prepara()
        self.altre.show()
        self.carica()

    def prepara(self):
        """Il posto delle risposte, sotto il commento."""
        self.dentro = QWidget(objectName="commento")
        self.posto = QVBoxLayout(self.dentro)
        self.posto.setContentsMargins(0, 0, 0, 0)
        self.posto.setSpacing(0)
        self.altre = QPushButton(T("Carico…"), objectName="risposte", focusPolicy=Qt.FocusPolicy.NoFocus)
        self.altre.clicked.connect(self.carica)
        self.altre.hide()
        self.posto.addWidget(self.altre, 0, Qt.AlignmentFlag.AlignLeft)
        self.colonna.addWidget(self.dentro)

    def carica(self):
        self.altre.setText(T("Carico…"))
        self.altre.setEnabled(False)
        self.elenco.chiedi({"continuation": self.seguito}, lambda d: self.arrivate(*leggi_yt.pagina(d)[:2], ""),
                           lambda errore: self.arrivate([], self.seguito, errore))

    def arrivate(self, commenti, seguito, errore):
        for c in commenti:
            self.posto.insertWidget(self.posto.count() - 1,
                                    Commento(self.elenco, c, self.elenco.piccola, self))
        self.seguito = seguito
        self.altre.setEnabled(True)
        self.altre.setText(T("Non riesco a caricare. Riprova") if errore else T("Altre risposte"))
        self.altre.setVisible(bool(errore or seguito))

    def aggiungi(self, c):
        """Una risposta appena pubblicata."""
        if not self.dentro:
            self.prepara()
        self.dentro.show()
        self.posto.insertWidget(0, Commento(self.elenco, c, self.elenco.piccola, self))


def spezza(testo):
    """Un punto in cui andare a capo nelle parole lunghissime (link, «ahahah»), che allargherebbero il pannello."""
    return re.sub(r"(\S{24})(?=\S)", "\\1\u200b", testo.strip())


class Scrivi(QWidget):
    """La casella in cui si scrive un commento o una risposta."""
    pubblica = Signal(str, object)      # testo e commento a cui si risponde
    collega = Signal()

    def __init__(self):
        super().__init__(objectName="commento")
        self.bozze, self.video, self.a, self.invio = {}, None, None, False
        l = QVBoxLayout(self)
        l.setContentsMargins(8, 6, 12, 4)
        l.setSpacing(6)
        self.collegati = QPushButton(T("Collega l'account per commentare"), focusPolicy=Qt.FocusPolicy.NoFocus)
        self.collegati.clicked.connect(self.collega)
        l.addWidget(self.collegati)
        self.verso = QLabel(objectName="tenue", textFormat=Qt.TextFormat.PlainText)
        l.addWidget(self.verso)
        self.testo = QPlainTextEdit(objectName="scrivi", tabChangesFocus=True)
        self.testo.textChanged.connect(self.cambiato)
        self.testo.installEventFilter(self)
        l.addWidget(self.testo)
        self.esito = QLabel(objectName="tenue", wordWrap=True, textFormat=Qt.TextFormat.PlainText)
        l.addWidget(self.esito)
        riga = QHBoxLayout()
        riga.addStretch(1)
        self.annulla = QPushButton(T("Annulla"), focusPolicy=Qt.FocusPolicy.NoFocus)
        self.annulla.clicked.connect(self.lascia)
        self.manda = QPushButton(T("Pubblica"), objectName="forte", focusPolicy=Qt.FocusPolicy.NoFocus,
                                 toolTip="Ctrl+" + T("Invio"))
        self.manda.clicked.connect(self.spedisci)
        riga.addWidget(self.annulla)
        riga.addWidget(self.manda)
        l.addLayout(riga)
        self.si_scrive = False
        self.aggiorna()

    def per(self, video):
        """Passa a un altro video; quello che si stava scrivendo resta da parte."""
        if video == self.video:
            return
        if self.video and not self.invio:
            self.bozze[self.video] = self.testo.toPlainText()
        self.video, self.a, self.invio = video, None, False
        self.esito.clear()
        self.testo.setPlainText(self.bozze.pop(video, ""))
        self.aggiorna()

    def permetti(self, si):
        self.si_scrive = si
        self.aggiorna()

    def aggiorna(self):
        pieno = bool(self.testo.toPlainText().strip())
        self.collegati.setVisible(not self.si_scrive)
        self.testo.setVisible(self.si_scrive)
        self.testo.setReadOnly(self.invio)
        self.testo.setPlaceholderText(T("Scrivi una risposta…") if self.a else T("Scrivi un commento…"))
        self.verso.setVisible(bool(self.a) and self.si_scrive)
        self.verso.setText(T("Rispondi a {}").format(self.a.dati["chi"]) if self.a else "")
        self.esito.setVisible(bool(self.esito.text()) and self.si_scrive)
        for t in (self.annulla, self.manda):
            t.setVisible(self.si_scrive and (pieno or bool(self.a)))
            t.setEnabled(not self.invio)
        self.manda.setEnabled(pieno and not self.invio)
        self.manda.setText(T("Pubblico…") if self.invio else T("Pubblica"))
        righe = max(1, min(6, int(self.testo.document().size().height())))
        self.testo.setFixedHeight(righe * self.testo.fontMetrics().lineSpacing() + 22)

    def eventFilter(self, chi, e):
        if e.type() == QEvent.Type.KeyPress:
            if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and e.modifiers() & Qt.KeyboardModifier.ControlModifier:
                self.spedisci()
                return True
            if e.key() == Qt.Key.Key_Escape:
                self.testo.clearFocus()
                return True
        return super().eventFilter(chi, e)

    def cambiato(self):
        if self.testo.toPlainText() and not self.invio:
            self.esito.clear()
        self.aggiorna()

    def rispondi(self, commento):
        if self.invio:
            return
        # YouTube tiene le risposte su un solo livello: a una risposta si risponde nominandone l'autore.
        self.a = commento
        nome = commento.dati["chi"] + " "
        if commento.padre and commento.dati["chi"].startswith("@") and not self.testo.toPlainText().strip():
            self.testo.setPlainText(nome)
            self.testo.moveCursor(self.testo.textCursor().MoveOperation.End)
        self.aggiorna()
        self.testo.setFocus()

    def lascia(self):
        self.a = None
        self.testo.clear()
        self.esito.clear()
        self.aggiorna()
        self.testo.clearFocus()

    def spedisci(self):
        testo = self.testo.toPlainText().strip()
        if testo and not self.invio and self.si_scrive:
            self.invio = True
            self.esito.clear()
            self.aggiorna()
            self.pubblica.emit(testo, self.a)

    def finito(self, video, errore, testo):
        """L'esito arriva anche dopo aver cambiato video: se non è andata il testo non si perde."""
        if video != self.video:
            if errore:
                self.bozze[video] = testo
            return
        self.invio = False
        if errore:
            self.esito.setText(errore)
            self.aggiorna()
        else:
            self.lascia()
            self.esito.setText(T("Pubblicato ✓"))
            self.aggiorna()


class Commenti(QScrollArea):
    rispondi = Signal(object)

    def __init__(self, rete, agente, paese, senza_emoji, scala):
        super().__init__(widgetResizable=True, objectName="commenti")
        self.rete, self.agente, self.paese, self.si_scrive = rete, agente, paese, False
        self.emoji = carattere_emoji()
        self.pulito = (lambda t: t) if self.emoji else (lambda t: " ".join(senza_emoji(t).split(" ")).strip())
        self.grande, self.piccola = int(34 * scala), int(24 * scala)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.voce, self.giro, self.seguito, self.occupato = None, 0, None, False
        self.risposte_web = []
        self.attesa = QTimer(self, singleShot=True, interval=350)
        self.attesa.timeout.connect(self.altri)
        self.verticalScrollBar().valueChanged.connect(self.scorre)
        self.verticalScrollBar().rangeChanged.connect(lambda *_: self.scorre())
        self.vuota()

    def vuota(self):
        dentro = QWidget(objectName="commento")
        self.colonna = QVBoxLayout(dentro)
        self.colonna.setContentsMargins(8, 4, 12, 12)
        self.colonna.setSpacing(2)
        self.testa = QLabel(objectName="tenue", wordWrap=True)
        self.colonna.addWidget(self.testa)
        self.colonna.addStretch(1)
        self.setWidget(dentro)      # quello di prima viene distrutto

    def mostra(self, voce):
        """Prepara i commenti di un video; se sono già quelli non fa niente."""
        if self.voce == voce["id"]:
            return
        self.ferma()
        self.voce = voce["id"]
        self.primo, self.seguito, self.visti = True, None, 0
        self.vuota()
        self.testa.setText(T("Carico i commenti…"))
        # Chi salta da uno Short all'altro non li chiede tutti.
        self.attesa.start()

    def ferma(self):
        self.giro += 1
        self.voce, self.occupato = None, False
        self.attesa.stop()
        in_corso, self.risposte_web = self.risposte_web, []
        for r in in_corso:
            r.abort()

    def scorre(self, *_):
        s = self.verticalScrollBar()
        if self.voce and self.visti and self.seguito is not None and s.value() > s.maximum() - 500:
            self.altri()

    def altri(self):
        if self.occupato or not self.voce:
            return
        self.occupato = True
        if self.seguito:
            self.chiedi({"continuation": self.seguito}, lambda d: self._arrivati(*leggi_yt.pagina(d), ""), self._errore)
        else:
            self.chiedi({"videoId": self.voce}, self._inizio, self._errore)

    def _inizio(self, d):
        self.seguito = leggi_yt.inizio(d)
        self.occupato = False
        if self.seguito:
            self.altri()
        else:
            self._arrivati([], None, "", "")

    def _errore(self, errore):
        self._arrivati([], None, "", errore)

    def aggiungi(self, c):
        """Un commento appena pubblicato va in cima."""
        self.testa.hide()
        self.colonna.insertWidget(1, Commento(self, c, self.grande))
        self.verticalScrollBar().setValue(0)

    def _arrivati(self, commenti, seguito, totale, errore):
        self.occupato = False
        if errore:
            # Il gettone resta: ripremendo la linguetta, o scorrendo, ci riprova.
            if not self.visti:
                self.testa.setText(T("Non riesco a caricare i commenti: ") + errore)
                self.voce = None
            return
        if self.primo and (commenti or seguito is None):
            self.testa.setText((T("{} commenti").format(totale) if totale else "") if commenti
                               else T("Qui non ci sono commenti."))
            self.testa.setVisible(bool(self.testa.text()))
            self.primo = False
        for c in commenti:
            self.colonna.insertWidget(self.colonna.count() - 1, Commento(self, c, self.grande))
        self.visti += len(commenti)
        self.seguito = seguito
        if not commenti and seguito is not None:
            self.altri()
        else:
            QTimer.singleShot(0, self.scorre)

    # --- rete --------------------------------------------------------------
    def _risposta(self, r, bene, male):
        giro = self.giro
        self.risposte_web.append(r)

        def finita():
            r.deleteLater()
            if giro != self.giro:
                return
            self.risposte_web.remove(r)
            corpo = bytes(r.readAll())
            try:
                if r.error() != QNetworkReply.NetworkError.NoError:
                    raise ValueError(r.errorString())
                d = json.loads(corpo) if corpo else None
                if not isinstance(d, dict):
                    raise ValueError(T("risposta vuota"))
            except ValueError as e:
                male(str(e)[:120])
                return
            bene(d)
        r.finished.connect(finita)

    def _domanda(self, url):
        q = QNetworkRequest(QUrl(url))
        q.setHeader(QNetworkRequest.KnownHeaders.UserAgentHeader, self.agente)
        q.setRawHeader(b"Accept-Language", lingua().encode())
        A = QNetworkRequest.Attribute
        for a in (A.CookieLoadControlAttribute, A.CookieSaveControlAttribute):
            q.setAttribute(a, QNetworkRequest.LoadControl.Manual)
        q.setTransferTimeout(12000)
        return q

    def chiedi(self, corpo, bene, male):
        """bene(risposta) oppure male(errore)."""
        q = self._domanda(YOUTUBE)
        q.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/json")
        contesto = {"client": {"clientName": "WEB", "clientVersion": VERSIONE_YT, "hl": lingua(), "gl": self.paese}}
        self._risposta(self.rete.post(q, json.dumps({"context": contesto, **corpo}).encode()), bene, male)

    def prendi_foto(self, etichetta, url, lato):
        k = self.devicePixelRatioF()
        if not url.startswith("https://"):
            return
        r = self.rete.get(self._domanda(url))
        giro = self.giro

        def arrivata():
            r.deleteLater()
            img = QImage()
            if giro != self.giro or not img.loadFromData(r.readAll()):
                return
            px = round(lato * k)
            img = img.scaled(px, px, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                             Qt.TransformationMode.SmoothTransformation)
            tonda = QPixmap(px, px)
            tonda.fill(QColor(0, 0, 0, 0))
            p = QPainter(tonda)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            forma = QPainterPath()
            forma.addEllipse(QRectF(0, 0, px, px))
            p.setClipPath(forma)
            p.drawImage(0, 0, img)
            p.end()
            tonda.setDevicePixelRatio(k)
            etichetta.setPixmap(tonda)
        r.finished.connect(arrivata)
