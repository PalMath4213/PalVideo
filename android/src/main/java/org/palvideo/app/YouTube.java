package org.palvideo.app;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.net.HttpURLConnection;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Base64;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Elenchi, ricerche e commenti: le stesse richieste che fa la pagina di YouTube. */
final class YouTube {
    private static final String SITO = "https://www.youtube.com";
    private static final String CLIENTE = "2.20261215.01.00";
    static volatile String lingua = "it", paese = "IT";
    static volatile String cookie = "";     // l'accesso fatto nell'app, va solo a youtube.com
    static String base = SITO;              // cambia solo nelle prove

    static final class Pagina {
        final List<Voce> voci = new ArrayList<>();
        String dopo = "", dove = "", nome = "";
    }

    static final class Commento {
        String id = "", chi = "", foto = "", testo = "", quando = "", miPiace = "", quante = "", risposte = "";
        boolean autore, figlio;
    }

    static final class Commenti {
        final List<Commento> voci = new ArrayList<>();
        String dopo = "", quanti = "";
    }

    /** Un rifiuto di YouTube, distinto dalla rete che cade. */
    static final class Rifiuto extends IOException {
        final int codice;

        Rifiuto(int codice) {
            super("YouTube: errore " + codice);
            this.codice = codice;
        }
    }

    static boolean collegato() {
        return !sapisid().isEmpty();
    }

    private static String sapisid() {
        String altro = "";
        for (String p : cookie.split(";")) {
            String[] x = p.trim().split("=", 2);
            if (x.length == 2 && x[0].equals("SAPISID")) return x[1];
            if (x.length == 2 && x[0].equals("__Secure-3PAPISID")) altro = x[1];
        }
        return altro;
    }

    static JSONObject chiedi(String cosa, JSONObject corpo) throws IOException, JSONException {
        corpo.put("context", new JSONObject().put("client", new JSONObject().put("clientName", "WEB")
                .put("clientVersion", CLIENTE).put("hl", lingua).put("gl", paese)));
        HttpURLConnection c = Rete.apri(base + "/youtubei/v1/" + cosa + "?prettyPrint=false", "POST");
        c.setInstanceFollowRedirects(false);
        c.setRequestProperty("Content-Type", "application/json");
        c.setRequestProperty("X-Youtube-Client-Name", "1");
        c.setRequestProperty("X-Youtube-Client-Version", CLIENTE);
        c.setRequestProperty("Origin", SITO);
        String chiave = sapisid();
        if (!chiave.isEmpty()) {
            long ora = System.currentTimeMillis() / 1000;
            c.setRequestProperty("Cookie", cookie);
            c.setRequestProperty("X-Origin", SITO);
            c.setRequestProperty("X-Goog-AuthUser", "0");
            c.setRequestProperty("Authorization", "SAPISIDHASH " + ora + "_" + sha1(ora + " " + chiave + " " + SITO));
        }
        byte[] b = corpo.toString().getBytes(StandardCharsets.UTF_8);
        c.setDoOutput(true);
        c.setFixedLengthStreamingMode(b.length);
        c.getOutputStream().write(b);
        int codice = c.getResponseCode();
        if (codice != 200) {
            c.disconnect();
            throw new Rifiuto(codice);
        }
        return new JSONObject(new String(Rete.leggi(c.getInputStream()), StandardCharsets.UTF_8));
    }

