package org.palvideo.app;

import static org.palvideo.app.Dati.T;

import android.app.Activity;
import android.app.AlertDialog;
import android.net.ConnectivityManager;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** Le finestrelle per cambiare qualità e lingua mentre si guarda. */
final class Scelte {
    /** «en-US» diventa «Inglese (Stati Uniti)». */
    static String nomeLingua(String codice) {
        Locale qui = Dati.italiano ? Locale.ITALIAN : Locale.ENGLISH;
        String s = Locale.forLanguageTag(codice).getDisplayName(qui);
        return s.isEmpty() ? codice : s.substring(0, 1).toUpperCase(qui) + s.substring(1);
    }

    static String lingua(Lettore l) {
        String ora = l.lingua();
        return ora.isEmpty() ? T("originale", "original")
                : nomeLingua(ora) + (Boolean.TRUE.equals(l.lingue.get(ora)) ? T(", originale", ", original") : "");
    }

    static void tutte(Activity a, Lettore l, Runnable poi) {
        List<String> nomi = new ArrayList<>();
        nomi.add(T("Qualità: ", "Quality: ") + Impostazioni.nomeQualita("" + Dati.qualita(a, true)));
        nomi.add(l.lingue.size() > 1 ? T("Lingua: ", "Language: ") + lingua(l) : T("Lingua: solo l'originale", "Language: original only"));
        new AlertDialog.Builder(a).setItems(nomi.toArray(new String[0]), (d, i) -> {
            if (i == 0) qualita(a, l, true, poi);
            else if (l.lingue.size() > 1) lingue(a, l, poi);
        }).show();
    }

    /** Cambia la qualità della rete in uso, come nelle Impostazioni. */
    static void qualita(Activity a, Lettore l, boolean shorts, Runnable poi) {
        boolean dati = a.getSystemService(ConnectivityManager.class).isActiveNetworkMetered();
        boolean soli = shorts && !Dati.testo("qualita_shorts", "-1").equals("-1");      // gli Shorts ne hanno una loro
        String[] nomi = new String[Dati.QUALITA.length];
        int ora = 0;
        for (int i = 0; i < nomi.length; i++) {
            nomi[i] = Impostazioni.nomeQualita(Dati.QUALITA[i]);
            if (Dati.QUALITA[i].equals("" + Dati.qualita(a, shorts))) ora = i;
        }
        new AlertDialog.Builder(a).setTitle(dati ? T("Qualità con i dati mobili", "Quality on mobile data")
                        : soli ? T("Qualità degli Shorts", "Shorts quality") : T("Qualità con il Wi‑Fi", "Quality on Wi‑Fi"))
                .setSingleChoiceItems(nomi, ora, (d, i) -> {
                    if (soli) Dati.metti("qualita_shorts", Dati.QUALITA[i]);
                    // Con i dati mobili vale il loro limite, anche per gli Shorts.
                    if (dati || !soli) Dati.metti(dati ? "qualita_dati" : "qualita", Dati.QUALITA[i]);
                    l.regola(shorts);
                    poi.run();
                    d.dismiss();
                }).show();
    }

    /** La lingua di questo video solo; quella preferita sta nelle Impostazioni. */
    static void lingue(Activity a, Lettore l, Runnable poi) {
        List<String> codici = new ArrayList<>(l.lingue.keySet());
        codici.sort((x, y) -> !l.lingue.get(x).equals(l.lingue.get(y))
                ? (l.lingue.get(x) ? -1 : 1) : nomeLingua(x).compareTo(nomeLingua(y)));
        String[] nomi = new String[codici.size()];
        for (int i = 0; i < nomi.length; i++) {
            nomi[i] = nomeLingua(codici.get(i)) + (l.lingue.get(codici.get(i)) ? T(", originale", ", original") : "");
        }
        Voce v = l.voce;
        new AlertDialog.Builder(a).setTitle(T("Lingua di questo video", "Language of this video"))
                .setSingleChoiceItems(nomi, codici.indexOf(l.lingua()), (d, i) -> {
                    if (l.voce == v) l.scegliLingua(codici.get(i));
                    poi.run();
                    d.dismiss();
                }).show();
    }
}
