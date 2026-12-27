package org.palvideo.app;

import static org.palvideo.app.Dati.T;
import static org.palvideo.app.Stile.*;

import android.annotation.SuppressLint;
import android.content.Context;
import android.graphics.drawable.GradientDrawable;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.TextureView;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.annotation.OptIn;
import androidx.media3.common.Player;
import androidx.media3.common.VideoSize;
import androidx.media3.common.util.UnstableApi;
import androidx.media3.ui.AspectRatioFrameLayout;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.PagerSnapHelper;
import androidx.recyclerview.widget.RecyclerView;

import java.util.ArrayList;
import java.util.List;

/** Gli Shorts a tutto schermo: si passa al successivo scorrendo. */
@OptIn(markerClass = UnstableApi.class)
@SuppressLint("ViewConstructor")
final class Corti extends RecyclerView implements Player.Listener {
    interface Azioni {
        void commenti(Voce v);

        void canale(Voce v);

        void condividi(Voce v);

        void piace(Voce v);

        void regola();

        void altri();
    }

    final List<Voce> voci = new ArrayList<>();
    private final Lettore lettore;
    private final Azioni azioni;
    private final LinearLayoutManager modo;
    private final Elenco elenco = new Elenco();
    private Pagina attuale;
    private int riga = -1;
    boolean aperti;

    Corti(Context c, Lettore lettore, Azioni azioni) {
        super(c);
        this.lettore = lettore;
        this.azioni = azioni;
        modo = new LinearLayoutManager(c);
        setLayoutManager(modo);
        setAdapter(elenco);
        setItemAnimator(null);
        setBackgroundColor(0xff000000);
        new PagerSnapHelper().attachToRecyclerView(this);
        lettore.player.addListener(this);
        addOnScrollListener(new OnScrollListener() {
            @Override
            public void onScrollStateChanged(RecyclerView r, int stato) {
                if (stato == SCROLL_STATE_IDLE) controlla();
            }
        });
    }

    void apri(List<Voce> nuovi, int da) {
        ferma();
        voci.clear();
        voci.addAll(nuovi);
        elenco.notifyDataSetChanged();
        aperti = true;
        scrollToPosition(da);
        post(this::controlla);
    }

    void aggiungi(List<Voce> nuovi) {
        int prima = voci.size();
        for (Voce v : nuovi) if (Dati.trova(voci, v.id) == null) voci.add(v);
        elenco.notifyItemRangeInserted(prima, voci.size() - prima);
    }

    void ferma() {
        if (attuale != null) lettore.player.clearVideoTextureView(attuale.video);
        attuale = null;
        riga = -1;
        aperti = false;
    }

    Voce voce() {
        return riga >= 0 && riga < voci.size() ? voci.get(riga) : null;
    }

    void avanti() {
        if (riga + 1 < voci.size()) smoothScrollToPosition(riga + 1);
    }

    /** Lo Short fermo sullo schermo è quello da riprodurre. */
    private void controlla() {
        if (!aperti) return;
        int i = modo.findFirstCompletelyVisibleItemPosition();
        if (i < 0) {
            if (!voci.isEmpty()) postDelayed(this::controlla, 50);
            return;
        }
        Pagina p = (Pagina) findViewHolderForAdapterPosition(i);
        if (i == riga && p == attuale || p == null) return;
        if (attuale != null) attuale.foto.setVisibility(VISIBLE);
        attuale = p;
        if (i != riga) {
            riga = i;
            lettore.apri(voci.get(i));
            // I due dopo si preparano prima, così partono subito.
            for (int j = i + 1; j < Math.min(voci.size(), i + 3); j++) {
                Voce v = voci.get(j);
                Fuori.fai(() -> Lettore.trova(v.id), (x, e) -> {
                    if (x != null && v.titolo.isEmpty()) {
                        v.titolo = x.getName();
                        v.canale = x.getUploaderName();
                        elenco.notifyItemChanged(voci.indexOf(v), "scritte");
                    }
                });
            }
            if (i > voci.size() - 5) azioni.altri();
        }
        lettore.player.setVideoTextureView(p.video);
    }

    /** Titolo e canale arrivano insieme agli indirizzi. */
    void trovato(Voce v) {
        int i = voci.indexOf(v);
        if (i >= 0) elenco.notifyItemChanged(i, "scritte");
    }

    void errore(String s) {
        if (attuale != null) attuale.titolo.setText(s);
    }

    @Override
    public void onRenderedFirstFrame() {
        if (aperti && attuale != null) attuale.foto.setVisibility(INVISIBLE);
    }

    @Override
    public void onVideoSizeChanged(VideoSize s) {
        if (aperti && attuale != null && s.height > 0) {
            attuale.quadro.setAspectRatio(s.width * s.pixelWidthHeightRatio / s.height);
            // Riempie lo schermo se si taglia poco, altrimenti si vede tutto.
            float schermo = getWidth() / (float) getHeight(), video = s.width / (float) s.height;
            boolean riempi = video < 0.8f && Math.max(schermo / video, video / schermo) < 1.3f;
            attuale.quadro.setResizeMode(riempi ? AspectRatioFrameLayout.RESIZE_MODE_ZOOM : AspectRatioFrameLayout.RESIZE_MODE_FIT);
        }
    }

    static final class Pagina extends ViewHolder {
        AspectRatioFrameLayout quadro;
        TextureView video;
        ImageView foto, pausa, dopo, piace;
        TextView titolo, canale, segui;

        Pagina(View v) {
            super(v);
        }
    }

    private final class Elenco extends Adapter<Pagina> {
        @Override
        public int getItemCount() {
            return voci.size();
        }

