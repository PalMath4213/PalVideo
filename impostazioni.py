"""La finestra Impostazioni: ogni scelta vale subito e resta salvata."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
                               QVBoxLayout, QWidget)

from lingue import LINGUE, T, nome_lingua

VELOCITA = ["0.5", "0.75", "1", "1.25", "1.5", "1.75", "2"]
# Quanto audio tenere pronto, in millesimi: se il computer è occupato, con poco si sente gracchiare.
SCORTE = {"normale": 300, "ampia": 900}


class Impostazioni(QDialog):
    def __init__(self, f, qualita, colori, versione, da_launcher):
        super().__init__(f)
        self.f, self.dati = f, f.dati
        k = f.scala
        self.setWindowTitle(T("Impostazioni"))
        tutto = QVBoxLayout(self)
        tutto.setContentsMargins(0, 0, 0, 14)
        area = QScrollArea(widgetResizable=True)
        area.setFrameShape(QScrollArea.Shape.NoFrame)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        foglio = QWidget()
        self.righe = QVBoxLayout(foglio)
        self.righe.setContentsMargins(24, 14, 24, 14)
        self.righe.setSpacing(8)
        area.setWidget(foglio)
        tutto.addWidget(area, 1)

        nomi = [(q, q + "p" + {"2160": " (4K)", "1440": " (2K)", "1080": " (Full HD)"}.get(q, "")) for q in qualita]
        self.gruppo(T("Qualità"))
        self.scelta("qualita", T("Video"), nomi, f.cambia_qualita)
        self.scelta("qualita_shorts", T("Shorts"), [("", T("Come i video")), *nomi], f.cambia_qualita)
        self.spunta("fps30", T("Preferisci 30 fotogrammi al secondo"), f.cambia_qualita,
                    T("Meno fluido, ma più leggero. I video che ci sono solo a 60 restano a 60."))
        self.spunta("scheda", T("Usa la scheda video per i filmati"), f.regola_lettore,
                    T("Toglilo solo se vedi immagini rovinate o lo schermo nero."))

        self.gruppo(T("Riproduzione"))
        self.scelta("audio", T("Lingua dei video"), [("", T("Originale"))] + sorted(
            ((c, nome_lingua(c)) for c in LINGUE), key=lambda v: v[1]), f.cambia_lingua_video,
                    T("Se il video è doppiato nella lingua che scegli parte così, altrimenti in originale. Per un video "
                      "solo si cambia dall'ingranaggio nel lettore."))
        self.scelta("velocita", T("Velocità iniziale"), [(v, v.replace(".", T(",")) + "×") for v in VELOCITA],
                    f.regola_lettore)
        self.scelta("scorta", T("Audio"), [("normale", T("Normale")), ("ampia", T("Più stabile"))], f.regola_lettore,
                    T("Se l'audio gracchia scegli «Più stabile»: il volume però cambia con quasi un secondo di ritardo."))
        self.spunta("riprendi", T("Riprendi i video da dove li avevi lasciati"))
        self.spunta("successivo", T("Passa da solo al video successivo"))
        self.spunta("sottotitoli", T("Mostra sempre i sottotitoli, se ci sono"))

        self.gruppo(T("Aspetto"))
        c = self.scelta("colore", T("Colore"), [(n, T(n)) for n in colori], f.applica_colore)
        for i, valore in enumerate(colori.values()):
            pix = QPixmap(16, 16)
            pix.fill(QColor(valore))
            c.setItemIcon(i, QIcon(pix))
        lingue = self.scelta("lingua", "Lingua / Language",
                             [("", T("Come il sistema")), ("it", "Italiano"), ("en", "English")], salva=False)
        lingue.activated.connect(lambda _: self.cambia_lingua(lingue.currentData()))

        self.gruppo(T("Cronologia"))
        self.spunta("ricorda", T("Ricorda i video che guardo"))
        self.pulsanti((T("Cancella la cronologia…"), f.cancella_cronologia))

        self.gruppo(T("Aggiornamenti"))
        self.spunta("aggiorna", T("Aggiorna yt-dlp da solo") if da_launcher else T("Aggiornamenti automatici"))
        pulsanti = [(T("Aggiorna yt-dlp ({})").format(f.ytdlp), lambda: f.aggiorna_ytdlp())]
        if da_launcher:
            self.nota(T("PalVideo {} si aggiorna da PalLauncher").format(versione))
        else:
            pulsanti.insert(0, (T("Cerca aggiornamenti ({})").format(versione), lambda: f.cerca_aggiornamenti()))
        self.pulsanti(*pulsanti)
        self.righe.addStretch(1)

        sotto = QHBoxLayout()
        sotto.setContentsMargins(24, 0, 24, 0)
        sotto.addStretch(1)
        fine = QPushButton(T("Fatto"), objectName="forte", default=True)
        fine.clicked.connect(self.accept)
        sotto.addWidget(fine)
        tutto.addLayout(sotto)
        self.resize(int(560 * k), min(int(760 * k), f.screen().availableGeometry().height() - 60))

    def gruppo(self, nome):
        self.righe.addSpacing(8)
        self.righe.addWidget(QLabel(nome, objectName="domanda"))
        self.modulo = None

    def nota(self, testo):
        if testo:
            self.modulo = None
            self.righe.addWidget(QLabel(testo, objectName="nota", wordWrap=True))

    def salva(self, chiave, valore, poi):
        if self.dati[chiave] != valore:
            self.f.imposta(chiave, valore)
            if poi:
                poi()

    def scelta(self, chiave, nome, voci, poi=None, nota="", salva=True):
        if not self.modulo:         # le scelte vicine stanno incolonnate
            self.modulo = QFormLayout()
            self.modulo.setHorizontalSpacing(18)
            self.modulo.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            self.modulo.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            self.righe.addLayout(self.modulo)
        c = QComboBox()
        c.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        c.wheelEvent = lambda e: e.ignore()     # la rotella scorre la pagina, non cambia le scelte
        for valore, scritta in voci:
            c.addItem(scritta, valore)
        c.setCurrentIndex(max(0, c.findData(self.dati[chiave])))
        if salva:
            c.activated.connect(lambda _: self.salva(chiave, c.currentData(), poi))
        self.modulo.addRow(nome, c)
        self.nota(nota)
        return c

    def spunta(self, chiave, nome, poi=None, nota=""):
        self.modulo = None
        c = QCheckBox(nome, checked=bool(self.dati[chiave]))
        c.toggled.connect(lambda si: self.salva(chiave, si, poi))
        self.righe.addWidget(c)
        self.nota(nota)

    def pulsanti(self, *voci):
        riga = QHBoxLayout()
        for nome, fai in voci:
            b = QPushButton(nome, autoDefault=False)
            b.clicked.connect(lambda _=False, x=fai: x())
            riga.addWidget(b)
        riga.addStretch(1)
        self.righe.addLayout(riga)

    def cambia_lingua(self, codice):
        self.accept()
        QTimer.singleShot(0, lambda: self.f.cambia_lingua(codice))
