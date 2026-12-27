package org.palvideo.app;

import android.app.Activity;
import android.content.Context;
import android.content.res.ColorStateList;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.ColorFilter;
import android.graphics.Outline;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PixelFormat;
import android.graphics.Typeface;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.GradientDrawable;
import android.graphics.drawable.RippleDrawable;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.ViewOutlineProvider;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.core.view.WindowCompat;

/** Colori, misure e pezzi dell'interfaccia: gli stessi della versione per computer. */
final class Stile {
    static final int FONDO = 0xff141417, BARRA = 0xff1b1b1f, TASTO = 0xff2d2d33, CAMPO = 0xff26262b, BORDO = 0xff3a3a42,
            CHIARO = 0xffececef, TENUE = 0xffa0a0a8;
    static final int PIENO = ViewGroup.LayoutParams.MATCH_PARENT, GIUSTO = ViewGroup.LayoutParams.WRAP_CONTENT;
    private static float densita = 1;

    static void misura(Activity a) {
        densita = a.getResources().getDisplayMetrics().density;
        // Contenuto sotto le barre di sistema: ci pensano i margini di ogni pagina.
        WindowCompat.setDecorFitsSystemWindows(a.getWindow(), false);
    }

    static int dp(float x) {
        return Math.round(x * densita);
    }

    static GradientDrawable forma(int colore, float raggio) {
        GradientDrawable g = new GradientDrawable();
        g.setColor(colore);
        g.setCornerRadius(dp(raggio));
        return g;
    }

    static Drawable premibile(int colore, float raggio) {
        return new RippleDrawable(ColorStateList.valueOf(0x33ffffff), colore == 0 ? null : forma(colore, raggio),
                forma(Color.WHITE, raggio));
    }

    static TextView testo(Context c, String s, float grande, int colore, boolean grassetto) {
        TextView t = new TextView(c);
        t.setText(s);
        t.setTextSize(grande);
        t.setTextColor(colore);
        if (grassetto) t.setTypeface(Typeface.create("sans-serif-medium", Typeface.NORMAL));
        return t;
    }

    static TextView tasto(Context c, String s, Runnable fai) {
        TextView t = testo(c, s, 14, CHIARO, true);
        t.setGravity(Gravity.CENTER);
        t.setSingleLine();
        t.setMinHeight(dp(40));
        t.setPadding(dp(16), dp(8), dp(16), dp(8));
        t.setBackground(premibile(TASTO, 20));
        t.setOnClickListener(v -> fai.run());
        return t;
    }

    static void scelto(TextView t, boolean si) {
        t.setSelected(si);
        t.setBackground(premibile(si ? Dati.colore() : TASTO, 20));
        t.setTextColor(si ? FONDO : CHIARO);
    }

    static ImageView icona(Context c, String quale, String nome, Runnable fai) {
        ImageView i = new ImageView(c);
        i.setImageDrawable(new Icona(quale, CHIARO, dp(24)));
        i.setScaleType(ImageView.ScaleType.CENTER);
        i.setContentDescription(nome);
        i.setTooltipText(nome);
        i.setBackground(premibile(0, 24));
        i.setOnClickListener(v -> fai.run());
        return i;
    }

    static LinearLayout pila(Context c, boolean verticale, View... dentro) {
        LinearLayout l = new LinearLayout(c);
        l.setOrientation(verticale ? LinearLayout.VERTICAL : LinearLayout.HORIZONTAL);
        if (!verticale) l.setGravity(Gravity.CENTER_VERTICAL);
        for (View v : dentro) l.addView(v);
        return l;
    }

    static LinearLayout.LayoutParams lp(int larga, int alta, float peso, int sx, int su, int dx, int giu) {
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(larga, alta, peso);
        p.setMargins(dp(sx), dp(su), dp(dx), dp(giu));
        return p;
    }