        @Override
        public Pagina onCreateViewHolder(ViewGroup padre, int tipo) {
            Context c = padre.getContext();
            FrameLayout f = new FrameLayout(c);
            f.setLayoutParams(new LayoutParams(PIENO, PIENO));
            Pagina p = new Pagina(f);
            p.quadro = new AspectRatioFrameLayout(c);
            p.video = new TextureView(c);
            p.quadro.addView(p.video, PIENO, PIENO);
            f.addView(p.quadro, new FrameLayout.LayoutParams(PIENO, PIENO, Gravity.CENTER));
            p.foto = new ImageView(c);
            p.foto.setScaleType(ImageView.ScaleType.CENTER_CROP);
            f.addView(p.foto, PIENO, PIENO);
            p.pausa = new ImageView(c);
            p.pausa.setImageDrawable(new Icona("M8 5L19 12L8 19Z", 0xffffffff, dp(40)));
            p.pausa.setScaleType(ImageView.ScaleType.CENTER);
            p.pausa.setBackground(forma(0x88000000, 40));
            p.pausa.setVisibility(GONE);
            f.addView(p.pausa, new FrameLayout.LayoutParams(dp(76), dp(76), Gravity.CENTER));

            p.canale = testo(c, "", 15, 0xffffffff, true);
            p.canale.setSingleLine();
            p.canale.setEllipsize(TextUtils.TruncateAt.END);
            p.canale.setPadding(0, dp(8), dp(10), dp(8));
            p.canale.setOnClickListener(v -> con(p, azioni::canale));
            p.segui = tasto(c, "", () -> con(p, v -> {
                Dati.segui(v);
                scritte(p, v);
            }));
            p.titolo = testo(c, "", 15, 0xffffffff, false);
            p.titolo.setMaxLines(3);
            p.titolo.setEllipsize(TextUtils.TruncateAt.END);
            LinearLayout nome = pila(c, false);
            LinearLayout.LayoutParams l = new LinearLayout.LayoutParams(GIUSTO, GIUSTO);
            nome.addView(p.canale, l);
            nome.addView(p.segui);
            p.canale.setMaxWidth(dp(180));
            LinearLayout scritte = pila(c, true, nome, p.titolo);
            LinearLayout lato = pila(c, true);
            p.dopo = icona(c, Icona.DOPO, T("Guarda dopo", "Watch later"), () -> con(p, v -> {
                Dati.cambiaDopo(v);
                scritte(p, v);
            }));
            p.piace = icona(c, Icona.PIACE, T("Mi piace", "Like"), () -> con(p, azioni::piace));
            for (ImageView i : new ImageView[]{p.piace, icona(c, Icona.COMMENTI, T("Commenti", "Comments"), () -> con(p, azioni::commenti)), p.dopo,
                    icona(c, Icona.CONDIVIDI, T("Condividi", "Share"), () -> con(p, azioni::condividi)),
                    icona(c, Icona.INGRANAGGIO, T("Qualità e lingua", "Quality and language"), () -> con(p, v -> azioni.regola()))}) {
                i.setBackground(premibile(0x66000000, 25));
                lato.addView(i, lp(dp(50), dp(50), 0, 0, 6, 0, 6));
            }
            LinearLayout sotto = pila(c, false);
            sotto.setGravity(Gravity.BOTTOM);
            sotto.setPadding(dp(14), dp(40), dp(10), dp(14));
            sotto.setBackground(new GradientDrawable(GradientDrawable.Orientation.BOTTOM_TOP, new int[]{0xaa000000, 0}));
            sotto.addView(scritte, lp(0, GIUSTO, 1, 0, 0, 12, 0));
            sotto.addView(lato);
            f.addView(sotto, new FrameLayout.LayoutParams(PIENO, GIUSTO, Gravity.BOTTOM));
            f.setOnClickListener(v -> {
                if (p != attuale) return;
                boolean va = lettore.player.getPlayWhenReady();
                lettore.player.setPlayWhenReady(!va);
                p.pausa.setVisibility(va ? VISIBLE : GONE);
            });
            return p;
        }

        private void con(Pagina p, java.util.function.Consumer<Voce> fai) {
            int i = p.getBindingAdapterPosition();
            if (i >= 0) fai.accept(voci.get(i));
        }

        void scritte(Pagina p, Voce v) {
            p.titolo.setText(v.titolo);
            p.canale.setText(v.canale);
            boolean si = Dati.seguito(v.idCanale);
            p.segui.setText(si ? T("Seguito ✓", "Following ✓") : T("Segui", "Follow"));
            scelto(p.segui, !si);
            p.segui.setVisibility(v.idCanale.isEmpty() ? GONE : VISIBLE);
            p.piace.setImageDrawable(Boolean.TRUE.equals(Dati.PIACE.get(v.id)) ? new Icona(Icona.PIACE, Dati.colore(), dp(24)).piena()
                    : new Icona(Icona.PIACE, 0xffffffff, dp(24)));
            p.dopo.setImageDrawable(new Icona(Icona.DOPO, Dati.trova(Dati.dopo, v.id) != null ? Dati.colore() : 0xffffffff, dp(24)));
        }

        @Override
        public void onBindViewHolder(Pagina p, int i, List<Object> cosa) {
            if (cosa.isEmpty()) onBindViewHolder(p, i);
            else scritte(p, voci.get(i));
        }

        @Override
        public void onBindViewHolder(Pagina p, int i) {
            Voce v = voci.get(i);
            scritte(p, v);
            p.pausa.setVisibility(GONE);
            p.foto.setVisibility(VISIBLE);
            Fuori.foto(p.foto, dp(400), v.foto, "https://i.ytimg.com/vi/" + v.id + "/hqdefault.jpg");
        }
    }
}
