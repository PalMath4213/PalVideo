"""I browser da cui PalVideo può prendere l'accesso a YouTube: dove sono i profili e le chiavi dei cookie.

Con --flatpak stampa le cartelle da rendere leggibili nel pacchetto Flatpak.
"""
import glob
import json
import os
import sys

WINDOWS = os.name == "nt"
CASA = os.path.expanduser("~")
FIREFOX = [".var/app/org.mozilla.firefox/config/mozilla/firefox", ".var/app/org.mozilla.firefox/.mozilla/firefox",
           ".mozilla/firefox", ".config/mozilla/firefox", "snap/firefox/common/.mozilla/firefox"]
# nome mostrato, nome per yt-dlp, cartella in ~/.config, Flatpak, cartella in AppData di Windows
CHROMIUM = [
    ("Brave", "brave", "BraveSoftware/Brave-Browser", "com.brave.Browser", "BraveSoftware/Brave-Browser"),
    ("Brave Beta", "brave", "BraveSoftware/Brave-Browser-Beta", "", "BraveSoftware/Brave-Browser-Beta"),
    ("Brave Nightly", "brave", "BraveSoftware/Brave-Browser-Nightly", "", "BraveSoftware/Brave-Browser-Nightly"),
    ("Chrome", "chrome", "google-chrome", "com.google.Chrome", "Google/Chrome"),
    ("Chrome Beta", "chrome", "google-chrome-beta", "", "Google/Chrome Beta"),
    ("Chrome Dev", "chrome", "google-chrome-unstable", "com.google.ChromeDev", "Google/Chrome Dev"),
    ("Chromium", "chromium", "chromium", "org.chromium.Chromium", "Chromium"),
    ("Ungoogled Chromium", "chromium", "", "io.github.ungoogled_software.ungoogled_chromium", ""),
    ("Edge", "edge", "microsoft-edge", "com.microsoft.Edge", "Microsoft/Edge"),
    ("Vivaldi", "vivaldi", "vivaldi", "com.vivaldi.Vivaldi", "Vivaldi"),
    ("Opera", "chromium", "opera", "com.opera.Opera", "Opera Software/Opera Stable"),
    ("Thorium", "chromium", "thorium", "", "Thorium"),
]
SNAP = {"Chromium": "snap/chromium/common/chromium", "Brave": "snap/brave/current/.config/BraveSoftware/Brave-Browser",
        "Opera": "snap/opera/current/.config/opera"}
CARTELLA_FLATPAK = {"Ungoogled Chromium": "chromium"}


def cartelle():
    """(nome, nome per yt-dlp, cartella) dei Chromium conosciuti."""
    for nome, tipo, config, flatpak, windows in CHROMIUM:
        if WINDOWS:
            if windows:
                yield nome, tipo, os.path.join(os.environ.get("LOCALAPPDATA", ""), *windows.split("/"), "User Data")
                yield nome, tipo, os.path.join(os.environ.get("APPDATA", ""), *windows.split("/"))
            continue
        if config:
            yield nome, tipo, os.path.join(CASA, ".config", config)
        if flatpak:
            yield nome, tipo, os.path.join(CASA, ".var/app", flatpak, "config", config or CARTELLA_FLATPAK[nome])
        if nome in SNAP:
            yield nome, tipo, os.path.join(CASA, SNAP[nome])


def altre():
    """Altri browser fatti con Chromium, riconosciuti da come è fatta la cartella."""
    if WINDOWS:
        base = os.environ.get("LOCALAPPDATA", "")
        schemi = [os.path.join(base, *x, "User Data") for x in (("*",), ("*", "*"))]
    else:
        schemi = [os.path.join(CASA, x) for x in (".config/*", ".config/*/*", ".var/app/*/config/*",
                                                  ".var/app/*/config/*/*")]
    for schema in schemi:
        for stato in glob.glob(os.path.join(schema, "Local State")):
            c = os.path.dirname(stato)
            nome = os.path.basename(os.path.dirname(c) if WINDOWS else c)
            yield nome.replace("-", " ").title(), "chromium", c


def profili_firefox():
    if WINDOWS:
        schemi = [os.path.join(os.environ.get("APPDATA", ""), "Mozilla", "Firefox", "Profiles")]
    else:
        schemi = [os.path.join(CASA, x) for x in FIREFOX]
    return [f for x in schemi for f in glob.glob(os.path.join(x, "*", "cookies.sqlite"))]


def trova():
    """([(account, nome da mostrare)], [browser che non lasciano leggere i cookie])."""
    fatti, bloccati, viste = [], [], set()
    if profili_firefox():
        fatti.append(("firefox", "Firefox"))
    for nome, tipo, cartella in [*cartelle(), *altre()]:
        vera = os.path.realpath(cartella)
        if vera in viste:
            continue
        viste.add(vera)
        profili = sorted({os.path.join(cartella, os.path.relpath(f, cartella).split(os.sep)[0])
                          for x in ("Default", "Profile *") for y in ("Cookies", os.path.join("Network", "Cookies"))
                          for f in glob.glob(os.path.join(glob.escape(cartella), x, y))})
        if not profili:
            continue
        try:
            with open(os.path.join(cartella, "Local State"), encoding="utf-8") as f:
                stato = json.load(f)
        except (OSError, ValueError):
            stato = {}
        # Su Windows i Chromium recenti legano i cookie al programma stesso: nessun altro li può leggere.
        if WINDOWS and (stato.get("os_crypt") or {}).get("app_bound_encrypted_key"):
            bloccati.append(nome)
            continue
        nomi = (stato.get("profile") or {}).get("info_cache") or {}
        for p in profili:
            come = (nomi.get(os.path.basename(p)) or {}).get("name") or os.path.basename(p)
            fatti.append((f"{tipo}:{p}", f"{nome} ({come})" if len(profili) > 1 else nome))
    return fatti, bloccati


