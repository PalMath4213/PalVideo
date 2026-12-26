package org.palvideo.app;

import static org.palvideo.app.Dati.T;
import static org.palvideo.app.Stile.*;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** I commenti di un video, con la casella per scriverne. */
final class VistaCommenti extends LinearLayout {
    private final Activity a;
    private final EditText campo;
    private final ImageView invia;
    private final TextView stato, versoChi, collega;
    private final LinearLayout casella;
    private final List<YouTube.Commento> voci = new ArrayList<>();
    private final Map<String, String> bozze = new HashMap<>();
    private final Elenco elenco = new Elenco();
    private final RecyclerView lista;
    private String video = "", dopo = "";
    private YouTube.Commento verso;
    private boolean carica, pubblica;

    VistaCommenti(Activity a) {
        super(a);
        this.a = a;
        setOrientation(VERTICAL);
        versoChi = testo(a, "", 13, Dati.colore(), true);
        versoChi.setPadding(dp(16), dp(8), dp(16), 0);
        versoChi.setOnClickListener(v -> rispondi(null));
        campo = new EditText(a);
        campo.setHint(T("Aggiungi un commento…", "Add a comment…"));
        campo.setHintTextColor(TENUE);
        campo.setTextColor(CHIARO);
        campo.setTextSize(15);
        campo.setMaxLines(5);
        campo.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES
                | InputType.TYPE_TEXT_FLAG_AUTO_CORRECT);
        campo.setBackground(forma(CAMPO, 20));
        campo.setPadding(dp(14), dp(9), dp(14), dp(9));
        invia = icona(a, Icona.INVIA, T("Pubblica", "Post"), this::pubblica);
        casella = pila(a, false);
        casella.addView(campo, lp(0, GIUSTO, 1, 12, 8, 2, 6));
        casella.addView(invia, lp(dp(46), dp(46), 0, 0, 2, 6, 0));
        collega = tasto(a, T("Collega l'account per commentare", "Connect your account to comment"),
                () -> a.startActivityForResult(new Intent(a, Accesso.class), 1));
        stato = testo(a, "", 14, TENUE, false);
        stato.setPadding(dp(16), dp(8), dp(16), dp(8));
        lista = new RecyclerView(a);
        LinearLayoutManager m = new LinearLayoutManager(a);
        lista.setLayoutManager(m);
        lista.setAdapter(elenco);
        lista.addOnScrollListener(new RecyclerView.OnScrollListener() {
            @Override
            public void onScrolled(RecyclerView r, int x, int y) {
                if (y > 0 && m.findLastVisibleItemPosition() > voci.size() - 6) altri();
            }
        });
        addView(collega, lp(GIUSTO, GIUSTO, 0, 12, 8, 12, 6));
        addView(versoChi);
        addView(casella);
        addView(stato);
        addView(lista, lp(PIENO, 0, 1, 0, 0, 0, 0));
        rispondi(null);
        account();
    }

    void account() {
        collega.setVisibility(YouTube.collegato() ? GONE : VISIBLE);
        casella.setVisibility(YouTube.collegato() ? VISIBLE : GONE);
    }

    private void scrivi(String s) {
        stato.setText(s);
        stato.setVisibility(s.isEmpty() ? GONE : VISIBLE);
    }

    void mostra(String id) {
        if (id.equals(video)) return;
        if (!pubblica) bozze.put(video, campo.getText().toString());
        video = id;
        rispondi(null);
        campo.setText(bozze.getOrDefault(id, ""));
        ricarica();
    }

    private void ricarica() {
        String id = video;
        voci.clear();
        elenco.notifyDataSetChanged();
        dopo = "";
        carica = true;
        scrivi(T("Carico i commenti…", "Loading comments…"));
        Fuori.fai(() -> {
            String g = YouTube.inizioCommenti(YouTube.video(id));
            return g.isEmpty() ? null : YouTube.commenti(g);
        }, (r, e) -> {
            if (!id.equals(video)) return;
            carica = false;
            if (e != null) {
                scrivi(T("Non riesco a caricare i commenti. Tocca per riprovare.", "Can't load comments. Tap to retry."));
                stato.setOnClickListener(v -> ricarica());
            } else if (r == null || r.voci.isEmpty()) {
                scrivi(r == null ? T("I commenti sono disattivati.", "Comments are turned off.") : T("Ancora nessun commento.", "No comments yet."));
            } else {
                scrivi(r.quanti.isEmpty() ? "" : r.quanti + T(" commenti", " comments"));
                aggiungi(voci.size(), r.voci, false);
                dopo = r.dopo;
            }
        });
    }

    private void aggiungi(int dove, List<YouTube.Commento> nuovi, boolean figli) {
        for (YouTube.Commento c : nuovi) c.figlio = figli;
        voci.addAll(dove, nuovi);
        elenco.notifyItemRangeInserted(dove, nuovi.size());
    }

    private void altri() {
        if (carica || dopo.isEmpty()) return;
        carica = true;
        String id = video;
        Fuori.fai(() -> YouTube.commenti(dopo), (r, e) -> {
            if (!id.equals(video)) return;
            carica = false;
            if (r == null) return;
            dopo = r.dopo;
            aggiungi(voci.size(), r.voci, false);
        });
    }

    private void risposte(YouTube.Commento c) {
        String g = c.risposte, id = video;
        c.risposte = "";
        elenco.notifyItemChanged(voci.indexOf(c));
        Fuori.fai(() -> YouTube.commenti(g), (r, e) -> {
            int i = voci.indexOf(c);
            if (!id.equals(video) || i < 0) return;
            if (r == null) {
                c.risposte = g;
            } else {
                aggiungi(i + 1, r.voci, true);
                if (!r.dopo.isEmpty() && !r.voci.isEmpty()) {
                    YouTube.Commento u = r.voci.get(r.voci.size() - 1);
                    u.risposte = r.dopo;
                    u.quante = "";
                }
            }
            elenco.notifyItemChanged(i);
        });
    }

    private void rispondi(YouTube.Commento c) {
        verso = c;
        versoChi.setText(c == null ? "" : T("Rispondi a ", "Reply to ") + c.chi + "   ✕");
        versoChi.setVisibility(c == null ? GONE : VISIBLE);
        if (c != null) {
            if (!YouTube.collegato()) {
                collega.performClick();
                return;
            }
            campo.requestFocus();
            a.getSystemService(InputMethodManager.class).showSoftInput(campo, 0);
        }
    }

    private void pubblica() {
        String scritto = campo.getText().toString().trim(), id = video;
        if (scritto.isEmpty() || pubblica) return;
        YouTube.Commento padre = verso;
        pubblica = true;
        campo.setEnabled(false);
        invia.setEnabled(false);
        scrivi(T("Pubblico…", "Posting…"));
        a.getSystemService(InputMethodManager.class).hideSoftInputFromWindow(campo.getWindowToken(), 0);
        Fuori.fai(() -> YouTube.commenta(id, padre == null ? "" : padre.id, scritto), (esito, e) -> {
            pubblica = false;
            campo.setEnabled(true);
            invia.setEnabled(true);
            String s = e != null ? "rifiutato: " + e.getMessage() : esito;
            bozze.put(id, s.isEmpty() ? "" : scritto);
            if (!id.equals(video)) return;
            if (s.isEmpty()) {
                campo.setText("");
                rispondi(null);
                YouTube.Commento n = new YouTube.Commento();
                n.chi = T("Tu", "You");
                n.testo = scritto;
                n.quando = T("adesso", "just now");
                aggiungi(padre == null ? 0 : voci.indexOf(padre) + 1, new ArrayList<>(List.of(n)), padre != null);
                lista.scrollToPosition(voci.indexOf(n));
                scrivi(T("Pubblicato ✓", "Posted ✓"));
            } else if (s.equals("chiusi")) {
                scrivi(T("Qui non si può commentare.", "You can't comment here."));
            } else if (s.equals("accesso")) {
                scrivi(T("L'accesso è scaduto: scollega e ricollega l'account dalle Impostazioni.",
                        "Your sign-in has expired: disconnect and reconnect your account in Settings."));
            } else if (s.equals("incerto")) {
                scrivi(T("Non so se è stato pubblicato: controlla prima di riprovare.", "Not sure it was posted: check before trying again."));
            } else {
                scrivi(T("YouTube non l'ha pubblicato: ", "YouTube didn't post it: ") + s.replace("rifiutato: ", ""));
            }
        });
    }

    private static final class Riga extends RecyclerView.ViewHolder {
        ImageView foto;
        TextView chi, testo, piede, risposte, rispondi;

        Riga(View v) {
            super(v);
        }
    }

    private final class Elenco extends RecyclerView.Adapter<Riga> {
        @Override
        public int getItemCount() {
            return voci.size();
        }

        @Override
        public Riga onCreateViewHolder(ViewGroup p, int tipo) {
            Context c = p.getContext();
            LinearLayout l = pila(c, false);
            l.setGravity(Gravity.TOP);
            Riga r = new Riga(l);
            r.foto = new ImageView(c);
            arrotonda(r.foto, 18);
            r.foto.setBackgroundColor(TASTO);
            r.chi = testo(c, "", 13, TENUE, true);
            r.testo = testo(c, "", 15, CHIARO, false);
            r.testo.setTextIsSelectable(true);
            r.piede = testo(c, "", 13, TENUE, false);
            r.rispondi = testo(c, T("Rispondi", "Reply"), 13, CHIARO, true);
            r.rispondi.setPadding(dp(14), dp(8), dp(14), dp(8));
            r.risposte = testo(c, "", 14, Dati.colore(), true);
            r.risposte.setPadding(0, dp(6), dp(14), dp(8));
            l.addView(r.foto, lp(dp(36), dp(36), 0, 0, 2, 12, 0));
            l.addView(pila(c, true, r.chi, r.testo, pila(c, false, r.piede, r.rispondi), r.risposte), lp(0, GIUSTO, 1, 0, 0, 0, 0));
            l.setLayoutParams(new RecyclerView.LayoutParams(PIENO, GIUSTO));
            r.rispondi.setOnClickListener(v -> rispondi(voci.get(r.getBindingAdapterPosition())));
            r.risposte.setOnClickListener(v -> risposte(voci.get(r.getBindingAdapterPosition())));
            return r;
        }

        @Override
        public void onBindViewHolder(Riga r, int i) {
            YouTube.Commento c = voci.get(i);
            r.itemView.setPadding(dp(c.figlio ? 60 : 14), dp(8), dp(14), 0);
            r.chi.setText(c.chi + (c.autore ? T(" · autore", " · author") : "") + " · " + c.quando);
            r.chi.setTextColor(c.autore ? Dati.colore() : TENUE);
            r.testo.setText(c.testo);
            r.piede.setText(c.miPiace.isEmpty() ? "" : "♥ " + c.miPiace);
            r.rispondi.setVisibility(c.id.isEmpty() ? GONE : VISIBLE);
            r.risposte.setVisibility(c.risposte.isEmpty() ? GONE : VISIBLE);
            r.risposte.setText(c.quante.isEmpty() ? T("Altre risposte", "More replies") : T("Risposte: ", "Replies: ") + c.quante);
            Fuori.foto(r.foto, dp(36), c.foto);
        }
    }
}
