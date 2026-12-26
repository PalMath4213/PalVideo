"""Scarica il motore web che serve solo per accedere con Google: i pezzi necessari di Qt WebEngine, presi da PyPI.

    motore.py DESTINAZIONE LIBRERIE

Legge da PyPI solo i file che servono (i pacchetti interi sono molto più grandi) e copia da LIBRERIE, le librerie di
PalVideo, quelli che ci sono già uguali. L'elenco dei file di ogni pacchetto ha l'impronta scritta qui sotto, e
ogni file ha la sua nell'elenco. Scrive righe con i byte fatti e quelli totali.
"""
import base64
import csv
import hashlib
import io
import os
import re
import shutil
import sys
import urllib.request
import zipfile

VERSIONE = "6.12.1"
WINDOWS = os.name == "nt"
PACCHETTI = {
    "linux": [
        ("https://files.pythonhosted.org/packages/09/5d/9312919bf4b9697d55eab81345e7e549e0d45f0414452ef7624782f5721e/"
         "shiboken6-6.12.1-cp310-abi3-manylinux_2_34_x86_64.whl", 296599,
         "93b1b962ddf42e123891995618a6d79e117bd650a14a0dfafd024f3f86536f55"),
        ("https://files.pythonhosted.org/packages/84/58/7ecca315073e1ef37bacc1d5afcf005cb91a9ca1c98224d17cfd7bb252f4/"
         "pyside6_essentials-6.12.1-cp310-abi3-manylinux_2_34_x86_64.whl", 84588205,
         "685fe0a2727708d52935dd6496642779710436460f7d5806bd4c8311ee113b68"),
        ("https://files.pythonhosted.org/packages/dc/de/e479c2f6debdb365029c5e7270636732900d12fcecbe0d6ffb9b1cb0e511/"
         "pyside6_addons-6.12.1-cp310-abi3-manylinux_2_34_x86_64.whl", 59355089,
         "2150b279a7ba210c530cdf185abbc13ba22700b111a2a78e73d50e9b52311dfe"),
        ("https://files.pythonhosted.org/packages/e0/7b/73f8ff53d41a89348ab63a83699662bda365810c3fe975f8169e4a255cfb/"
         "pyside6_webengine-6.12.1.140-cp310-abi3-manylinux_2_34_x86_64.whl", 117038031,
         "6a4620886db8d518c3b0938cfbec3edc090bd395930553d13430c46205f086a4"),
    ],
    "win": [
        ("https://files.pythonhosted.org/packages/d7/6e/afda9ab9c5a148af65ac154815b1a857407e35c3b9a629bf08bceb308ff2/"
         "shiboken6-6.12.1-cp310-abi3-win_amd64.whl", 1284082,
         "f8c69ef74d42e86229af8c09a0e10db8fe53593264b907462ef5e6ee2311d25c"),
        ("https://files.pythonhosted.org/packages/6f/f0/8db372b4730d9a847edd7c1007f23a468e5ee529a322a2e7d26fc788186f/"
         "pyside6_essentials-6.12.1-cp310-abi3-win_amd64.whl", 81906382,
         "0d8685e969b7da0208410e15ea7a50b7a39b8c95ae8c90c0a62ab1adf321a1f0"),
        ("https://files.pythonhosted.org/packages/0a/26/fcf4afdbba5c9594b3dab24891363561ef1aafbcbd966914ab834923315e/"
         "pyside6_addons-6.12.1-cp310-abi3-win_amd64.whl", 40544147,
         "ceb6ce410f4ffc25bf220830a78127199716642cc32d81138126d85947e9405e"),
        ("https://files.pythonhosted.org/packages/ee/09/342258fc4f1aa13ac3e7052a83d5ad92fdc2bbbceca6a7f47963efee08f8/"
         "pyside6_webengine-6.12.1.140-cp310-abi3-win_amd64.whl", 131976157,
         "727ea6d8897a057230e7a968b3f7e8a4c80208e363552be6ddb3d37a5b44e9cc"),
    ],
}
MODULI = "Core Gui Widgets Network PrintSupport WebChannel WebEngineCore WebEngineWidgets"
LIBRERIE = MODULI + (" DBus XcbQpa OpenGL OpenGLWidgets Positioning Qml QmlMeta QmlModels QmlWorkerScript Quick"
                     " QuickWidgets")
SCELTI = re.compile(
    r"shiboken6/(?!.*\.pyi$).*|PySide6/(__init__|_config|_git_pyside_version)\.py|PySide6/support/.*\.py|"
    rf"PySide6/Qt({'|'.join(MODULI.split())})(\.abi3\.so|\.pyd)|"
    rf"PySide6/(Qt/lib/libQt6({'|'.join(LIBRERIE.split())})\.so\.6|Qt6({'|'.join(LIBRERIE.split())})\.dll)|"
    r"PySide6/(Qt/lib/libicu\w+\.so\.\d+|libpyside6\.abi3\.so[\d.]*|pyside6\.abi3\.dll|(msvcp|vcruntime|concrt)\w*\.dll)|"
    r"PySide6/(Qt/)?plugins/(platforms/(libqxcb|qwindows)|xcbglintegrations/|tls/(?!.*schannel)|"
    r"imageformats/.*q(jpeg|webp))[\w.-]*|"
    r"PySide6/(Qt/libexec/|)(QtWebEngineProcess(\.exe)?|qt\.conf)|"
    r"PySide6/(Qt/)?resources/(?!.*(devtools|debug)).*|PySide6/(Qt/)?translations/qtwebengine_locales/(it|en-US)\.pak")