def nome_di(account):
    return next((n for a, n in trova()[0] if a == account), account.partition(":")[0].capitalize())


def file_google():
    """I cookie di chi è entrato con «Accedi con Google» (accesso.py)."""
    base = os.environ.get("APPDATA") if WINDOWS else os.environ.get("XDG_DATA_HOME")
    return os.path.join(base or os.path.join(CASA, ".local/share"), "PalVideo" if WINDOWS else "palvideo",
                        "accesso-google.txt")


def percorso(account):
    """In Flatpak ~/.config è un'altra: il profilo di Firefox va indicato per esteso."""
    if account == "google":
        return "google:" + file_google()
    if account != "firefox" or not os.environ.get("FLATPAK_ID"):
        return account
    trovati = profili_firefox()
    return "firefox:" + os.path.dirname(max(trovati, key=os.path.getmtime)) if trovati else account


# --- chiavi dei cookie dei Chromium su Linux ------------------------------
ETICHETTE = ["Chrome", "Chromium", "Brave", "Vivaldi", "Microsoft Edge", "Opera"]


def _chiedi(bus, dove, metodo, firma, *valori, attesa=10):
    from jeepney import MessageType, new_method_call
    r = bus.send_and_get_reply(new_method_call(dove, metodo, firma or None, valori), timeout=attesa)
    if r.header.message_type == MessageType.error:
        raise OSError(str(r.body))
    return r.body


def _kwallet(bus, etichette, numero):
    from jeepney import DBusAddress
    k = DBusAddress(f"/modules/kwalletd{numero}", f"org.kde.kwalletd{numero}", "org.kde.KWallet")
    archivio = _chiedi(bus, k, "networkWallet", "")[0]
    # Prima guarda se la chiave c'è: così il portafogli non chiede permessi per niente.
    ci_sono = [e for e in etichette
               if not _chiedi(bus, k, "keyDoesNotExist", "sss", archivio, f"{e} Keys", f"{e} Safe Storage")[0]]
    if not ci_sono:
        return []
    maniglia = _chiedi(bus, k, "open", "sxs", archivio, 0, "PalVideo", attesa=90)[0]
    if maniglia < 0:
        return []
    return [_chiedi(bus, k, "readPassword", "isss", maniglia, f"{e} Keys", f"{e} Safe Storage", "PalVideo")[0].encode()
            for e in ci_sono]


def _segreti(bus, etichette):
    from jeepney import DBusAddress
    nome, base = "org.freedesktop.secrets", "org.freedesktop.Secret."
    servizio = DBusAddress("/org/freedesktop/secrets", nome, base + "Service")
    sessione = _chiedi(bus, servizio, "OpenSession", "sv", "plain", ("s", ""))[1]
    # Chiede solo le chiavi dei Chromium, non le altre password.
    liberi, chiusi = _chiedi(bus, servizio, "SearchItems", "a{ss}",
                             {"xdg:schema": "chrome_libsecret_os_crypt_password_v2"})
    if chiusi:
        liberi = liberi + _chiedi(bus, servizio, "Unlock", "ao", chiusi)[0]
    trovate = []
    for voce in liberi:
        proprieta = DBusAddress(voce, nome, "org.freedesktop.DBus.Properties")
        etichetta = _chiedi(bus, proprieta, "Get", "ss", base + "Item", "Label")[0][1]
        segreto = _chiedi(bus, DBusAddress(voce, nome, base + "Item"), "GetSecret", "o", sessione)[0]
        trovate.append((etichetta, bytes(segreto[2])))
    ordine = [f"{e} Safe Storage" for e in etichette]
    trovate.sort(key=lambda x: ordine.index(x[0]) if x[0] in ordine else len(ordine))
    return [s for _, s in trovate]


def chiavi(tipo):
    """Le chiavi con cui il browser cifra i cookie, dal portafogli di KDE o dal portachiavi; la più probabile prima."""
    from jeepney.io.blocking import open_dbus_connection
    prima = {"edge": "Chromium", "vivaldi": "Chrome"}.get(tipo, tipo.capitalize())
    etichette = [prima] + [e for e in ETICHETTE if e != prima]
    kde = "KDE" in os.environ.get("XDG_CURRENT_DESKTOP", "").upper()
    modi = [lambda b: _kwallet(b, etichette, 6), lambda b: _kwallet(b, etichette, 5), lambda b: _segreti(b, etichette)]
    if not kde:
        modi = modi[2:]
    trovate = []
    with open_dbus_connection(bus="SESSION") as bus:
        for modo in modi:
            try:
                trovate += [c for c in modo(bus) if c and c not in trovate]
            except (OSError, TimeoutError, ValueError, IndexError, TypeError):
                pass
    return trovate


if __name__ == "__main__" and "--flatpak" in sys.argv:
    print("\n".join("~" + c[len(CASA):] for c in [os.path.join(CASA, x) for x in FIREFOX]
                    + [c for _, _, c in cartelle()]))
