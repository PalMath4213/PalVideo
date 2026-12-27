#!/usr/bin/python3
"""Gli elenchi dell'account YouTube, stampati a pezzi appena arrivano (un JSON per riga).

Uso: account.py BROWSER home | seguiti [CANALE…] | shorts [SEGUITO]     BROWSER "-" = senza account
     account.py BROWSER commenta VIDEO COMMENTO    pubblica il testo preso da stdin
     account.py BROWSER piace VIDEO [si | no]      legge il «Mi piace», oppure lo mette o lo toglie
I cookie li legge yt-dlp e vanno solo a YouTube; qui non si stampano né si salvano.
"""
import base64
import io
import itertools
import json
import os
import sys
from importlib.util import find_spec

from yt_dlp import YoutubeDL, cookies
from yt_dlp.utils import YoutubeDLError

import accessi
import leggi_yt

SHORTS_PER_VOLTA = 24
MASSIMO = 180
CAMPI = ("id", "url", "title", "duration", "view_count", "channel", "channel_url", "live_status")


class Zitto:
    def debug(self, _): pass
    info = warning = error = debug


def nodi(n, chiave):
    if isinstance(n, dict):
        if chiave in n:
            yield n[chiave]
        for v in n.values():
            yield from nodi(v, chiave)
    elif isinstance(n, list):
        for v in n:
            yield from nodi(v, chiave)


def testo(n):
    if not isinstance(n, dict):
        return ""
    return n.get("simpleText") or n.get("content") or "".join(r.get("text", "") for r in n.get("runs") or [])


def stampa(voci, **altro):
    print(json.dumps({"entries": voci, **altro}), flush=True)


def elenco(y, indirizzo):
    """Le voci di una pagina; quelle successive si chiedono solo quando servono."""
    r = y.extract_info(indirizzo, ie_key="YoutubeTab", process=False)
    for e in r.get("entries") or []:
        if e and len(e.get("id") or "") == 11 and "/shorts/" not in (e.get("url") or ""):
            v = {k: e.get(k) for k in CAMPI}
            v["channel"] = v["channel"] or r.get("channel")
            v["channel_url"] = v["channel_url"] or r.get("channel_url")
            yield v


def video(y, indirizzi):
    # Un po' per uno: 12 dalla pagina dell'account, 3 da ogni canale.
    fonti = [(elenco(y, u), 12 if not i else 3) for i, u in enumerate(indirizzi)]
    tutti = 0
    while fonti and tutti < MASSIMO:
        for fonte in list(fonti):
            try:
                voci = list(itertools.islice(*fonte))
            except Exception:
                if len(indirizzi) == 1 or fonte[1] == 12:
                    if not tutti:
                        raise
                voci = []
            if not voci:
                fonti.remove(fonte)
                continue
            tutti += len(voci)
            stampa(voci)


def collegato(y, nome):
    """Una funzione che chiede a YouTube con l'accesso dell'account."""
    ie = y.get_info_extractor("YoutubeTab")
    ie.initialize()
    cfg = ie.extract_ytcfg(nome, ie._download_webpage("https://www.youtube.com/", nome))
    intestazioni, contesto = ie.generate_api_headers(ytcfg=cfg), ie._extract_context(cfg)
    return lambda cosa, corpo: ie._call_api(cosa, corpo, nome, headers=intestazioni, context=contesto)


def per_rispondere(chiedi, video, a):
    """Il necessario per rispondere a un commento: lo cerca come fa il link diretto, che lo mette in cima."""
    collegamento = base64.b64encode(b"z" + bytes([len(a)]) + a.encode() + b"\xa2\x02\x03\xc0\x01\x00").decode()
    inizio = leggi_yt.inizio(chiedi("next", {"videoId": video, "params": collegamento}))
    d = inizio and chiedi("next", {"continuation": inizio})
    chiave = next((v.get("toolbarSurfaceKey") for v in nodi(d, "commentViewModel") if v.get("commentId") == a), None)
    barra = next((b for b in nodi(d, "engagementToolbarSurfaceEntityPayload") if chiave and b.get("key") == chiave), {})
    return next(nodi(barra.get("replyCommand"), "createReplyParams"), None)


def commenta(y, video, verso):
    """Pubblica un commento, o la risposta al commento «verso». Un solo tentativo, per non pubblicarlo due volte."""
    scritto = sys.stdin.buffer.read().decode().strip()
    if not scritto:
        sys.exit("vuoto")
    chiedi = collegato(y, "commenta")
    if verso:
        # Una risposta ha l'id «padre.figlio»: se non si trova si risponde al padre, è lo stesso filo.
        trovati = (per_rispondere(chiedi, video, a) for a in dict.fromkeys((verso, verso.partition(".")[0])))
        dove, corpo = "comment/create_comment_reply", {"createReplyParams": next(filter(None, trovati), None)}
    else:
        inizio = leggi_yt.inizio(chiedi("next", {"videoId": video}))
        casella = inizio and next(nodi(chiedi("next", {"continuation": inizio}), "commentSimpleboxRenderer"), None)
        if not casella:
            sys.exit("chiusi")
        # Di solito la casella dice con cosa pubblicare; altrimenti basta il video.
        dove, corpo = "comment/create_comment", {
            "createCommentParams": next(nodi(casella, "createCommentParams"), None)
            or base64.urlsafe_b64encode(b"\x12\x0b" + video.encode() + b"*\x02\x08\x00P\x07").decode()}
    if not all(corpo.values()):
        sys.exit("chiusi")
    try:
        r = chiedi(dove, {**corpo, "commentText": scritto})
    except Exception as e:
        codice = getattr(getattr(e, "cause", None), "status", 0)
        # Un errore 4xx è un no; se invece cade la rete il commento può essere partito.
        sys.exit(f"rifiutato: errore {codice}" if 400 <= (codice or 0) < 500 else "incerto")
    errore = next((testo(t) for m in nodi(r, "errorMessage") for t in nodi(m, "text")), "")
    nuovo = next(nodi(r, "commentEntityPayload"), None)
    bene = nuovo or any(a.get("status") == "STATUS_SUCCEEDED" for a in nodi(r, "actionResult") if isinstance(a, dict))
    if errore:
        sys.exit("rifiutato: " + " ".join(errore.split()))
    if not bene:
        sys.exit("incerto")
    print(json.dumps({"fatto": True, "commento": leggi_yt.commento(nuovo) if nuovo else None}), flush=True)