def cartella(aggiunte):
    return os.path.join(aggiunte, "web-" + VERSIONE)


class Remoto(io.RawIOBase):
    """Un file su un sito, letto a pezzi."""

    def __init__(self, url, lungo):
        super().__init__()
        self.url, self.lungo, self.qui, self.pezzo, self.inizio = url, lungo, 0, b"", 0

    def readable(self):
        return True

    seekable = readable

    def tell(self):
        return self.qui

    def seek(self, dove, da=0):
        self.qui = dove + (0, self.qui, self.lungo)[da]
        return self.qui

    def read(self, quanti=-1):
        quanti = min(quanti if quanti >= 0 else self.lungo, self.lungo - self.qui)
        if quanti <= 0:
            return b""
        if not (self.inizio <= self.qui and self.qui + quanti <= self.inizio + len(self.pezzo)):
            fine = min(self.lungo, self.qui + max(quanti, 4 << 20))
            q = urllib.request.Request(self.url, headers={"Range": f"bytes={self.qui}-{fine - 1}",
                                                          "User-Agent": "PalVideo"})
            for volta in range(3):
                try:
                    with urllib.request.urlopen(q, timeout=30) as r:
                        self.pezzo = r.read()
                    if len(self.pezzo) == fine - self.qui:
                        break
                except OSError:
                    if volta == 2:
                        raise
            else:
                raise OSError("risposta incompleta")
            self.inizio = self.qui
        dati = self.pezzo[self.qui - self.inizio:self.qui - self.inizio + quanti]
        self.qui += len(dati)
        return dati


def impronta(percorso):
    h = hashlib.sha256()
    with open(percorso, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.digest()


def scarica(finale, librerie):
    provvisoria = finale + ".tmp"
    shutil.rmtree(provvisoria, ignore_errors=True)
    lavoro, totale, fatti = [], 0, 0
    for url, lungo, atteso in PACCHETTI["win" if WINDOWS else "linux"]:
        z = zipfile.ZipFile(Remoto(url, lungo))
        elenco = z.read(next(n for n in z.namelist() if n.endswith(".dist-info/RECORD")))
        if hashlib.sha256(elenco).hexdigest() != atteso:
            raise ValueError("elenco diverso dal previsto")
        impronte = {r[0]: r[1] for r in csv.reader(io.StringIO(elenco.decode()))}
        for i in z.infolist():
            if SCELTI.fullmatch(i.filename) and not i.is_dir() and ".." not in i.filename:
                vera = base64.urlsafe_b64decode(impronte[i.filename].removeprefix("sha256=") + "=")
                gia = os.path.join(librerie, *i.filename.split("/"))
                uguale = os.path.isfile(gia) and os.path.getsize(gia) == i.file_size and impronta(gia) == vera
                lavoro.append((z, i, vera, gia if uguale else ""))
                totale += 0 if uguale else i.compress_size
    print(0, totale, flush=True)
    for z, i, vera, gia in lavoro:
        dove = os.path.join(provvisoria, *i.filename.split("/"))
        os.makedirs(os.path.dirname(dove), exist_ok=True)
        if gia:
            shutil.copyfile(gia, dove)
        else:
            h, prima = hashlib.sha256(), fatti
            with z.open(i) as da, open(dove, "wb") as a:
                while b := da.read(1 << 20):
                    a.write(b)
                    h.update(b)
                    fatti = prima + i.compress_size * a.tell() // max(1, i.file_size)
                    print(fatti, totale, flush=True)
            fatti = prima + i.compress_size
            if h.digest() != vera:
                raise ValueError(i.filename + " è danneggiato")
        if "QtWebEngineProcess" in dove:
            os.chmod(dove, 0o755)
    # Le librerie di sistema che il pacchetto si porta dietro (per esempio libxcb-cursor nell'AppImage).
    sue, mie = os.path.join(librerie, "PySide6", "Qt", "lib"), os.path.join(provvisoria, "PySide6", "Qt", "lib")
    if os.path.isdir(sue) and os.path.isdir(mie):
        for n in os.listdir(sue):
            if not n.startswith(("libQt6", "libicu")) and not os.path.exists(os.path.join(mie, n)):
                shutil.copyfile(os.path.join(sue, n), os.path.join(mie, n))
    shutil.rmtree(finale, ignore_errors=True)
    os.replace(provvisoria, finale)


if __name__ == "__main__":
    try:
        os.makedirs(os.path.dirname(sys.argv[1]), exist_ok=True)
        scarica(*sys.argv[1:3])
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
        shutil.rmtree(sys.argv[1] + ".tmp", ignore_errors=True)
        sys.exit(str(e) or type(e).__name__)
