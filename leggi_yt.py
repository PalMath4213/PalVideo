"""Legge le risposte di YouTube con dentro i commenti: lo usano la finestra (commenti.py) e l'account (account.py)."""
import re


def tutti(dove, chiave):
    """Tutti i valori di una chiave, a qualunque profondità."""
    if isinstance(dove, dict):
        for k, v in dove.items():
            if k == chiave:
                yield v
            yield from tutti(v, chiave)
    elif isinstance(dove, list):
        for v in dove:
            yield from tutti(v, chiave)


def seguito(voci):
    """Il gettone della pagina dopo: è nell'ultimo elemento, fuori dalle risposte dei singoli commenti."""
    for v in voci:
        if "continuationItemRenderer" in v:
            return next(tutti(v, "token"), None)
    return None


def inizio(d):
    """Il gettone dei commenti nella pagina di un video o di uno Short."""
    for s in tutti(d, "itemSectionRenderer"):
        if s.get("sectionIdentifier") == "comment-item-section":
            return next(tutti(s, "token"), None)
    for s in tutti(d, "engagementPanelSectionListRenderer"):
        if s.get("panelIdentifier") == "engagement-panel-comments-section":
            return next(tutti(s.get("content"), "token"), None)
    return None


def commento(e, risposte=None):
    a, b, p = e.get("author") or {}, e.get("toolbar") or {}, e.get("properties") or {}
    return {"id": p.get("commentId") or "", "chi": a.get("displayName") or "", "foto": a.get("avatarThumbnailUrl") or "",
            "testo": (p.get("content") or {}).get("content") or "", "quando": p.get("publishedTime") or "",
            "mi_piace": (b.get("likeCountNotliked") or "").strip(), "autore": bool(a.get("isCreator")),
            "quante": (b.get("replyCount") or "").strip(), "risposte": risposte}


def pagina(d):
    """(commenti, gettone della pagina dopo, quanti in tutto)."""
    entita = {m.get("key"): m for m in tutti(d.get("frameworkUpdates"), "commentEntityPayload")}
    voci = [v for a in ("reloadContinuationItemsCommand", "appendContinuationItemsAction")
            for x in tutti(d.get("onResponseReceivedEndpoints"), a) for v in x.get("continuationItems") or []]
    commenti = []
    for v in voci:
        filo = v.get("commentThreadRenderer") or v
        e = entita.get(next(tutti(filo.get("commentViewModel"), "commentKey"), None))
        if e:
            commenti.append(commento(e, next(tutti(filo.get("replies"), "token"), None)))
    testa = next(tutti(d.get("onResponseReceivedEndpoints"), "commentsHeaderRenderer"), {})
    totale = "".join(r.get("text", "") for r in (testa.get("countText") or {}).get("runs") or [])
    return commenti, seguito(voci), re.sub(r"[^\d.,]*$", "", totale.strip()) if totale[:1].isdigit() else ""
