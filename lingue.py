"""Le scritte dell'app: in italiano nel codice, qui in inglese. Le altre lingue di sistema vedono l'inglese."""
import os

EN = {
    # sezioni e categorie, con le ricerche che aprono
    "Seguiti": "Following", "Guarda dopo": "Watch later", "Cronologia": "History",
    "Per te": "For you", "Musica": "Music", "Motori": "Cars", "Comicità": "Comedy", "Notizie": "News",
    "Sport": "Sports", "Scienza": "Science", "Tecnologia": "Tech", "Cucina": "Cooking", "Animali": "Animals",
    "musica nuove uscite": "new music releases", "gameplay ita": "gameplay", "auto e motori": "cars",
    "video comici italiani": "comedy videos", "notizie di oggi": "news today",
    "scienza curiosità": "science facts", "recensioni tecnologia": "tech reviews", "ricette facili": "easy recipes",
    "animali divertenti": "funny animals", "video divertenti italiano": "funny videos", "shorts italia": "funny shorts",
    # numeri e date
    "visualizzazioni": "views", "mi piace": "likes",
    "gen feb mar apr mag giu lug ago set ott nov dic": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec",
    # barra in alto e menu
    "Cerca o incolla un link di YouTube": "Search or paste a YouTube link",
    "Qualità massima": "Maximum quality", "Impostazioni": "Settings",
    "Qualità": "Quality", "Video": "Videos", "Come i video": "Same as videos",
    "Preferisci 30 fotogrammi al secondo": "Prefer 30 frames per second",
    "Meno fluido, ma più leggero. I video che ci sono solo a 60 restano a 60.":
        "Less smooth, but lighter. Videos only available at 60 stay at 60.",
    "Usa la scheda video per i filmati": "Use the graphics card for playback",
    "Toglilo solo se vedi immagini rovinate o lo schermo nero.":
        "Turn it off only if you see a broken picture or a black screen.",
    "Riproduzione": "Playback", "Velocità iniziale": "Starting speed", ",": ".", "Audio": "Audio",
    "Normale": "Normal", "Più stabile": "More stable",
    "Se l'audio gracchia scegli «Più stabile»: il volume però cambia con quasi un secondo di ritardo.":
        "If the sound crackles choose “More stable”: volume changes will then lag by almost a second.",
    "Riprendi i video da dove li avevi lasciati": "Resume videos where you left off",
    "Mostra sempre i sottotitoli, se ci sono": "Always show subtitles when available",
    "Aspetto": "Appearance", "Ricorda i video che guardo": "Remember the videos I watch",
    "Aggiornamenti": "Updates", "Fatto": "Done",
    "Colore": "Color", "Blu": "Blue", "Rosso": "Red", "Viola": "Purple", "Verde": "Green", "Arancio": "Orange",
    "Rosa": "Pink", "Come il sistema": "Same as system",
    "Passa da solo al video successivo": "Autoplay the next video",
    "Cancella la cronologia…": "Clear history…",
    "Cancello la cronologia di PalVideo? Non si può annullare.": "Clear PalVideo's history? This can't be undone.",
    "Aggiornamenti automatici": "Automatic updates",
    "Cerca aggiornamenti ({})": "Check for updates ({})",
    "Aggiorna yt-dlp da solo": "Update yt-dlp automatically",
    "PalVideo {} si aggiorna da PalLauncher": "PalVideo {} is updated by PalLauncher",
    "La risposta di GitHub non è quella prevista.": "GitHub sent an unexpected reply.",
    "PalVideo è già aggiornato ({}).": "PalVideo is already up to date ({}).",
    "Aggiorna alla {}": "Update to {}", "Scarico…": "Downloading…", "Riavvia per aggiornare": "Restart to update",
    "C'è PalVideo {}: premi il pulsante in alto per aggiornare.":
        "PalVideo {} is available: click the button at the top to update.",
    "Aggiorna yt-dlp ({})": "Update yt-dlp ({})",
    "Non riesco a scaricare l'aggiornamento: ": "Couldn't download the update: ",
    "La risposta di PyPI non è quella prevista.": "PyPI sent an unexpected reply.",
    "yt-dlp è già aggiornato ({}).": "yt-dlp is already up to date ({}).",
    "Il file scaricato è rovinato: riprova.": "The downloaded file is damaged. Try again.",
    "yt-dlp aggiornato alla versione {}.": "yt-dlp updated to version {}.",
    # elenchi
    "Guarda": "Watch", "Togli da Guarda dopo": "Remove from Watch later", "Vai al canale": "Go to channel",
    "Copia il link": "Copy link", "Togli dalla cronologia": "Remove from history",
    "Passa il mouse su un video e premi l'orologio: lo ritrovi qui.":
        "Hover over a video and click the clock to find it here.",
    "Qui trovi i video che guardi, e riprendi da dove eri rimasto.":
        "Videos you watch show up here, and resume where you left off.",
    "Non segui ancora nessun canale: apri un video e premi «Segui», oppure collega il tuo account.":
        "You're not following any channels yet. Open a video and click “Follow”, or connect your account.",
    "Non riesco a caricare.": "Couldn't load.", "Nessun risultato.": "No results.",
    # lettore
    "← Indietro": "← Back", "Altri video di questo canale": "More videos from this channel",
    "Segui": "Follow", "Seguito ✓": "Following ✓", "Salvato ✓": "Saved ✓",
    "Aggiungi a Guarda dopo o toglilo": "Add to or remove from Watch later",
    "Short precedente": "Previous Short", "Short successivo": "Next Short",
    "Elenco": "List", "Mostra o nasconde i prossimi video": "Show or hide the next videos",
    "Prossimi": "Up next", "Descrizione": "Description", "Nessuna descrizione.": "No description.",
    "Canale": "Channel", "Apro il video…": "Opening the video…", "Tra poco: ": "Up next: ",
    "Sottotitoli": "Subtitles", "Questo video non ha sottotitoli": "This video has no subtitles",
    "Il video non si apre.": "The video won't open.", "Il video non si apre: ": "The video won't open: ",
    "Se succede con tutti i video, aggiorna yt-dlp dalle impostazioni in alto a destra.":
        "If this happens with every video, update yt-dlp from the settings at the top right.",
    "Impostazioni…": "Settings…", "Qualità: ": "Quality: ", "Lingua: ": "Language: ",
    "Lingua: solo l'originale": "Language: original only", "originale": "original", "Originale": "Original",
    "Lingua dei video": "Video language",
    "Se il video è doppiato nella lingua che scegli parte così, altrimenti in originale. Per un video solo si cambia "
    "dall'ingranaggio nel lettore.":
        "Videos dubbed in the language you choose start in it, the others in their original one. To change a single "
        "video, use the gear in the player.",
    "Mi piace": "Like", "Mi piace ✓": "Liked ✓",
    "Mette o toglie il tuo «Mi piace» su YouTube": "Add or remove your like on YouTube",
    "Non riesco a salvare il «Mi piace»: ": "Couldn't save your like: ",
    "mpv non risponde.": "mpv isn't responding.", "mpv non è installato.": "mpv isn't installed.",
    "yt-dlp non è installato.": "yt-dlp isn't installed.",
    # account
    "Account ✓": "Account ✓", "Collega account": "Connect account", "Scollega l'account": "Disconnect the account",
    "Per vedere i tuoi consigliati": "To see your recommendations", "Account YouTube": "YouTube account",
    "Vuoi scollegare l'account?": "Disconnect the account?",
    "I consigliati spariscono da PalVideo. In {} non cambia niente.":
        "Your recommendations will disappear from PalVideo. Nothing changes in {}.",
    "Vuoi vedere i tuoi consigliati?": "Want to see your recommendations?",
    "PalVideo userà l'accesso a YouTube che hai già nel browser, leggendone i cookie ogni volta che carica "
    "consigliati, iscrizioni e Shorts. Non li salva e li manda solo a YouTube; la password non la vede.":
        "PalVideo will use the YouTube sign-in you already have in your browser, reading its cookies each time it "
        "loads recommendations, subscriptions and Shorts. It doesn't save them and sends them only to YouTube; it "
        "never sees your password.",
    "Accedi con Google": "Sign in with Google",
    "Si apre la pagina di Google: la password la vede solo Google. PalVideo tiene su questo PC l'accesso a YouTube e "
    "lo manda solo a YouTube.\n\nPer mostrare la pagina scarica un motore web, circa 100 MB, e lo cancella appena hai "
    "finito.":
        "Google's own page will open: only Google sees your password. PalVideo keeps the YouTube sign-in on this PC "
        "and sends it only to YouTube.\n\nTo show the page it downloads a web engine, about 100 MB, and deletes it as "
        "soon as you're done.",
    "Scarico il motore web…": "Downloading the web engine…",
    "Scarico il motore web… {} MB di {}": "Downloading the web engine… {} of {} MB",
    "Non sono riuscito a scaricare il motore web. Controlla la connessione e riprova.":
        "Couldn't download the web engine. Check your connection and try again.",
    "La pagina di Google non si è aperta. Riprova; se hai installato il .deb, installa quello nuovo da GitHub.":
        "Google's page didn't open. Try again; if you installed the .deb, install the new one from GitHub.",
    "I consigliati spariscono da PalVideo e l'accesso viene cancellato da questo PC.":
        "Your recommendations will disappear from PalVideo and the sign-in will be deleted from this PC.",
    "L'accesso con Google è scaduto. Scollega l'account e accedi di nuovo.":
        "Your Google sign-in has expired. Disconnect the account and sign in again.",
    "{}: su Windows protegge i cookie e nessun altro programma li può leggere. Accedi con Google.":
        "{}: on Windows it protects its cookies so no other program can read them. Sign in with Google instead.",
    "Annulla": "Cancel", "Chiudi": "Close", "Scollega": "Disconnect", "Collega": "Connect",
    "Non riesco a leggere il tuo account. Apri youtube.com in {}, controlla di aver fatto l'accesso e riprova.":
        "Couldn't read your account. Open youtube.com in {}, check that you're signed in and try again.",
    # commenti
    "Commenti": "Comments", "Mostra o nasconde i commenti": "Show or hide the comments", "{} commenti": "{} comments",
    "Carico i commenti…": "Loading comments…", "Qui non ci sono commenti.": "There are no comments here.",
    "Non riesco a caricare i commenti: ": "Couldn't load the comments: ", "risposta vuota": "empty reply",
    "Risposte ({})": "Replies ({})", "Risposte": "Replies", "Altre risposte": "More replies", "Carico…": "Loading…",
    "Non riesco a caricare. Riprova": "Couldn't load. Try again", "autore": "creator",
    "Collega l'account per commentare": "Connect your account to comment", "Rispondi": "Reply", "Pubblica": "Post",
    "Pubblico…": "Posting…", "Pubblicato ✓": "Posted ✓", "Invio": "Enter", "Rispondi a {}": "Reply to {}",
    "Scrivi un commento…": "Write a comment…", "Scrivi una risposta…": "Write a reply…",
    "Qui non si può commentare.": "Comments can't be posted here.",
    "YouTube non l'ha pubblicato: ": "YouTube didn't post it: ",
    "Non so se è stato pubblicato: controlla prima di riprovare.":
        "Not sure whether it was posted: check before trying again.",
    "Non riesco a pubblicare: ": "Couldn't post: ",
}
# Le lingue in cui di solito YouTube doppia i video.
LINGUE = {
    "ar": ("Arabo", "Arabic"), "bn": ("Bengalese", "Bengali"), "zh-Hans": ("Cinese semplificato", "Simplified Chinese"),
    "zh-Hant": ("Cinese tradizionale", "Traditional Chinese"), "ko": ("Coreano", "Korean"),
    "fr": ("Francese", "French"), "ja": ("Giapponese", "Japanese"), "el": ("Greco", "Greek"),
    "he": ("Ebraico", "Hebrew"), "hi": ("Hindi", "Hindi"), "id": ("Indonesiano", "Indonesian"),
    "en": ("Inglese", "English"), "it": ("Italiano", "Italian"), "ml": ("Malayalam", "Malayalam"),
    "mr": ("Marathi", "Marathi"), "nl": ("Olandese", "Dutch"), "pl": ("Polacco", "Polish"),
    "pt": ("Portoghese", "Portuguese"), "pa": ("Punjabi", "Punjabi"), "ro": ("Rumeno", "Romanian"),
    "ru": ("Russo", "Russian"), "es": ("Spagnolo", "Spanish"), "ta": ("Tamil", "Tamil"), "de": ("Tedesco", "German"),
    "te": ("Telugu", "Telugu"), "th": ("Thailandese", "Thai"), "tr": ("Turco", "Turkish"),
    "uk": ("Ucraino", "Ukrainian"), "vi": ("Vietnamita", "Vietnamese"),
}
_lingua = "it"


def imposta_lingua(nome):
    global _lingua
    _lingua = "it" if nome.lower().startswith("it") else "en"
    os.environ["PALVIDEO_LINGUA"] = _lingua         # la legge account.py


def lingua():
    return _lingua


def nome_lingua(codice):
    """en-US diventa «Inglese (US)»; di una lingua sconosciuta resta il codice."""
    base, _, resto = codice.partition("-")
    nome = LINGUE.get(codice)
    if not nome and base in LINGUE:
        nome = [f"{n} ({resto})" for n in LINGUE[base]]
    return nome[_lingua != "it"] if nome else codice


def T(testo):
    return testo if _lingua == "it" else EN.get(testo, testo)