    private static String sha1(String s) {
        try {
            StringBuilder r = new StringBuilder();
            for (byte b : MessageDigest.getInstance("SHA-1").digest(s.getBytes(StandardCharsets.UTF_8))) {
                r.append(Character.forDigit(b >> 4 & 15, 16)).append(Character.forDigit(b & 15, 16));
            }
            return r.toString();
        } catch (java.security.NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }

    // --- cercare dentro le risposte ---------------------------------------
    private interface Visita {
        /** true: il nodo è letto, non serve scendere. */
        boolean vedi(String chiave, Object valore);
    }

    private static void visita(Object n, Visita v) {
        if (n instanceof JSONObject) {
            JSONObject o = (JSONObject) n;
            for (Iterator<String> i = o.keys(); i.hasNext(); ) {
                String k = i.next();
                Object x = o.opt(k);
                if (!v.vedi(k, x)) visita(x, v);
            }
        } else if (n instanceof JSONArray) {
            JSONArray a = (JSONArray) n;
            for (int i = 0; i < a.length(); i++) visita(a.opt(i), v);
        }
    }

    static List<Object> tutti(Object n, String chiave) {
        List<Object> r = new ArrayList<>();
        visita(n, (k, x) -> {
            if (k.equals(chiave)) r.add(x);
            return false;
        });
        return r;
    }

    private static JSONObject primo(Object n, String chiave) {
        for (Object x : tutti(n, chiave)) if (x instanceof JSONObject) return (JSONObject) x;
        return new JSONObject();
    }

    private static String scritta(Object n, String chiave) {
        for (Object x : tutti(n, chiave)) if (x instanceof String && !((String) x).isEmpty()) return (String) x;
        return "";
    }

    static String testo(JSONObject o) {
        if (o == null) return "";
        if (o.has("simpleText")) return o.optString("simpleText");
        if (o.has("content")) return o.optString("content");
        StringBuilder s = new StringBuilder();
        JSONArray r = o.optJSONArray("runs");
        for (int i = 0; r != null && i < r.length(); i++) s.append(r.optJSONObject(i).optString("text"));
        return s.toString();
    }

    private static String unisci(String... parti) {
        StringBuilder s = new StringBuilder();
        for (String p : parti) if (!p.isEmpty()) s.append(s.length() > 0 ? " · " : "").append(p);
        return s.toString();
    }

    private static String foto(JSONArray a) {
        return a == null || a.length() == 0 ? "" : a.optJSONObject(a.length() - 1).optString("url");
    }

    // --- elenchi -----------------------------------------------------------
    private static Voce daRenderer(JSONObject r) {
        Voce v = new Voce();
        v.id = r.optString("videoId");
        v.titolo = testo(r.optJSONObject("title"));
        JSONObject c = r.optJSONObject(r.has("ownerText") ? "ownerText" : "shortBylineText");
        v.canale = testo(c);
        v.idCanale = scritta(c, "browseId");
        v.durata = testo(r.optJSONObject("lengthText"));
        String viste = testo(r.optJSONObject("shortViewCountText"));
        v.info = unisci(viste, testo(r.optJSONObject("publishedTimeText")));
        if (v.durata.isEmpty() && !tutti(r, "style").isEmpty() && r.toString().contains("BADGE_STYLE_TYPE_LIVE_NOW")) {
            v.durata = "LIVE";
        }
        v.foto = foto(primo(r, "thumbnail").optJSONArray("thumbnails"));
        return v;
    }

    private static Voce daScheda(JSONObject r) {
        Voce v = new Voce();
        if (!r.optString("contentType").equals("LOCKUP_CONTENT_TYPE_VIDEO")) return v;
        v.id = r.optString("contentId");
        JSONObject m = primo(r, "lockupMetadataViewModel");
        v.titolo = testo(m.optJSONObject("title"));
        v.durata = scritta(primo(r, "thumbnailBadgeViewModel"), "text");
        v.foto = foto(primo(r.optJSONObject("contentImage"), "image").optJSONArray("sources"));
        List<Object> ids = tutti(m, "browseId");
        for (Object x : ids) if (v.idCanale.isEmpty() && String.valueOf(x).startsWith("UC")) v.idCanale = String.valueOf(x);
        JSONArray righe = primo(m, "contentMetadataViewModel").optJSONArray("metadataRows");
        for (int i = 0; righe != null && i < righe.length(); i++) {
            JSONArray parti = righe.optJSONObject(i).optJSONArray("metadataParts");
            for (int j = 0; parti != null && j < parti.length(); j++) {
                JSONObject p = parti.optJSONObject(j);
                String s = testo(p.optJSONObject("text")).trim();
                // Con un canale nella prima riga i numeri stanno nella seconda; nella pagina di un canale c'è solo quella.
                if (i == 0 && righe.length() > 1) {
                    if (j == 0) v.canale = s;
                } else {
                    if (scritta(p.optJSONObject("leadingIcon"), "name").startsWith("PLAY")) {
                        s += lingua.equals("it") ? " visualizzazioni" : " views";
                    }
                    v.info = unisci(v.info, s);
                }
            }
        }
        return v;
    }

    private static Voce daShort(JSONObject r) {
        Voce v = new Voce();
        v.shorts = true;
        JSONObject w = primo(r, "reelWatchEndpoint"), m = primo(r, "overlayMetadata");
        v.id = w.optString("videoId");
        v.titolo = testo(m.optJSONObject("primaryText"));
        v.info = testo(m.optJSONObject("secondaryText"));
        if (v.info.isEmpty()) v.info = testo(primo(m.optJSONObject("secondRow"), "text"));
        v.foto = foto(primo(w, "thumbnail").optJSONArray("thumbnails"));
        return v;
    }

    /** Le voci di una risposta, nell'ordine della pagina, e il gettone per averne altre. */
    static Pagina pagina(JSONObject d, String dove, boolean shorts) {
        Pagina p = new Pagina();
        p.dove = dove;
        JSONObject canale = primo(d, "channelMetadataRenderer");
        p.nome = canale.optString("title");
        Set<String> visti = new HashSet<>();
        visita(d, (k, x) -> {
            if (!(x instanceof JSONObject)) return false;
            JSONObject o = (JSONObject) x;
            Voce v;
            switch (k) {
                case "videoRenderer": case "gridVideoRenderer": case "compactVideoRenderer": v = daRenderer(o); break;
                case "lockupViewModel": v = daScheda(o); break;
                case "shortsLockupViewModel": v = daShort(o); break;
                case "adSlotRenderer": return true;
                case "continuationItemRenderer":
                    if (p.dopo.isEmpty()) p.dopo = scritta(o, "token");
                    return true;
                default: return false;
            }
            if (v.id.length() == 11 && v.shorts == shorts && visti.add(v.id)) {
                if (v.canale.isEmpty()) {
                    v.canale = p.nome;
                    if (v.idCanale.isEmpty()) v.idCanale = canale.optString("externalId");
                }
                p.voci.add(v);
            }
            return true;
        });
        return p;
    }

    static Pagina cerca(String testo, boolean shorts) throws IOException, JSONException {
        JSONObject c = new JSONObject().put("query", testo);
        if (shorts) c.put("params", "EgIQCQ%3D%3D");
        return pagina(chiedi("search", c), "search", shorts);
    }

    static Pagina home() throws IOException, JSONException {
        return pagina(chiedi("browse", new JSONObject().put("browseId", "FEwhat_to_watch")), "browse", false);
    }

    static Pagina iscrizioni() throws IOException, JSONException {
        return pagina(chiedi("browse", new JSONObject().put("browseId", "FEsubscriptions")), "browse", false);
    }

    static Pagina canale(String id, boolean shorts) throws IOException, JSONException {
        return pagina(chiedi("browse", new JSONObject().put("browseId", id).put("params",
                shorts ? "EgZzaG9ydHPyBgUKA5oBAA%3D%3D" : "EgZ2aWRlb3PyBgQKAjoA")), "browse", shorts);
    }

    static Pagina altri(Pagina p, boolean shorts) throws IOException, JSONException {
        if (p.dove.equals("reel")) return shorts(p.dopo);
        return pagina(chiedi(p.dove, new JSONObject().put("continuation", p.dopo)), p.dove, shorts);
    }

    /** Gli Shorts consigliati, uno dopo l'altro come nel sito. */
    static Pagina shorts(String dopo) throws IOException, JSONException {
        Pagina p = new Pagina();
        p.dove = "reel";
        p.dopo = dopo;
        Set<String> visti = new HashSet<>();
        for (int giro = 0; giro < 6 && p.voci.size() < 10; giro++) {
            JSONObject d = chiedi("reel/reel_watch_sequence", p.dopo.isEmpty()
                    ? new JSONObject().put("sequenceParams", "CA8%3D") : new JSONObject().put("continuation", p.dopo));
            JSONArray e = d.optJSONArray("entries");
            for (int i = 0; e != null && i < e.length(); i++) {
                JSONObject w = primo(e.opt(i), "reelWatchEndpoint");
                Voce v = new Voce();
                v.shorts = true;
                v.id = w.optString("videoId");
                JSONObject dettagli = primo(e.opt(i), "videoDetails");
                v.titolo = dettagli.optString("title");
                v.canale = dettagli.optString("author");
                v.idCanale = dettagli.optString("channelId");
                v.foto = foto(primo(w, "thumbnail").optJSONArray("thumbnails"));
                if (v.id.length() == 11 && tutti(e.opt(i), "adClientParams").isEmpty() && visti.add(v.id)) p.voci.add(v);
            }
            p.dopo = scritta(d.optJSONObject("continuationEndpoint"), "token");
            if (p.dopo.isEmpty()) break;
        }
        return p;
    }

    static List<String> suggerimenti(String testo) throws IOException, JSONException {
        JSONArray a = new JSONArray(new String(Rete.scarica("https://suggestqueries.google.com/complete/search?client=firefox"
                + "&ds=yt&oe=utf-8&hl=" + lingua + "&q=" + java.net.URLEncoder.encode(testo, "UTF-8")), StandardCharsets.UTF_8));
        List<String> r = new ArrayList<>();
        JSONArray v = a.optJSONArray(1);
        for (int i = 0; v != null && i < Math.min(8, v.length()); i++) r.add(v.optString(i));
        return r;
    }

    // --- commenti ------------------------------------------------------------
    static JSONObject video(String id) throws IOException, JSONException {
        return chiedi("next", new JSONObject().put("videoId", id));
    }

    /** Se a chi ha collegato l'account piace il video, dalla risposta di video(). */
    static boolean piace(JSONObject d) {
        for (Object s : tutti(d, "likeStatusEntity")) {
            if (s instanceof JSONObject && ((JSONObject) s).optString("likeStatus").equals("LIKE")) return true;
        }
        return false;
    }

    static void mettiPiace(String id, boolean si) throws IOException, JSONException {
        chiedi(si ? "like/like" : "like/removelike", new JSONObject().put("target", new JSONObject().put("videoId", id)));
    }

    /** Il gettone dei commenti nella pagina di un video o di uno Short. */
    static String inizioCommenti(JSONObject d) {
        for (Object s : tutti(d, "itemSectionRenderer")) {
            if (((JSONObject) s).optString("sectionIdentifier").equals("comment-item-section")) return scritta(s, "token");
        }
        for (Object s : tutti(d, "engagementPanelSectionListRenderer")) {
            if (((JSONObject) s).optString("panelIdentifier").equals("engagement-panel-comments-section")) {
                return scritta(((JSONObject) s).optJSONObject("content"), "token");
            }
        }
        return "";
    }

    private static Commento commento(JSONObject e) {
        Commento c = new Commento();
        JSONObject a = primo(e, "author"), b = primo(e, "toolbar"), p = primo(e, "properties");
        c.id = p.optString("commentId");
        c.chi = a.optString("displayName");
        c.foto = a.optString("avatarThumbnailUrl");
        c.testo = testo(p.optJSONObject("content"));
        c.quando = p.optString("publishedTime");
        c.miPiace = b.optString("likeCountNotliked").trim();
        c.quante = b.optString("replyCount").trim();
        c.autore = a.optBoolean("isCreator");
        return c;
    }

    static Commenti commenti(String gettone) throws IOException, JSONException {
        JSONObject d = chiedi("next", new JSONObject().put("continuation", gettone));
        Map<String, JSONObject> entita = new HashMap<>();
        for (Object x : tutti(d.opt("frameworkUpdates"), "commentEntityPayload")) {
            entita.put(((JSONObject) x).optString("key"), (JSONObject) x);
        }
        Commenti r = new Commenti();
        Object arrivi = d.opt("onResponseReceivedEndpoints");
        for (String azione : Arrays.asList("reloadContinuationItemsCommand", "appendContinuationItemsAction")) {
            for (Object x : tutti(arrivi, azione)) {
                JSONArray voci = ((JSONObject) x).optJSONArray("continuationItems");
                for (int i = 0; voci != null && i < voci.length(); i++) {
                    JSONObject v = voci.optJSONObject(i);
                    if (v.has("continuationItemRenderer")) {
                        r.dopo = scritta(v, "token");
                        continue;
                    }
                    JSONObject filo = v.has("commentThreadRenderer") ? v.optJSONObject("commentThreadRenderer") : v;
                    JSONObject e = entita.get(scritta(filo.opt("commentViewModel"), "commentKey"));
                    if (e == null) continue;
                    Commento c = commento(e);
                    c.risposte = scritta(filo.opt("replies"), "token");
                    r.voci.add(c);
                }
            }
        }
        r.quanti = testo(primo(arrivi, "commentsHeaderRenderer").optJSONObject("countText")).replaceAll("[^\\d.,]*$", "");
        return r;
    }

    /** Esito della pubblicazione: "" se è andata, altrimenti "chiusi", "accesso", "incerto" o "rifiutato: motivo". */
    static String commenta(String video, String verso, String scritto) throws JSONException {
        JSONObject corpo = new JSONObject();
        String dove;
        try {
            if (!verso.isEmpty()) {
                // Una risposta ha l'id «padre.figlio»: se non si trova si risponde al padre, è lo stesso filo.
                String p = perRispondere(video, verso);
                if (p.isEmpty() && verso.contains(".")) p = perRispondere(video, verso.substring(0, verso.indexOf('.')));
                if (p.isEmpty()) return "chiusi";
                dove = "comment/create_comment_reply";
                corpo.put("createReplyParams", p);
            } else {
                String inizio = inizioCommenti(video(video));
                List<Object> casella = inizio.isEmpty() ? new ArrayList<>()
                        : tutti(chiedi("next", new JSONObject().put("continuation", inizio)), "commentSimpleboxRenderer");
                if (casella.isEmpty()) return "chiusi";
                String p = scritta(casella.get(0), "createCommentParams");
                if (p.isEmpty()) {
                    byte[] b = ("\u0012\u000b" + video + "*\u0002\b\u0000P\u0007").getBytes(StandardCharsets.ISO_8859_1);
                    p = Base64.getUrlEncoder().encodeToString(b);
                }
                dove = "comment/create_comment";
                corpo.put("createCommentParams", p);
            }
        } catch (IOException e) {
            return e instanceof Rifiuto && ((Rifiuto) e).codice == 401 ? "accesso" : "rifiutato: " + e.getMessage();
        }
        // Un solo tentativo, per non pubblicarlo due volte.
        JSONObject r;
        try {
            r = chiedi(dove, corpo.put("commentText", scritto));
        } catch (Rifiuto e) {
            return e.codice == 401 ? "accesso" : e.codice >= 400 && e.codice < 500 ? "rifiutato: " + e.getMessage() : "incerto";
        } catch (IOException | JSONException e) {
            return "incerto";
        }
        for (Object m : tutti(r, "errorMessage")) {
            for (Object t : tutti(m, "text")) {
                if (t instanceof JSONObject && !testo((JSONObject) t).isEmpty()) return "rifiutato: " + testo((JSONObject) t);
            }
        }
        boolean bene = !tutti(r, "commentEntityPayload").isEmpty();
        for (Object a : tutti(r, "actionResult")) {
            bene |= a instanceof JSONObject && ((JSONObject) a).optString("status").equals("STATUS_SUCCEEDED");
        }
        return bene ? "" : "incerto";
    }

    /** Il necessario per rispondere: cerca il commento come fa il suo link diretto, che lo mette in cima. */
    static String perRispondere(String video, String commento) throws IOException, JSONException {
        byte[] a = commento.getBytes(StandardCharsets.UTF_8), b = new byte[a.length + 8];
        b[0] = 'z';
        b[1] = (byte) a.length;
        System.arraycopy(a, 0, b, 2, a.length);
        System.arraycopy(new byte[]{(byte) 0xa2, 2, 3, (byte) 0xc0, 1, 0}, 0, b, 2 + a.length, 6);
        String inizio = inizioCommenti(chiedi("next", new JSONObject().put("videoId", video)
                .put("params", Base64.getEncoder().encodeToString(b))));
        if (inizio.isEmpty()) return "";
        JSONObject d = chiedi("next", new JSONObject().put("continuation", inizio));
        String chiave = "";
        for (Object v : tutti(d, "commentViewModel")) {
            if (v instanceof JSONObject && ((JSONObject) v).optString("commentId").equals(commento)) {
                chiave = ((JSONObject) v).optString("toolbarSurfaceKey");
                break;
            }
        }
        if (chiave.isEmpty()) return "";
        for (Object t : tutti(d, "engagementToolbarSurfaceEntityPayload")) {
            if (((JSONObject) t).optString("key").equals(chiave)) {
                return scritta(((JSONObject) t).opt("replyCommand"), "createReplyParams");
            }
        }
        return "";
    }
}
