"""La finestra per accedere a YouTube con Google, per chi non ha un browser da cui prendere l'accesso.

    accesso.py FILE_DEI_COOKIE LINGUA

È la pagina vera di Google: password e codici li vede solo Google. Finito l'accesso scrive in FILE_DEI_COOKIE, leggibile
solo dall'utente, i cookie di youtube.com e stampa «fatto». Il resto della navigazione sta in memoria e sparisce.
"""
import os
import sys
import time

if os.path.exists("/.flatpak-info"):
    # Dentro Flatpak Chromium non può creare la sua gabbia: c'è già quella di Flatpak.
    os.environ["QTWEBENGINE_DISABLE_SANDBOX"] = "1"

from PySide6.QtCore import QEvent, QTimer, QUrl
from PySide6.QtGui import QIcon
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication

INIZIO = ("https://accounts.google.com/ServiceLogin?service=youtube&hl={0}"
          "&continue=https%3A%2F%2Fwww.youtube.com%2Fsignin%3F"
          "action_handle_signin%3Dtrue%26app%3Ddesktop%26hl%3D{0}%26next%3D%252F")
SERVONO = ({"LOGIN_INFO"}, {"SAPISID", "__Secure-3PAPISID"})      # uno per gruppo: con questi l'accesso è completo


class Pagina(QWebEnginePage):
    def javaScriptConsoleMessage(self, *_):
        pass

    def acceptNavigationRequest(self, url, tipo, principale):
        # Google può passare per altri suoi indirizzi, o per la pagina di accesso di una scuola: basta che sia https.
        return not principale or url.scheme() in ("https", "about")

    def createWindow(self, _):
        return self         # niente altre finestre: si apre tutto qui


class Accesso:
    def __init__(self, dove, lingua):
        self.dove, self.cookie = dove, {}
        self.profilo = QWebEngineProfile()          # senza nome: non scrive niente su disco
        self.profilo.setHttpAcceptLanguage(lingua)
        c = self.profilo.cookieStore()
        c.cookieAdded.connect(self.preso)
        c.cookieRemoved.connect(self.perso)
        self.vista = QWebEngineView()
        self.pagina = Pagina(self.profilo, self.vista)
        self.vista.setPage(self.pagina)
        self.pagina.setAudioMuted(True)
        self.vista.resize(560, 760)
        self.pagina.urlChanged.connect(self.titolo)
        self.pagina.load(QUrl(INIZIO.format(lingua)))
        self.vista.show()
        self.giro = QTimer(interval=500)
        self.giro.timeout.connect(self.guarda)
        self.giro.start()

    def titolo(self, url):
        """In cima si vede sempre su quale sito si sta scrivendo."""
        self.vista.setWindowTitle(f"{url.host()} · PalVideo")

    @staticmethod
    def chiave(c):
        return c.domain(), c.path(), bytes(c.name()).decode("latin-1")

    def preso(self, c):
        if c.domain().lstrip(".") in ("youtube.com", "www.youtube.com"):
            self.cookie[self.chiave(c)] = c

    def perso(self, c):
        k = self.chiave(c)
        if k in self.cookie and self.cookie[k].value() == c.value():
            del self.cookie[k]

    def guarda(self):
        nomi = {k[2] for k in self.cookie}
        if self.pagina.url().host() == "www.youtube.com" and all(nomi & g for g in SERVONO):
            self.giro.stop()
            self.vista.hide()
            # Un attimo perché YouTube finisca di dare i suoi cookie.
            QTimer.singleShot(1500, self.scrivi)

    def scrivi(self):
        righe = ["# Netscape HTTP Cookie File"]
        for (dominio, percorso, nome), c in self.cookie.items():
            valore = bytes(c.value()).decode("latin-1")
            if any(x in nome + valore + percorso for x in "\t\r\n"):
                continue
            scade = 0 if c.isSessionCookie() else c.expirationDate().toSecsSinceEpoch()
            if not scade or scade > time.time():
                righe.append("\t".join([dominio, "TRUE" if dominio.startswith(".") else "FALSE", percorso,
                                        "TRUE" if c.isSecure() else "FALSE", str(scade), nome, valore]))
        provvisorio = self.dove + ".tmp"
        with open(os.open(provvisorio, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="latin-1") as f:
            f.write("\n".join(righe) + "\n")
        os.replace(provvisorio, self.dove)
        print("fatto", flush=True)
        QApplication.quit()


def avvia(dove, lingua):
    app = QApplication(["PalVideo"])
    app.setDesktopFileName("org.palvideo.PalVideo")
    app.setWindowIcon(QIcon(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icona.svg")))
    app.setQuitOnLastWindowClosed(True)
    a = Accesso(dove, lingua)
    app.exec()
    a.giro.stop()
    a.vista.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    a.profilo.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    avvia(*sys.argv[1:3])