def piace(y, video, metti=""):
    chiedi = collegato(y, "piace")
    if metti:
        chiedi("like/like" if metti == "si" else "like/removelike", {"target": {"videoId": video}})
        si = metti == "si"
    else:
        stati = nodi(chiedi("next", {"videoId": video}), "likeStatusEntity")
        si = any(s.get("likeStatus") == "LIKE" for s in stati if isinstance(s, dict))
    print(json.dumps({"piace": si}), flush=True)


def shorts(y, seguito):
    chiedi = collegato(y, "shorts")
    visti = set()
    for _ in range(20):
        d = chiedi("reel/reel_watch_sequence",
                   {"continuation": seguito} if seguito else {"sequenceParams": "CA8%3D"})
        voci = []
        for e in d.get("entries") or []:
            ident = next(nodi(e, "reelWatchEndpoint"), {}).get("videoId")
            if not ident or ident in visti or next(nodi(e, "adClientParams"), None):
                continue
            visti.add(ident)
            titolo = next((testo(t) or testo(t.get("text")) for k in ("reelTitleText", "videoTitle",
                           "shortsVideoTitleViewModel") for t in nodi(e, k) if isinstance(t, dict)), "")
            voci.append({"id": ident, "title": titolo})
        seguito = next(nodi(d.get("continuationEndpoint"), "token"), None)
        if voci:
            stampa(voci, seguito=seguito)
        if not seguito or len(visti) >= SHORTS_PER_VOLTA:
            break


def apri(opzioni, browser, profilo):
    """YoutubeDL con l'accesso del browser. I Chromium su Linux possono avere la chiave in posti diversi: si provano."""
    if browser == "google":
        try:
            with open(profilo, encoding="latin-1") as f:
                opzioni["cookiefile"] = io.StringIO(f.read())
            y = YoutubeDL(opzioni)
            if y.get_info_extractor("YoutubeTab").is_authenticated:
                return y
        except (OSError, YoutubeDLError):
            pass
        sys.exit("no-access")
    if browser not in cookies.SUPPORTED_BROWSERS:
        return YoutubeDL(opzioni)
    opzioni["cookiesfrombrowser"] = (browser, profilo or None, None, None)
    prova, trovate = 0, None

    def chiave(*_):
        nonlocal trovate
        if trovate is None:
            trovate = accessi.chiavi(browser)
        return trovate[prova] if prova < len(trovate) else b""
    if sys.platform.startswith("linux") and browser != "firefox":
        if find_spec("jeepney"):        # senza, fa yt-dlp a modo suo
            cookies._get_linux_keyring_password = chiave
    while True:
        y = YoutubeDL(opzioni)
        if y.get_info_extractor("YoutubeTab").is_authenticated:
            return y
        prova += 1
        if prova >= len(trovate or []):
            sys.exit("no-access")


def conserva(dove, cookie):
    """YouTube ogni tanto rinnova i cookie: tiene quelli nuovi, se nel frattempo l'account non è stato scollegato."""
    if "LOGIN_INFO" not in cookie or not os.path.exists(dove):
        return
    provvisorio = f"{dove}.{os.getpid()}.tmp"
    try:
        with open(os.open(provvisorio, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="latin-1") as f:
            f.write(cookie)
        os.replace(provvisorio, dove)
    except (OSError, UnicodeError):
        if os.path.exists(provvisorio):
            os.remove(provvisorio)


def main():
    browser, _, profilo = sys.argv[1].partition(":")
    modo, resto = sys.argv[2], sys.argv[3:]
    opzioni = {"logger": Zitto(), "socket_timeout": 15, "extract_flat": True, "lazy_playlist": True,
               "extractor_args": {"youtube": {"lang": [os.environ.get("PALVIDEO_LINGUA") or "it"]}}}
    with apri(opzioni, browser, profilo) as y:
        if modo == "shorts":
            shorts(y, resto[0] if resto else None)
        elif modo == "commenta":
            commenta(y, *resto)
        elif modo == "piace":
            piace(y, *resto)
        elif modo != "prova":
            pagina = {"home": ["https://www.youtube.com/feed/recommended"],
                      "seguiti": ["https://www.youtube.com/feed/subscriptions"]}[modo]
            video(y, pagina + resto)
    if browser == "google":
        # Uscendo dal «with» yt-dlp ci ha riscritto i cookie, ma dopo tanti zeri quanti erano i caratteri di prima.
        conserva(profilo, opzioni["cookiefile"].getvalue().lstrip("\0"))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        sys.exit(f"{type(e).__name__}: {e}".splitlines()[0][:300])
