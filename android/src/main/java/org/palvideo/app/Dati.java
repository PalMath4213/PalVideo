package org.palvideo.app;

import android.content.Context;
import android.content.SharedPreferences;
import android.content.res.Resources;
import android.graphics.Color;
import android.net.ConnectivityManager;
import android.webkit.CookieManager;

import org.json.JSONArray;
import org.json.JSONException;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Impostazioni, canali seguiti, Guarda dopo e cronologia: restano solo sul telefono. */
final class Dati {
    static final String[] QUALITA = {"0", "360", "480", "720", "1080", "1440", "2160"};     // 0 = automatica
    static final Map<String, String> COLORI = new LinkedHashMap<>();
    static List<Voce> dopo, cronologia, canali;     // nei canali contano solo idCanale e canale
    static final Map<String, Boolean> PIACE = new java.util.concurrent.ConcurrentHashMap<>();   // i «Mi piace» già letti
    static final String[] LINGUE = {"ar", "bn", "zh-Hans", "zh-Hant", "ko", "he", "fr", "ja", "el", "hi", "id", "en", "it", "ml", "mr",
            "nl", "pl", "pt", "pa", "ro", "ru", "es", "ta", "de", "te", "th", "tr", "uk", "vi"};
    static boolean italiano = true;
    private static SharedPreferences p;

    static {
        String[] c = {"Blu", "#8ab4f8", "Rosso", "#ff5c5c", "Viola", "#c39bff", "Verde", "#6fdc9c", "Arancio", "#ffb155",
                "Rosa", "#ff8fc7"};
        for (int i = 0; i < c.length; i += 2) COLORI.put(c[i], c[i + 1]);
    }

    static void apri(Context c) {
        if (p == null) {
            p = c.getApplicationContext().getSharedPreferences("palvideo", Context.MODE_PRIVATE);
            dopo = leggi("dopo");
            cronologia = leggi("cronologia");
            canali = leggi("canali");
            leggiAccesso();
        }
        lingua();
    }

    static void lingua() {
        Locale l = Resources.getSystem().getConfiguration().getLocales().get(0);
        String scelta = testo("lingua", "");
        italiano = (scelta.isEmpty() ? l.getLanguage() : scelta).equals("it");
        YouTube.lingua = italiano ? "it" : "en";
        YouTube.paese = l.getCountry().length() == 2 ? l.getCountry() : italiano ? "IT" : "US";
    }

    static void leggiAccesso() {
        String c = null;
        try {
            c = CookieManager.getInstance().getCookie("https://www.youtube.com");
        } catch (RuntimeException e) {
            // senza WebView l'app funziona lo stesso, ma senza account
        }
        YouTube.cookie = c == null ? "" : c;
    }

    static String T(String it, String en) {
        return italiano ? it : en;
    }

    static String testo(String chiave, String se) {
        return p.getString(chiave, se);
    }

    static boolean si(String chiave, boolean se) {
        return p.getBoolean(chiave, se);
    }

    static void metti(String chiave, Object v) {
        SharedPreferences.Editor e = p.edit();
        if (v instanceof Boolean) e.putBoolean(chiave, (Boolean) v);
        else e.putString(chiave, String.valueOf(v));
        e.apply();
    }

    static int colore() {
        String c = COLORI.get(testo("colore", "Blu"));
        return Color.parseColor(c == null ? "#8ab4f8" : c);
    }

    /** Altezza massima del video, 0 se decide la connessione. */
    static int qualita(Context c, boolean shorts) {
        ConnectivityManager m = c.getSystemService(ConnectivityManager.class);
        int q = Integer.parseInt(m.isActiveNetworkMetered() ? testo("qualita_dati", "480") : testo("qualita", "0"));
        int s = Integer.parseInt(testo("qualita_shorts", "-1"));
        // Con i dati mobili il limite dei dati vale anche per gli Shorts.
        return !shorts || s < 0 ? q : m.isActiveNetworkMetered() && q > 0 && (s == 0 || s > q) ? q : s;
    }

    private static List<Voce> leggi(String chiave) {
        List<Voce> r = new ArrayList<>();
        try {
            JSONArray a = new JSONArray(p.getString(chiave, "[]"));
            for (int i = 0; i < a.length(); i++) r.add(Voce.da(a.getJSONObject(i)));
        } catch (JSONException e) {
            r.clear();
        }
        return r;
    }

    static void salva(String chiave, List<Voce> voci) {
        JSONArray a = new JSONArray();
        for (Voce v : voci) a.put(v.json());
        p.edit().putString(chiave, a.toString()).apply();
    }

    static Voce trova(List<Voce> dove, String id) {
        for (Voce v : dove) if (v.id.equals(id)) return v;
        return null;
    }

    static boolean seguito(String idCanale) {
        for (Voce v : canali) if (v.idCanale.equals(idCanale)) return true;
        return false;
    }

    static void segui(Voce v) {
        if (!canali.removeIf(x -> x.idCanale.equals(v.idCanale))) {
            Voce c = new Voce();
            c.idCanale = v.idCanale;
            c.canale = v.canale;
            canali.add(c);
        }
        salva("canali", canali);
    }

    static void cambiaDopo(Voce v) {
        if (!dopo.removeIf(x -> x.id.equals(v.id))) dopo.add(0, Voce.da(v.json()));
        salva("dopo", dopo);
    }

    static void ricorda(Voce v) {
        if (!si("ricorda", true)) return;
        Voce x = trova(cronologia, v.id), n = Voce.da(v.json());
        if (x != null) {
            n.pos = x.pos;
            n.dur = x.dur;
            cronologia.remove(x);
        }
        cronologia.add(0, n);
        while (cronologia.size() > 300) cronologia.remove(cronologia.size() - 1);
        salva("cronologia", cronologia);
    }

    static void segna(String id, long pos, long dur) {
        Voce x = trova(cronologia, id);
        if (x != null && dur > 0) {
            x.pos = pos;
            x.dur = dur;
            salva("cronologia", cronologia);
        }
    }
}