    static void arrotonda(View v, float raggio) {
        v.setOutlineProvider(new ViewOutlineProvider() {
            @Override
            public void getOutline(View x, Outline o) {
                o.setRoundRect(0, 0, x.getWidth(), x.getHeight(), dp(raggio));
            }
        });
        v.setClipToOutline(true);
    }

    /** Un'icona a linee, dagli stessi tracciati SVG della versione per computer. */
    static final class Icona extends Drawable {
        static final String CASA = "M3 11L12 3L21 11M5 9.5V21H10V15H14V21H19V9.5",
                SHORTS = "M7 2.5H17L19 4.5V19.5L17 21.5H7L5 19.5V4.5ZM10 9V15L15 12Z",
                SEGUITI = "M4 7H20M7 3H17M4 11H20V21H4ZM10.5 13.5V18.5L14.5 16Z",
                DOPO = "O12 12 9M12 7.5V12L15.5 14", CRONOLOGIA = "O12 12 9M12 7V12H16M3 3V8H8",
                CERCA = "O10.5 10.5 6.5M15.5 15.5L21 21", INGRANAGGIO = "M4 7H13M17 7H20M4 17H7M11 17H20M15 4.5V9.5M9 14.5V19.5",
                INDIETRO = "M20 12H4M11 5L4 12L11 19", CHIUDI = "M6 6L18 18M18 6L6 18",
                COMMENTI = "M4 4H20V16H12L7 20.5V16H4Z", INVIA = "M4 12L20 4L14 20L11 13Z",
                PIACE = "M3 10.5H7V21H3ZM7 11L11.5 3L14 4.5L13 9.5H20L21 11.5L19 19.5L17.5 21H7",
                CONDIVIDI = "M12 15V3M7.5 7L12 3L16.5 7M5 12V21H19V12", ALTRO = "O12 5 .8M0 0O12 12 .8M0 0O12 19 .8";
        private final Paint penna = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path traccia = new Path();
        private final int lato;

        Icona(String svg, int colore, int lato) {
            this.lato = lato;
            penna.setColor(colore);
            penna.setStyle(Paint.Style.STROKE);
            penna.setStrokeWidth(1.8f);
            penna.setStrokeCap(Paint.Cap.ROUND);
            penna.setStrokeJoin(Paint.Join.ROUND);
            float x = 0, y = 0;
            java.util.regex.Matcher m = java.util.regex.Pattern.compile("([MLHVOZ])([^MLHVOZ]*)").matcher(svg);
            while (m.find()) {
                String[] n = m.group(2).trim().split(" ");
                char k = m.group(1).charAt(0);
                if (k == 'Z') traccia.close();
                else if (k == 'O') {
                    traccia.addCircle(Float.parseFloat(n[0]), Float.parseFloat(n[1]), Float.parseFloat(n[2]), Path.Direction.CW);
                } else {
                    if (k != 'V') x = Float.parseFloat(n[0]);
                    if (k != 'H') y = Float.parseFloat(n[k == 'V' ? 0 : 1]);
                    if (k == 'M') traccia.moveTo(x, y);
                    else traccia.lineTo(x, y);
                }
            }
        }

        Icona piena() {
            penna.setStyle(Paint.Style.FILL_AND_STROKE);
            return this;
        }

        @Override
        public void draw(Canvas c) {
            c.save();
            c.translate(getBounds().left, getBounds().top);
            c.scale(getBounds().width() / 24f, getBounds().height() / 24f);
            c.drawPath(traccia, penna);
            c.restore();
        }

        @Override
        public int getIntrinsicWidth() {
            return lato;
        }

        @Override
        public int getIntrinsicHeight() {
            return lato;
        }

        @Override
        public void setAlpha(int a) {
            penna.setAlpha(a);
        }

        @Override
        public void setColorFilter(ColorFilter f) {
            penna.setColorFilter(f);
        }

        @Override
        public int getOpacity() {
            return PixelFormat.TRANSLUCENT;
        }
    }
}
