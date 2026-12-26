package org.palvideo.app;

import static org.palvideo.app.Dati.T;
import static org.palvideo.app.Stile.*;

import android.content.Context;
import android.text.TextUtils;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.recyclerview.widget.RecyclerView;

import java.util.ArrayList;
import java.util.List;

/** Le schede dei video: grandi negli elenchi, strette accanto al video aperto. */
final class Schede extends RecyclerView.Adapter<Schede.Scheda> {
    interface Azioni {
        void apri(List<Voce> voci, int riga);

        void menu(View da, Voce v);
    }

    final List<Voce> voci = new ArrayList<>();
    boolean alte;       // elenco di soli Shorts: schede verticali
    private final boolean strette;
    private final Azioni azioni;

    Schede(boolean strette, Azioni azioni) {
        this.strette = strette;
        this.azioni = azioni;
    }

    static final class Scheda extends RecyclerView.ViewHolder {
        ImageView foto;
        TextView titolo, info, durata;
        View visto;

        Scheda(View v) {
            super(v);
        }
    }

    /** Un riquadro che tiene le proporzioni. */
    static final class Riquadro extends FrameLayout {
        float forma = 9 / 16f;

        Riquadro(Context c) {
            super(c);
        }

        @Override
        protected void onMeasure(int l, int a) {
            super.onMeasure(l, MeasureSpec.makeMeasureSpec(Math.round(MeasureSpec.getSize(l) * forma), MeasureSpec.EXACTLY));
        }
    }

    @Override
    public int getItemCount() {
        return voci.size();
    }

    @Override
    public int getItemViewType(int i) {
        return alte && voci.get(i).shorts ? 1 : 0;
    }

    @Override
    public Scheda onCreateViewHolder(ViewGroup padre, int tipo) {
        Context c = padre.getContext();
        Riquadro r = new Riquadro(c);
        if (tipo == 1) r.forma = 16 / 9f;
        r.setBackgroundColor(CAMPO);
        arrotonda(r, 12);
        ImageView foto = new ImageView(c);
        foto.setScaleType(ImageView.ScaleType.CENTER_CROP);
        r.addView(foto, PIENO, PIENO);
        TextView durata = testo(c, "", 12, 0xffffffff, true);
        durata.setBackground(forma(0xcc000000, 6));
        durata.setPadding(dp(6), dp(1), dp(6), dp(2));
        FrameLayout.LayoutParams d = new FrameLayout.LayoutParams(GIUSTO, GIUSTO, Gravity.BOTTOM | Gravity.END);
        d.setMargins(0, 0, dp(6), dp(8));
        r.addView(durata, d);
        View visto = new View(c);
        visto.setBackgroundColor(Dati.colore());
        r.addView(visto, new FrameLayout.LayoutParams(0, dp(4), Gravity.BOTTOM));

        TextView titolo = testo(c, "", strette ? 14 : 15, CHIARO, true), info = testo(c, "", 13, TENUE, false);
        titolo.setMaxLines(2);
        titolo.setEllipsize(TextUtils.TruncateAt.END);
        info.setMaxLines(2);
        info.setEllipsize(TextUtils.TruncateAt.END);
        LinearLayout scritte = pila(c, true, titolo, info);
        ImageView altro = icona(c, Icona.ALTRO, T("Altro", "More"), () -> { });
        LinearLayout tutto;
        if (strette) {
            tutto = pila(c, false);
            tutto.addView(r, lp(dp(150), GIUSTO, 0, 12, 6, 10, 6));
        } else {
            tutto = pila(c, true);
            tutto.addView(r, lp(PIENO, GIUSTO, 0, 8, 6, 8, 0));
        }
        LinearLayout sotto = pila(c, false);
        sotto.setGravity(Gravity.TOP);
        sotto.addView(scritte, lp(0, GIUSTO, 1, strette ? 0 : 12, 6, 0, 8));
        sotto.addView(altro, new LinearLayout.LayoutParams(dp(40), dp(44)));
        tutto.addView(sotto, strette ? lp(0, GIUSTO, 1, 0, 0, 0, 0) : lp(PIENO, GIUSTO, 0, 0, 0, 0, 0));
        tutto.setLayoutParams(new RecyclerView.LayoutParams(PIENO, GIUSTO));
        tutto.setBackground(premibile(0, 14));
        Scheda s = new Scheda(tutto);
        s.foto = foto;
        s.titolo = titolo;
        s.info = info;
        s.durata = durata;
        s.visto = visto;
        tutto.setOnClickListener(v -> {
            int i = s.getBindingAdapterPosition();
            if (i >= 0) azioni.apri(voci, i);
        });
        View.OnClickListener menu = v -> {
            int i = s.getBindingAdapterPosition();
            if (i >= 0) azioni.menu(altro, voci.get(i));
        };
        altro.setOnClickListener(menu);
        tutto.setOnLongClickListener(v -> {
            menu.onClick(v);
            return true;
        });
        return s;
    }

    @Override
    public void onBindViewHolder(Scheda s, int i) {
        Voce v = voci.get(i);
        s.titolo.setText(v.titolo.isEmpty() ? "Short" : v.titolo);
        s.info.setText(v.canale.isEmpty() || v.info.isEmpty() ? v.canale + v.info : v.canale + " · " + v.info);
        s.durata.setText(v.durata);
        s.durata.setVisibility(v.durata.isEmpty() ? View.GONE : View.VISIBLE);
        Voce x = v.shorts ? null : Dati.trova(Dati.cronologia, v.id);
        float quanto = x == null || x.dur <= 0 ? 0 : Math.min(1, x.pos / (float) x.dur);
        s.visto.setVisibility(quanto > 0.01 ? View.VISIBLE : View.GONE);
        s.visto.setPivotX(0);
        s.visto.setScaleX(quanto);
        s.visto.getLayoutParams().width = PIENO;
        s.visto.requestLayout();
        Fuori.foto(s.foto, dp(strette ? 150 : 340), v.foto, "https://i.ytimg.com/vi/" + v.id + "/hqdefault.jpg");
    }

    void metti(List<Voce> nuove) {
        voci.clear();
        voci.addAll(nuove);
        notifyDataSetChanged();
    }

    void aggiungi(List<Voce> nuove) {
        int prima = voci.size();
        for (Voce v : nuove) if (Dati.trova(voci, v.id) == null) voci.add(v);
        notifyItemRangeInserted(prima, voci.size() - prima);
    }
}
