package org.palvideo.app;

import static org.palvideo.app.Dati.T;
import static org.palvideo.app.Stile.*;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.res.ColorStateList;
import android.os.Bundle;
import android.view.View;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Switch;
import android.widget.TextView;

import java.util.ArrayList;
import java.util.List;

/** Le impostazioni: ogni scelta vale subito. */
public final class Impostazioni extends Activity {
    private static final String[] VELOCITA = {"0.5", "0.75", "1", "1.25", "1.5", "1.75", "2"};
    private LinearLayout righe;
    private ScrollView scorri;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        Dati.apri(this);
        misura(this);
        disegna();
    }

    static String nomeQualita(String q) {
        return q.equals("0") ? T("Automatica", "Automatic") : q + "p" + (q.equals("2160") ? " (4K)" : q.equals("1440") ? " (2K)" : "");
    }

    private void disegna() {
        int dove = scorri == null ? 0 : scorri.getScrollY();
        righe = pila(this, true);
        righe.setPadding(0, 0, 0, dp(24));
        scorri = new ScrollView(this);
        scorri.addView(righe);
        LinearLayout sopra = pila(this, false);
        sopra.addView(icona(this, Icona.INDIETRO, T("Indietro", "Back"), this::finish), new LinearLayout.LayoutParams(dp(48), dp(48)));
        sopra.addView(testo(this, T("Impostazioni", "Settings"), 21, CHIARO, true), lp(0, GIUSTO, 1, 6, 0, 0, 0));
        LinearLayout tutto = pila(this, true);
        tutto.setBackgroundColor(FONDO);
        tutto.addView(sopra, lp(PIENO, GIUSTO, 0, 4, 6, 4, 6));
        tutto.addView(scorri, lp(PIENO, 0, 1, 0, 0, 0, 0));
        Principale.margini(tutto);

        String[] nomi = new String[Dati.QUALITA.length];
        for (int i = 0; i < nomi.length; i++) nomi[i] = nomeQualita(Dati.QUALITA[i]);
        gruppo(T("Qualità", "Quality"));
        scelta("qualita", "0", T("Con il Wi‑Fi", "On Wi‑Fi"), Dati.QUALITA, nomi);
        scelta("qualita_dati", "480", T("Con i dati mobili", "On mobile data"), Dati.QUALITA, nomi);
        List<String> v = new ArrayList<>(List.of(Dati.QUALITA)), n = new ArrayList<>(List.of(nomi));
        v.add(0, "-1");
        n.add(0, T("Come i video", "Same as videos"));
        scelta("qualita_shorts", "-1", "Shorts", v.toArray(new String[0]), n.toArray(new String[0]));
        spunta("fps30", false, T("Al massimo 30 fotogrammi al secondo", "At most 30 frames per second"),
                T("Consuma meno batteria e dati; alcuni video saranno meno definiti.", "Uses less battery and data; some videos will be less sharp."));

        gruppo(T("Riproduzione", "Playback"));
        List<String> l = new ArrayList<>(List.of(Dati.LINGUE)), parlate = new ArrayList<>();
        l.sort((x, y) -> Scelte.nomeLingua(x).compareTo(Scelte.nomeLingua(y)));
        for (String x : l) parlate.add(Scelte.nomeLingua(x));
        l.add(0, "");
        parlate.add(0, T("Originale", "Original"));
        scelta("audio", "", T("Lingua dei video", "Video language"), l.toArray(new String[0]), parlate.toArray(new String[0]));
        nota(T("Se il video è doppiato nella lingua che scegli parte così, altrimenti in originale. Per un video solo si cambia mentre lo guardi.",
                "Videos dubbed in the language you choose start in it, the others in their original one. You can change a single video while watching it."));
        String[] veloci = new String[VELOCITA.length];
        for (int i = 0; i < veloci.length; i++) veloci[i] = (Dati.italiano ? VELOCITA[i].replace('.', ',') : VELOCITA[i]) + "×";
        scelta("velocita", "1", T("Velocità iniziale", "Starting speed"), VELOCITA, veloci);
        spunta("riprendi", true, T("Riprendi i video da dove li avevi lasciati", "Resume videos where you left off"), "");
        spunta("successivo", true, T("Passa da solo al video successivo", "Autoplay the next video"), "");
        spunta("sottotitoli", false, T("Mostra sempre i sottotitoli, se ci sono", "Always show subtitles when available"), "");
        spunta("riquadro", true, T("Riquadro sopra le altre app", "Floating window over other apps"),
                T("Se esci mentre guardi un video, continua in piccolo.", "If you leave while watching, the video keeps playing in a small window."));

        gruppo("Account");
        if (YouTube.collegato()) {
            riga(T("Scollega l'account", "Disconnect account"), T("Collegato: vedi i tuoi consigliati e puoi commentare e mettere «Mi piace».",
                    "Connected: you see your recommendations and can comment and like."), () -> chiedi(
                    T("Scollego l'account da PalVideo?", "Disconnect your account from PalVideo?"), T("Scollega", "Disconnect"),
                    () -> Accesso.esci(this::disegna)));
        } else {
            riga(T("Collega l'account", "Connect account"), T("Per vedere i tuoi consigliati, commentare e mettere «Mi piace».",
                    "To see your recommendations, comment and like."), () -> startActivityForResult(new Intent(this, Accesso.class), 1));
        }

        gruppo(T("Aspetto", "Appearance"));
        String[] colori = Dati.COLORI.keySet().toArray(new String[0]), inglesi = {"Blue", "Red", "Purple", "Green", "Orange", "Pink"};
        scelta("colore", "Blu", T("Colore", "Color"), colori, Dati.italiano ? colori : inglesi);
        scelta("lingua", "", "Lingua / Language", new String[]{"", "it", "en"},
                new String[]{T("Come il sistema", "Same as system"), "Italiano", "English"});

        gruppo(T("Cronologia", "History"));
        spunta("ricorda", true, T("Ricorda i video che guardo", "Remember the videos I watch"), "");
        riga(T("Cancella la cronologia", "Clear history"), "", () -> chiedi(
                T("Cancello la cronologia di PalVideo? Non si può annullare.", "Clear PalVideo's history? This can't be undone."),
                T("Cancella", "Clear"), () -> {
                    Dati.cronologia.clear();
                    Dati.salva("cronologia", Dati.cronologia);
                }));

        gruppo("PalVideo " + BuildConfig.VERSION_NAME);
        riga(T("Codice e licenze", "Source code and licenses"), "github.com/PalMath4213/PalVideo", () -> startActivity(
                new Intent(Intent.ACTION_VIEW, android.net.Uri.parse("https://github.com/PalMath4213/PalVideo"))));
        setContentView(tutto);
        scorri.post(() -> scorri.scrollTo(0, dove));
    }

    private void chiedi(String domanda, String si, Runnable fai) {
        new AlertDialog.Builder(this).setMessage(domanda).setPositiveButton(si, (d, w) -> fai.run())
                .setNegativeButton(T("Annulla", "Cancel"), null).show();
    }

    private void gruppo(String nome) {
        righe.addView(testo(this, nome, 14, Dati.colore(), true), lp(PIENO, GIUSTO, 0, 18, 20, 18, 4));
    }

    private void nota(String s) {
        righe.addView(testo(this, s, 13, TENUE, false), lp(PIENO, GIUSTO, 0, 18, 0, 18, 8));
    }

    private LinearLayout riga(String nome, String sotto, Runnable fai) {
        TextView n = testo(this, nome, 16, CHIARO, false), s = testo(this, sotto, 13, TENUE, false);
        s.setVisibility(sotto.isEmpty() ? View.GONE : View.VISIBLE);
        LinearLayout r = pila(this, false);
        r.addView(pila(this, true, n, s), lp(0, GIUSTO, 1, 0, 0, 12, 0));
        r.setPadding(dp(18), dp(10), dp(18), dp(10));
        r.setMinimumHeight(dp(56));
        r.setBackground(premibile(0, 0));
        r.setOnClickListener(v -> fai.run());
        righe.addView(r, PIENO, GIUSTO);
        return r;
    }

    private void scelta(String chiave, String se, String nome, String[] valori, String[] nomi) {
        int i = Math.max(0, List.of(valori).indexOf(Dati.testo(chiave, se)));
        riga(nome, nomi[i], () -> new AlertDialog.Builder(this).setTitle(nome).setSingleChoiceItems(nomi, i, (d, w) -> {
            Dati.metti(chiave, valori[w]);
            Dati.lingua();
            d.dismiss();
            disegna();
        }).show());
    }

    private void spunta(String chiave, boolean se, String nome, String nota) {
        Switch s = new Switch(this);
        s.setChecked(Dati.si(chiave, se));
        s.setClickable(false);
        s.setFocusable(false);
        s.setThumbTintList(new ColorStateList(new int[][]{{android.R.attr.state_checked}, {}}, new int[]{Dati.colore(), 0xffb0b0b8}));
        s.setTrackTintList(new ColorStateList(new int[][]{{android.R.attr.state_checked}, {}}, new int[]{Dati.colore(), 0xff66666e}));
        riga(nome, nota, () -> {
            s.toggle();
            Dati.metti(chiave, s.isChecked());
        }).addView(s);
    }

    @Override
    protected void onActivityResult(int r, int esito, Intent i) {
        disegna();
    }
}
