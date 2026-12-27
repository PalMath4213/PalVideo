package org.palvideo.app;

import static org.palvideo.app.Dati.T;
import static org.palvideo.app.Stile.*;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.PictureInPictureParams;
import android.content.Intent;
import android.content.pm.ActivityInfo;
import android.content.res.Configuration;
import android.os.Build;
import android.os.Bundle;
import android.text.Editable;
import android.text.Html;
import android.text.TextUtils;
import android.text.TextWatcher;
import android.text.method.LinkMovementMethod;
import android.util.Rational;
import android.view.GestureDetector;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.OrientationEventListener;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.HorizontalScrollView;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.PopupMenu;
import android.widget.ProgressBar;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import androidx.annotation.OptIn;
import androidx.core.graphics.Insets;
import androidx.core.view.ViewCompat;
import androidx.core.view.WindowCompat;
import androidx.core.view.WindowInsetsCompat;
import androidx.core.view.WindowInsetsControllerCompat;
import androidx.media3.common.Player;
import androidx.media3.common.util.UnstableApi;
import androidx.media3.ui.PlayerView;
import androidx.recyclerview.widget.GridLayoutManager;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import org.schabi.newpipe.extractor.stream.Description;
import org.schabi.newpipe.extractor.stream.StreamInfo;
import org.schabi.newpipe.extractor.stream.StreamType;

import java.text.NumberFormat;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.Callable;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** La finestra dell'app: gli elenchi, il video aperto e gli Shorts. */
@OptIn(markerClass = UnstableApi.class)
public final class Principale extends Activity implements Lettore.Ascolta, Schede.Azioni, Corti.Azioni {
    private static final Pattern LINK = Pattern.compile(
            "(?:youtu\\.be/|youtube\\.com/(shorts/|live/|embed/|watch\\?(?:\\S*&)?v=))([\\w-]{11})");
    private static final int HOME = 0, SHORTS = 1, SEGUITI = 2, DOPO = 3, CRONOLOGIA = 4;

    private FrameLayout radice, palco;
    private LinearLayout elenco, guarda, sotto, pillole, foglio, barra;
    private Corti corti;
    private RecyclerView lista;
    private GridLayoutManager griglia;
    private Schede schede, prossimi;
    private TextView stato, titolo, dettagli, nomeCanale, segui, tastoPiace, tastoDopo, tastoQualita, tastoLingua, descrizione, errore;
    private ProgressBar attesa;
    private EditText campo;
    private LinearLayout idee;
    private PlayerView schermo;
    private Lettore lettore;
    private VistaCommenti commenti, commentiCorti;
    private final TextView[] fogli = new TextView[3], voci = new TextView[5];
    private View[] pagine;

    private int scheda;
    private String ricerca = "", canale = "", nome = "";     // sopra la scheda: una ricerca o un canale
    private boolean shorts, carica, pieno, dalFeed, bloccato, inPip;
    private String categoria = "", parlata = "";
    private final java.util.Set<String> inCorso = new java.util.HashSet<>();       // i «Mi piace» che stanno partendo
    private YouTube.Pagina pagina;
    private int giro;
    private String aspetto = "";
    private OrientationEventListener verso;
    private final Runnable segna = new Runnable() {
        @Override
        public void run() {
            if (lettore.player.isPlaying()) lettore.segna();
            Fuori.SCHERMO.postDelayed(this, 5000);
        }
    };

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        Dati.apri(this);
        misura(this);
        parlata = Dati.testo("audio", "");
        lettore = new Lettore(this, this);
        lettore.player.addListener(new Player.Listener() {
            @Override
            public void onIsPlayingChanged(boolean si) {
                schermo.setKeepScreenOn(si);
                corti.setKeepScreenOn(si);
                riquadro();
            }
        });
        verso = new OrientationEventListener(this) {
            @Override
            public void onOrientationChanged(int g) {
                // Dopo il pulsante a tutto schermo il telefono torna libero quando lo si gira davvero così.
                if (!bloccato || g < 0) return;
                boolean dritto = g < 25 || g > 335, steso = Math.abs(g - 90) < 25 || Math.abs(g - 270) < 25;
                if (pieno ? steso : dritto) {
                    bloccato = false;
                    setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED);
                }
            }
        };
        costruisci();
        Fuori.pulisci(this);
        if (!daFuori(getIntent())) vai(HOME);
    }

    // --- costruzione ----------------------------------------------------------
    private void costruisci() {
        aspetto = Dati.testo("colore", "Blu") + Dati.italiano;
        radice = new FrameLayout(this);
        radice.setBackgroundColor(FONDO);

        TextView marchio = testo(this, "", 21, CHIARO, true);
        marchio.setText(Html.fromHtml(String.format("<b>Pal<font color='#%06x'>Video</font></b>", Dati.colore() & 0xffffff), 0));
        marchio.setOnClickListener(v -> vai(HOME));
        campo = new EditText(this);
        campo.setHint(T("Cerca o incolla un link", "Search or paste a link"));
        campo.setHintTextColor(TENUE);
        campo.setTextColor(CHIARO);
        campo.setTextSize(15);
        campo.setSingleLine();
        campo.setImeOptions(EditorInfo.IME_ACTION_SEARCH);
        campo.setBackground(forma(CAMPO, 21));
        campo.setPadding(dp(16), 0, dp(16), 0);
        campo.setOnEditorActionListener((v, a, e) -> {
            cerca(campo.getText().toString());
            return true;
        });
        campo.setOnFocusChangeListener((v, si) -> {
            if (!si) idee.setVisibility(View.GONE);
        });
        campo.addTextChangedListener(new TextWatcher() {
            private final Runnable chiedi = Principale.this::suggerisci;

            @Override
            public void beforeTextChanged(CharSequence s, int a, int c, int d) { }

            @Override
            public void onTextChanged(CharSequence s, int a, int c, int d) { }

            @Override
            public void afterTextChanged(Editable s) {
                Fuori.SCHERMO.removeCallbacks(chiedi);
                if (campo.hasFocus()) Fuori.SCHERMO.postDelayed(chiedi, 220);
            }
        });
        LinearLayout sopra = pila(this, false);
        sopra.setBackgroundColor(BARRA);
        sopra.addView(marchio, lp(GIUSTO, GIUSTO, 0, 14, 0, 10, 0));
        sopra.addView(campo, lp(0, dp(42), 1, 0, 8, 2, 8));
        sopra.addView(icona(this, Icona.INGRANAGGIO, T("Impostazioni", "Settings"),
                () -> startActivityForResult(new Intent(this, Impostazioni.class), 2)), new LinearLayout.LayoutParams(dp(48), dp(48)));

        pillole = pila(this, false);
        pillole.setPadding(dp(8), dp(8), dp(8), dp(4));
        HorizontalScrollView file = new HorizontalScrollView(this);
        file.setHorizontalScrollBarEnabled(false);
        file.addView(pillole);

        schede = new Schede(false, this);
        lista = new RecyclerView(this);
        griglia = new GridLayoutManager(this, 1);
        lista.setLayoutManager(griglia);
        lista.setAdapter(schede);
        lista.setItemAnimator(null);
        lista.setClipToPadding(false);
        lista.setPadding(0, 0, 0, dp(12));
        lista.addOnScrollListener(new RecyclerView.OnScrollListener() {
            @Override
            public void onScrolled(RecyclerView r, int x, int y) {
                if (y > 0 && griglia.findLastVisibleItemPosition() > schede.voci.size() - 6) altri();
            }
        });
        stato = testo(this, "", 15, TENUE, false);
        stato.setGravity(Gravity.CENTER);
        stato.setPadding(dp(32), dp(32), dp(32), dp(32));
        attesa = new ProgressBar(this);
        attesa.setIndeterminateTintList(android.content.res.ColorStateList.valueOf(Dati.colore()));
        idee = pila(this, true);
        idee.setBackgroundColor(BARRA);
        idee.setElevation(dp(6));
        idee.setVisibility(View.GONE);
        FrameLayout corpo = new FrameLayout(this);
        corpo.addView(lista);
        corpo.addView(stato, new FrameLayout.LayoutParams(PIENO, GIUSTO, Gravity.CENTER));
        corpo.addView(attesa, new FrameLayout.LayoutParams(dp(44), dp(44), Gravity.CENTER));
        corpo.addView(idee, new FrameLayout.LayoutParams(PIENO, GIUSTO));
        elenco = pila(this, true, sopra);
        elenco.addView(file, lp(PIENO, GIUSTO, 0, 0, 0, 0, 0));
        elenco.addView(corpo, lp(PIENO, 0, 1, 0, 0, 0, 0));

        corti = new Corti(this, lettore, this);
        corti.setVisibility(View.GONE);
        FrameLayout centro = new FrameLayout(this);
        centro.addView(elenco);
        centro.addView(corti);
        barra = pila(this, false);
        barra.setBackgroundColor(BARRA);
        String[] nomi = {"Home", "Shorts", T("Seguiti", "Following"), T("Guarda dopo", "Watch later"), T("Cronologia", "History")};
        for (int i = 0; i < 5; i++) {
            int n = i;
            voci[i] = testo(this, nomi[i], 11, CHIARO, true);
            voci[i].setGravity(Gravity.CENTER);
            voci[i].setSingleLine();
            voci[i].setPadding(0, dp(7), 0, dp(6));
            voci[i].setBackground(premibile(0, 12));
            voci[i].setOnClickListener(v -> vai(n));
            barra.addView(voci[i], lp(0, GIUSTO, 1, 0, 0, 0, 0));
        }
        LinearLayout tutto = pila(this, true);
        tutto.addView(centro, lp(PIENO, 0, 1, 0, 0, 0, 0));
        tutto.addView(barra, lp(PIENO, GIUSTO, 0, 0, 0, 0, 0));
        radice.addView(tutto);
        radice.addView(costruisciGuarda());

        // I commenti degli Shorts salgono da sotto.
        commentiCorti = new VistaCommenti(this);
        LinearLayout testa = pila(this, false);
        testa.addView(testo(this, T("Commenti", "Comments"), 17, CHIARO, true), lp(0, GIUSTO, 1, 16, 0, 0, 0));
        testa.addView(icona(this, Icona.CHIUDI, T("Chiudi", "Close"), () -> foglio.setVisibility(View.GONE)), new LinearLayout.LayoutParams(dp(50), dp(50)));
        foglio = pila(this, true, testa);
        foglio.addView(commentiCorti, lp(PIENO, 0, 1, 0, 0, 0, 0));
        foglio.setBackground(forma(BARRA, 18));
        foglio.setClickable(true);
        foglio.setVisibility(View.GONE);
        radice.addView(foglio, new FrameLayout.LayoutParams(PIENO, PIENO, Gravity.BOTTOM));
        setContentView(radice);
        ViewCompat.setOnApplyWindowInsetsListener(radice, (v, w) -> {
            Insets s = w.getInsets(WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout());
            Insets t = w.getInsets(WindowInsetsCompat.Type.ime());
            if (pieno || inPip) v.setPadding(0, 0, 0, 0);
            else v.setPadding(s.left, s.top, s.right, Math.max(s.bottom, t.bottom));
            barra.setVisibility(t.bottom > s.bottom ? View.GONE : View.VISIBLE);
            return WindowInsetsCompat.CONSUMED;
        });
        disponi();
    }

    private View costruisciGuarda() {
        schermo = new PlayerView(this);
        schermo.setBackgroundColor(0xff000000);
        schermo.setShowSubtitleButton(true);
        schermo.setShowNextButton(false);
        schermo.setShowPreviousButton(false);
        schermo.setShowBuffering(PlayerView.SHOW_BUFFERING_ALWAYS);
        schermo.setControllerShowTimeoutMs(3000);
        schermo.setFullscreenButtonClickListener(si -> {
            if (si != pieno) schermoIntero(si);     // arriva anche quando lo stato lo cambia l'app
        });
        GestureDetector dita = new GestureDetector(this, new GestureDetector.SimpleOnGestureListener() {
            @Override
            public boolean onDown(MotionEvent e) {
                return true;
            }

            @Override
            public boolean onSingleTapConfirmed(MotionEvent e) {
                if (schermo.isControllerFullyVisible()) schermo.hideController();
                else schermo.showController();
                return true;
            }

            @Override
            public boolean onDoubleTap(MotionEvent e) {
                if (e.getX() > schermo.getWidth() / 2f) lettore.player.seekForward();
                else lettore.player.seekBack();
                return true;
            }
        });
        // Niente performClick: PlayerView mostrerebbe i comandi e onSingleTapConfirmed li richiuderebbe.
        schermo.setOnTouchListener((v, e) -> {
            dita.onTouchEvent(e);
            return true;
        });
        errore = testo(this, "", 15, CHIARO, false);
        errore.setGravity(Gravity.CENTER);
        errore.setPadding(dp(24), dp(16), dp(24), dp(16));
        errore.setBackgroundColor(0xcc000000);
        errore.setVisibility(View.GONE);
        errore.setOnClickListener(v -> {
            errore.setVisibility(View.GONE);
            if (lettore.voce != null) lettore.apri(lettore.voce);
        });
        palco = new FrameLayout(this);
        palco.setBackgroundColor(0xff000000);
        palco.addView(schermo, PIENO, PIENO);
        palco.addView(errore, PIENO, PIENO);

        titolo = testo(this, "", 17, CHIARO, true);
        titolo.setMaxLines(2);
        titolo.setEllipsize(TextUtils.TruncateAt.END);
        dettagli = testo(this, "", 13, TENUE, false);
        nomeCanale = tasto(this, "", () -> canale(lettore.voce));
        nomeCanale.setMaxWidth(dp(190));
        nomeCanale.setEllipsize(TextUtils.TruncateAt.END);
        segui = tasto(this, "", () -> {
            Dati.segui(lettore.voce);
            pulsanti();
        });
        tastoPiace = tasto(this, "", () -> piace(lettore.voce));
        tastoDopo = tasto(this, "", () -> {
            Dati.cambiaDopo(lettore.voce);
            pulsanti();
        });
        tastoQualita = tasto(this, "", () -> Scelte.qualita(this, lettore, false, this::pulsanti));
        tastoLingua = tasto(this, "", () -> Scelte.lingue(this, lettore, this::pulsanti));
        LinearLayout tasti = pila(this, false);
        for (TextView t : new TextView[]{nomeCanale, segui, tastoPiace, tastoLingua, tastoQualita, tastoDopo,
                tasto(this, T("Condividi", "Share"), () -> condividi(lettore.voce))}) tasti.addView(t, lp(GIUSTO, GIUSTO, 0, 0, 0, 8, 0));
        HorizontalScrollView fila = new HorizontalScrollView(this);
        fila.setHorizontalScrollBarEnabled(false);
        fila.setClipToPadding(false);
        fila.setPadding(dp(12), 0, dp(4), 0);
        fila.addView(tasti);
        LinearLayout linguette = pila(this, false);
        String[] nomi = {T("Prossimi", "Up next"), T("Commenti", "Comments"), T("Descrizione", "Description")};
        for (int i = 0; i < 3; i++) {
            int n = i;
            fogli[i] = tasto(this, nomi[i], () -> foglio(n));
            linguette.addView(fogli[i], lp(GIUSTO, GIUSTO, 0, 0, 0, 8, 0));
        }
        prossimi = new Schede(true, this);
        RecyclerView accanto = new RecyclerView(this);
        accanto.setLayoutManager(new LinearLayoutManager(this));
        accanto.setAdapter(prossimi);
        commenti = new VistaCommenti(this);
        descrizione = testo(this, "", 15, CHIARO, false);
        descrizione.setPadding(dp(14), dp(8), dp(14), dp(20));
        descrizione.setLinkTextColor(Dati.colore());
        descrizione.setTextIsSelectable(true);
        ScrollView s = new ScrollView(this);
        s.addView(descrizione);
        pagine = new View[]{accanto, commenti, s};
        FrameLayout dentro = new FrameLayout(this);
        for (View v : pagine) dentro.addView(v, PIENO, PIENO);
        sotto = pila(this, true);
        sotto.addView(titolo, lp(PIENO, GIUSTO, 0, 14, 12, 14, 2));
        sotto.addView(dettagli, lp(PIENO, GIUSTO, 0, 14, 0, 14, 10));
        sotto.addView(fila, lp(PIENO, GIUSTO, 0, 0, 0, 0, 10));
        sotto.addView(linguette, lp(PIENO, GIUSTO, 0, 12, 0, 12, 4));
        sotto.addView(dentro, lp(PIENO, 0, 1, 0, 0, 0, 0));
        guarda = pila(this, true, palco, sotto);
        guarda.setGravity(Gravity.TOP);
        guarda.setBackgroundColor(FONDO);
        guarda.setClickable(true);
        guarda.setVisibility(View.GONE);
        return guarda;
    }

    /** Margini delle barre di sistema per le altre pagine. */
    static void margini(View v) {
        ViewCompat.setOnApplyWindowInsetsListener(v, (x, w) -> {
            Insets s = w.getInsets(WindowInsetsCompat.Type.systemBars() | WindowInsetsCompat.Type.displayCutout()
                    | WindowInsetsCompat.Type.ime());
            x.setPadding(s.left, s.top, s.right, s.bottom);
            return WindowInsetsCompat.CONSUMED;
        });
    }

    /** Adatta colonne e lettore alla forma dello schermo. */
    private void disponi() {
        Configuration c = getResources().getConfiguration();
        griglia.setSpanCount(shorts ? Math.max(2, c.screenWidthDp / 200) : Math.max(1, c.screenWidthDp / 330));
        boolean largo = c.screenWidthDp > c.screenHeightDp, tablet = c.smallestScreenWidthDp >= 600;
        boolean solo = pieno || inPip;
        guarda.setOrientation(largo && !solo ? LinearLayout.HORIZONTAL : LinearLayout.VERTICAL);
        sotto.setVisibility(solo ? View.GONE : View.VISIBLE);
        if (solo) {
            palco.setLayoutParams(new LinearLayout.LayoutParams(PIENO, PIENO));
        } else if (largo) {
            palco.setLayoutParams(new LinearLayout.LayoutParams(0, PIENO, tablet ? 1.9f : 1.5f));
            sotto.setLayoutParams(new LinearLayout.LayoutParams(0, PIENO, 1));
        } else {
            palco.setLayoutParams(new LinearLayout.LayoutParams(PIENO, dp(c.screenWidthDp) * 9 / 16));
            sotto.setLayoutParams(new LinearLayout.LayoutParams(PIENO, 0, 1));
        }
        FrameLayout.LayoutParams f = (FrameLayout.LayoutParams) foglio.getLayoutParams();
        f.topMargin = dp(c.screenHeightDp) / 4;
        f.width = tablet ? dp(520) : PIENO;
        f.gravity = Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL;
        foglio.setLayoutParams(f);
        WindowInsetsControllerCompat w = WindowCompat.getInsetsController(getWindow(), radice);
        w.setSystemBarsBehavior(WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
        if (pieno) w.hide(WindowInsetsCompat.Type.systemBars());
        else w.show(WindowInsetsCompat.Type.systemBars());
        w.setAppearanceLightStatusBars(false);
        w.setAppearanceLightNavigationBars(false);
        if (Build.VERSION.SDK_INT >= 28) {
            android.view.WindowManager.LayoutParams p = getWindow().getAttributes();
            p.layoutInDisplayCutoutMode = android.view.WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(p);
        }
        ViewCompat.requestApplyInsets(radice);
    }

    private void schermoIntero(boolean si) {
        pieno = si;
        if (getResources().getConfiguration().smallestScreenWidthDp < 600) {
            bloccato = true;
            setRequestedOrientation(si ? ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE : ActivityInfo.SCREEN_ORIENTATION_SENSOR_PORTRAIT);
        }
        schermo.setFullscreenButtonState(si);
        disponi();
    }

    @Override
    public void onConfigurationChanged(Configuration c) {
        super.onConfigurationChanged(c);
        if (guarda.getVisibility() == View.VISIBLE && !inPip && !bloccato && c.smallestScreenWidthDp < 600) {
            pieno = c.orientation == Configuration.ORIENTATION_LANDSCAPE;
            schermo.setFullscreenButtonState(pieno);
        }
        disponi();
    }

    // --- elenchi ----------------------------------------------------------------
    private void vai(int n) {
        boolean stessa = n == scheda && ricerca.isEmpty() && canale.isEmpty();
        if (stessa && n != SHORTS && lista.computeVerticalScrollOffset() > 0) {
            lista.smoothScrollToPosition(0);
            return;
        }
        scheda = n;
        ricerca = canale = nome = "";
        categoria = "";
        campo.setText("");
        chiudiTastiera();
        mostra();
    }

    private void cerca(String s) {
        s = s.trim();
        if (s.isEmpty()) return;
        chiudiTastiera();
        if (apriLink(s)) return;
        campo.setText(s);
        ricerca = s;
        canale = "";
        shorts = false;
        Dati.metti("ultima", s);
        mostra();
    }

    private void chiudiTastiera() {
        campo.clearFocus();
        idee.setVisibility(View.GONE);
        getSystemService(InputMethodManager.class).hideSoftInputFromWindow(campo.getWindowToken(), 0);
    }

    private void suggerisci() {
        String s = campo.getText().toString().trim();
        idee.removeAllViews();
        idee.setVisibility(View.GONE);
        if (s.length() < 2 || s.contains("://")) return;
        Fuori.fai(() -> YouTube.suggerimenti(s), (r, e) -> {
            if (r == null || !campo.hasFocus() || !s.equals(campo.getText().toString().trim())) return;
            idee.removeAllViews();
            for (String x : r) {
                TextView t = testo(this, x, 16, CHIARO, false);
                t.setPadding(dp(20), dp(12), dp(20), dp(12));
                t.setBackground(premibile(0, 0));
                t.setOnClickListener(v -> cerca(x));
                idee.addView(t, PIENO, GIUSTO);
            }
            idee.setVisibility(r.isEmpty() ? View.GONE : View.VISIBLE);
        });
    }

    private void pillola(String s, boolean si, Runnable fai) {
        TextView t = tasto(this, s, fai);
        scelto(t, si);
        pillole.addView(t, lp(GIUSTO, GIUSTO, 0, 4, 0, 4, 0));
    }

    private void disegnaPillole() {
        pillole.removeAllViews();
        if (!canale.isEmpty() || !ricerca.isEmpty()) {
            if (!canale.isEmpty()) {
                pillola("←", false, this::onBackPressed);
                pillole.addView(testo(this, nome, 17, CHIARO, true), lp(GIUSTO, GIUSTO, 0, 6, 0, 8, 0));
                Voce v = new Voce();
                v.idCanale = canale;
                v.canale = nome;
                boolean si = Dati.seguito(canale);
                pillola(si ? T("Seguito ✓", "Following ✓") : T("Segui", "Follow"), !si, () -> {
                    Dati.segui(v);
                    disegnaPillole();
                });
            }
            pillola("Video", !shorts, () -> tipo(false));
            pillola("Shorts", shorts, () -> tipo(true));
        } else if (scheda == HOME) {
            String[] c = Dati.italiano
                    ? new String[]{"Per te", "", "Musica", "musica nuove uscite", "Gaming", "gameplay ita", "Motori", "auto e motori",
                    "Comicità", "video comici italiani", "Notizie", "notizie di oggi", "Sport", "sport highlights", "Scienza",
                    "scienza curiosità", "Tecnologia", "recensioni tecnologia", "Cucina", "ricette facili", "Animali", "animali divertenti"}
                    : new String[]{"For you", "", "Music", "new music releases", "Gaming", "gameplay", "Cars", "cars",
                    "Comedy", "comedy videos", "News", "news today", "Sports", "sport highlights", "Science", "science facts",
                    "Tech", "tech reviews", "Cooking", "easy recipes", "Animals", "funny animals"};
            for (int i = 0; i < c.length; i += 2) {
                String q = c[i + 1];
                pillola(c[i], q.equals(categoria), () -> {
                    categoria = q;
                    mostra();
                });
            }
        } else if (scheda == SEGUITI) {
            for (Voce v : Dati.canali) pillola(v.canale, false, () -> canale(v));
        }
        ((View) pillole.getParent()).setVisibility(pillole.getChildCount() == 0 ? View.GONE : View.VISIBLE);
        ((View) pillole.getParent()).scrollTo(0, 0);
    }

    private void tipo(boolean corti) {
        shorts = corti;
        mostra();
    }

    /** Mostra quello che dicono scheda, ricerca e canale. */
    private void mostra() {
        chiudiGuarda();
        boolean libera = ricerca.isEmpty() && canale.isEmpty();
        for (int i = 0; i < 5; i++) {
            int colore = i == scheda ? Dati.colore() : 0xffc8c8ce;
            String[] segni = {Icona.CASA, Icona.SHORTS, Icona.SEGUITI, Icona.DOPO, Icona.CRONOLOGIA};
            voci[i].setTextColor(colore);
            voci[i].setCompoundDrawablesWithIntrinsicBounds(null, new Icona(segni[i], colore, dp(24)), null, null);
        }
        if (libera) shorts = false;
        disegnaPillole();
        disponi();
        chiudiCorti();
        int g = ++giro;
        carica = false;
        pagina = null;
        schede.metti(Collections.emptyList());
        lista.scrollToPosition(0);
        scrivi("");
        attesa.setVisibility(View.GONE);
        schede.alte = shorts;
        boolean sh = shorts;
        if (!canale.isEmpty()) {
            String c = canale;
            chiedi(g, () -> YouTube.canale(c, sh));
        } else if (!ricerca.isEmpty()) {
            String r = ricerca;
            chiedi(g, () -> YouTube.cerca(r, sh));
        } else if (scheda == HOME) {
            String q = !categoria.isEmpty() ? categoria : Dati.testo("ultima", T("video divertenti italiano", "funny videos"));
            boolean suoi = categoria.isEmpty() && YouTube.collegato();
            chiedi(g, () -> {
                YouTube.Pagina p = suoi ? YouTube.home() : null;
                return p == null || p.voci.isEmpty() ? YouTube.cerca(q, false) : p;
            });
        } else if (scheda == SHORTS) {
            corti.setVisibility(View.VISIBLE);
            dalFeed = true;
            carica = true;
            attesaCorti(true);
            Fuori.fai(() -> YouTube.shorts(""), (p, e) -> {
                if (g != giro) return;
                carica = false;
                attesaCorti(false);
                if (p == null || p.voci.isEmpty()) {
                    corti.setVisibility(View.GONE);
                    guasto(e);
                    return;
                }
                pagina = p;
                corti.apri(p.voci, 0);
            });
        } else if (scheda == SEGUITI) {
            if (Dati.canali.isEmpty() && !YouTube.collegato()) {
                scrivi(T("Non segui ancora nessun canale: apri un video e premi «Segui», oppure collega il tuo account dalle Impostazioni.",
                        "You're not following any channel yet: open a video and tap “Follow”, or connect your account in Settings."));
            } else {
                chiedi(g, this::seguiti);
            }
        } else {
            List<Voce> v = scheda == DOPO ? Dati.dopo : Dati.cronologia;
            schede.metti(v);
            if (v.isEmpty()) scrivi(scheda == DOPO
                    ? T("Tocca ⋮ su un video e scegli «Guarda dopo»: lo ritrovi qui.", "Tap ⋮ on a video and choose “Watch later”: you'll find it here.")
                    : T("Qui trovi i video che guardi, e riprendi da dove eri rimasto.", "Videos you watch show up here, and resume where you left off."));
        }
    }

    private void attesaCorti(boolean si) {
        corti.setVisibility(si ? View.GONE : View.VISIBLE);
        attesa.setVisibility(si ? View.VISIBLE : View.GONE);
    }

    /** Le iscrizioni dell'account e poi i canali seguiti qui, un po' per uno. */
    private YouTube.Pagina seguiti() throws Exception {
        YouTube.Pagina r = YouTube.collegato() ? YouTube.iscrizioni() : new YouTube.Pagina();
        List<Voce> suoi = new ArrayList<>(Dati.canali);
        List<YouTube.Pagina> p = java.util.Collections.synchronizedList(new ArrayList<>());
        java.util.concurrent.ExecutorService ex = java.util.concurrent.Executors.newFixedThreadPool(5);
        List<java.util.concurrent.Future<YouTube.Pagina>> f = new ArrayList<>();
        for (Voce c : suoi.subList(0, Math.min(30, suoi.size()))) f.add(ex.submit(() -> YouTube.canale(c.idCanale, false)));
        ex.shutdown();
        Exception male = null;
        for (java.util.concurrent.Future<YouTube.Pagina> x : f) {
            try {
                p.add(x.get());
            } catch (java.util.concurrent.ExecutionException e) {
                male = e;
            }
        }
        for (int i = 0; i < 6; i++) {
            for (YouTube.Pagina x : p) if (i < x.voci.size() && Dati.trova(r.voci, x.voci.get(i).id) == null) r.voci.add(x.voci.get(i));
        }
        if (r.voci.isEmpty() && male != null) throw male;
        return r;
    }

    private void chiedi(int g, Callable<YouTube.Pagina> cosa) {
        carica = true;
        attesa.setVisibility(View.VISIBLE);
        Fuori.fai(cosa, (p, e) -> {
            if (g != giro) return;
            carica = false;
            attesa.setVisibility(View.GONE);
            if (p == null) {
                guasto(e);
                return;
            }
            pagina = p;
            if (!canale.isEmpty() && !p.nome.isEmpty() && !p.nome.equals(nome)) {
                nome = p.nome;
                disegnaPillole();
            }
            schede.metti(p.voci);
            if (p.voci.isEmpty()) scrivi(T("Nessun risultato.", "No results."));
            else if (p.voci.size() < 8) altri();
        });
    }

    private void guasto(Throwable e) {
        scrivi(T("Non riesco a caricare. Tocca per riprovare.", "Can't load. Tap to retry.")
                + (e == null || e.getMessage() == null ? "" : "\n\n" + e.getMessage()));
        stato.setOnClickListener(v -> mostra());
    }

    private void scrivi(String s) {
        stato.setText(s);
        stato.setVisibility(s.isEmpty() ? View.GONE : View.VISIBLE);
        stato.setOnClickListener(null);
        stato.setClickable(false);
    }

    @Override
    public void altri() {
        if (carica || pagina == null || pagina.dopo.isEmpty()) return;
        carica = true;
        int g = giro;
        YouTube.Pagina prima = pagina;
        boolean sh = shorts || prima.dove.equals("reel");
        Fuori.fai(() -> YouTube.altri(prima, sh), (p, e) -> {
            if (g != giro) return;
            carica = false;
            if (p == null) return;
            for (Voce v : p.voci) {
                if (v.canale.isEmpty() && !canale.isEmpty()) {
                    v.canale = nome;
                    v.idCanale = canale;
                }
            }
            pagina = p;
            if (!prima.dove.equals("reel")) schede.aggiungi(p.voci);
            if (corti.aperti) corti.aggiungi(p.voci);
        });
    }

    // --- video ------------------------------------------------------------------
    @Override
    public void apri(List<Voce> v, int riga) {
        chiudiTastiera();
        Voce x = v.get(riga);
        if (x.shorts) {
            chiudiGuarda();
            dalFeed = false;
            List<Voce> soli = new ArrayList<>();
            int da = 0;
            for (int i = 0; i < v.size(); i++) {
                if (i == riga) da = soli.size();
                if (v.get(i).shorts) soli.add(v.get(i));
            }
            corti.setVisibility(View.VISIBLE);
            corti.apri(soli, da);
        } else {
            guarda(x);
        }
    }

    private void guarda(Voce x) {
        lettore.segna();
        if (corti.aperti) corti.ferma();
        Voce v = Voce.da(x.json());
        guarda.setVisibility(View.VISIBLE);
        errore.setVisibility(View.GONE);
        schermo.setPlayer(lettore.player);
        lettore.apri(v);
        titolo.setText(v.titolo);
        dettagli.setText(v.info);
        descrizione.setText("");
        prossimi.metti(Collections.emptyList());
        pulsanti();
        foglio(0);
        schermo.hideController();
        verso.enable();
        Fuori.fai(() -> {
            org.json.JSONObject d = YouTube.video(v.id);
            if (YouTube.collegato()) Dati.PIACE.putIfAbsent(v.id, YouTube.piace(d));
            return YouTube.pagina(d, "next", false);
        }, (p, e) -> {
            if (lettore.voce == v) pulsanti();
            if (p != null && lettore.voce == v) prossimi.metti(p.voci);
        });
    }

    private void foglio(int n) {
        for (int i = 0; i < 3; i++) {
            scelto(fogli[i], i == n);
            pagine[i].setVisibility(i == n ? View.VISIBLE : View.GONE);
        }
        if (n == 1 && lettore.voce != null) commenti.mostra(lettore.voce.id);
    }

    private void pulsanti() {
        Voce v = lettore.voce;
        if (v == null) return;
        nomeCanale.setText(v.canale);
        nomeCanale.setVisibility(v.canale.isEmpty() ? View.GONE : View.VISIBLE);
        boolean si = Dati.seguito(v.idCanale);
        segui.setText(si ? T("Seguito ✓", "Following ✓") : T("Segui", "Follow"));
        scelto(segui, !si);
        segui.setVisibility(v.idCanale.isEmpty() ? View.GONE : View.VISIBLE);
        tastoDopo.setText(Dati.trova(Dati.dopo, v.id) != null ? T("Salvato ✓", "Saved ✓") : T("Guarda dopo", "Watch later"));
        tastoPiace.setText(Boolean.TRUE.equals(Dati.PIACE.get(v.id)) ? T("Mi piace ✓", "Liked ✓") : T("Mi piace", "Like"));
        tastoLingua.setVisibility(lettore.lingue.size() > 1 ? View.VISIBLE : View.GONE);
        tastoLingua.setText(T("Lingua: ", "Language: ") + Scelte.lingua(lettore));
        tastoQualita.setText(T("Qualità: ", "Quality: ") + Impostazioni.nomeQualita("" + Dati.qualita(this, false)));
    }

    @Override
    public void lingue() {
        if (!corti.aperti) pulsanti();
    }

    @Override
    public void regola() {
        Scelte.tutte(this, lettore, () -> { });
    }

    /** Mette o toglie il «Mi piace»: succede solo toccando il pulsante. */
    @Override
    public void piace(Voce v) {
        if (v == null) return;
        if (!YouTube.collegato()) {
            new AlertDialog.Builder(this).setMessage(T("Per mettere «Mi piace» collega il tuo account YouTube.", "Connect your YouTube account to like videos."))
                    .setPositiveButton(T("Collega", "Connect"), (d, w) -> startActivityForResult(new Intent(this, Accesso.class), 3))
                    .setNegativeButton(T("Annulla", "Cancel"), null).show();
            return;
        }
        if (!inCorso.add(v.id)) return;
        boolean si = !Boolean.TRUE.equals(Dati.PIACE.get(v.id));
        Dati.PIACE.put(v.id, si);
        disegnaPiace(v);
        Fuori.fai(() -> {
            YouTube.mettiPiace(v.id, si);
            return true;
        }, (r, e) -> {
            inCorso.remove(v.id);
            if (e == null) return;
            Dati.PIACE.put(v.id, !si);
            if (isDestroyed()) return;
            disegnaPiace(v);
            boolean perso = e instanceof YouTube.Rifiuto && ((YouTube.Rifiuto) e).codice == 401;
            Toast.makeText(this, perso ? T("L'accesso è scaduto: collega di nuovo l'account dalle Impostazioni.",
                    "Your sign-in has expired: connect your account again in Settings.")
                    : T("Non riesco a salvare il «Mi piace».", "Couldn't save your like."), Toast.LENGTH_LONG).show();
        });
    }

    private void disegnaPiace(Voce v) {
        if (v.shorts) corti.trovato(v);
        else pulsanti();
    }

    /** Se il video piace già all'account. */
    private void leggiPiace(Voce v) {
        if (!YouTube.collegato() || Dati.PIACE.containsKey(v.id)) return;
        Fuori.fai(() -> YouTube.piace(YouTube.video(v.id)), (si, e) -> {
            if (si == null || isDestroyed()) return;
            Dati.PIACE.putIfAbsent(v.id, si);
            disegnaPiace(v);
        });
    }

    @Override
    public void trovato(Voce v, StreamInfo i) {
        if (v.shorts) {
            corti.trovato(v);
            leggiPiace(v);
            return;
        }
        NumberFormat n = NumberFormat.getInstance(Dati.italiano ? Locale.ITALY : Locale.US);
        List<String> d = new ArrayList<>();
        if (i.getViewCount() >= 0) {
            d.add(n.format(i.getViewCount()) + (i.getStreamType() == StreamType.LIVE_STREAM ? T(" spettatori", " watching") : T(" visualizzazioni", " views")));
        }
        if (i.getTextualUploadDate() != null) d.add(data(i.getTextualUploadDate()));
        if (i.getLikeCount() >= 0) d.add(n.format(i.getLikeCount()) + T(" mi piace", " likes"));
        titolo.setText(v.titolo);
        dettagli.setText(String.join(" · ", d));
        pulsanti();
        Description t = i.getDescription();
        String s = t == null ? "" : t.content();
        if (t != null && t.type() == Description.Type.HTML) descrizione.setText(Html.fromHtml(s, Html.FROM_HTML_MODE_COMPACT));
        else descrizione.setText(s);
        if (s.isEmpty()) descrizione.setText(T("Nessuna descrizione.", "No description."));
        descrizione.setMovementMethod(LinkMovementMethod.getInstance());
    }

    private static String data(String s) {
        try {
            return java.time.OffsetDateTime.parse(s).format(java.time.format.DateTimeFormatter.ofPattern("d MMM yyyy",
                    Dati.italiano ? Locale.ITALY : Locale.US));
        } catch (java.time.DateTimeException e) {
            return s.length() > 10 && s.charAt(4) == '-' ? s.substring(0, 10) : s;
        }
    }

    @Override
    public void finito() {
        if (guarda.getVisibility() != View.VISIBLE || !Dati.si("successivo", true) || prossimi.voci.isEmpty()
                || foglio.getVisibility() == View.VISIBLE || pagine[1].getVisibility() == View.VISIBLE) return;
        Voce v = prossimi.voci.get(0), ora = lettore.voce;
        Toast.makeText(this, T("Tra poco: ", "Up next: ") + v.titolo, Toast.LENGTH_SHORT).show();
        Fuori.SCHERMO.postDelayed(() -> {
            if (lettore.voce == ora && lettore.player.getPlaybackState() == Player.STATE_ENDED && !isDestroyed()) guarda(v);
        }, 4000);
    }

    @Override
    public void errore(String s) {
        String t = T("Il video non si apre. Tocca per riprovare.", "The video won't open. Tap to retry.") + (s == null ? "" : "\n\n" + s);
        if (corti.aperti) {
            corti.errore(t);
            return;
        }
        errore.setText(t);
        errore.setVisibility(View.VISIBLE);
    }

    private void chiudiGuarda() {
        if (guarda.getVisibility() != View.VISIBLE) return;
        lettore.ferma();
        schermo.setPlayer(null);
        guarda.setVisibility(View.GONE);
        verso.disable();
        pieno = bloccato = false;
        schermo.setFullscreenButtonState(false);
        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED);
        disponi();
        schede.notifyDataSetChanged();
    }

    private void chiudiCorti() {
        foglio.setVisibility(View.GONE);
        if (corti.aperti) {
            corti.ferma();
            lettore.ferma();
        }
        corti.setVisibility(View.GONE);
    }

    // --- azioni -------------------------------------------------------------------
    @Override
    public void menu(View da, Voce v) {
        PopupMenu m = new PopupMenu(this, da, Gravity.END);
        m.getMenu().add(0, 1, 0, Dati.trova(Dati.dopo, v.id) != null ? T("Togli da Guarda dopo", "Remove from Watch later") : T("Guarda dopo", "Watch later"));
        if (!v.idCanale.isEmpty()) m.getMenu().add(0, 2, 0, T("Vai al canale", "Go to channel"));
        m.getMenu().add(0, 3, 0, T("Condividi", "Share"));
        if (Dati.trova(Dati.cronologia, v.id) != null) m.getMenu().add(0, 4, 0, T("Togli dalla cronologia", "Remove from history"));
        m.setOnMenuItemClickListener(i -> {
            switch (i.getItemId()) {
                case 1: Dati.cambiaDopo(v); break;
                case 2: canale(v); return true;
                case 3: condividi(v); return true;
                default:
                    Dati.cronologia.removeIf(x -> x.id.equals(v.id));
                    Dati.salva("cronologia", Dati.cronologia);
            }
            if (ricerca.isEmpty() && canale.isEmpty() && scheda >= DOPO && guarda.getVisibility() != View.VISIBLE) mostra();
            return true;
        });
        m.show();
    }

    @Override
    public void canale(Voce v) {
        if (v == null || v.idCanale.isEmpty()) return;
        canale = v.idCanale;
        nome = v.canale;
        ricerca = "";
        shorts = false;
        campo.setText("");
        mostra();
    }

    @Override
    public void commenti(Voce v) {
        foglio.setVisibility(View.VISIBLE);
        commentiCorti.mostra(v.id);
    }

    @Override
    public void condividi(Voce v) {
        if (v == null) return;
        startActivity(Intent.createChooser(new Intent(Intent.ACTION_SEND).setType("text/plain")
                .putExtra(Intent.EXTRA_TEXT, v.link()), null));
    }

    private boolean apriLink(String s) {
        Matcher m = LINK.matcher(s);
        if (!m.find()) return false;
        Voce v = new Voce();
        v.id = m.group(2);
        v.shorts = "shorts/".equals(m.group(1));
        if (v.shorts) {
            shorts = false;
            apri(Collections.singletonList(v), 0);
        } else {
            guarda(v);
        }
        return true;
    }

    private boolean daFuori(Intent i) {
        String s = i == null ? null : Intent.ACTION_SEND.equals(i.getAction()) ? i.getStringExtra(Intent.EXTRA_TEXT) : i.getDataString();
        if (s == null) return false;
        if (giro == 0) vai(HOME);
        return apriLink(s);
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        daFuori(i);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (idee.getVisibility() == View.VISIBLE) {
            chiudiTastiera();
        } else if (foglio.getVisibility() == View.VISIBLE) {
            foglio.setVisibility(View.GONE);
        } else if (pieno) {
            schermoIntero(false);
        } else if (guarda.getVisibility() == View.VISIBLE) {
            chiudiGuarda();
        } else if (corti.aperti && !dalFeed) {
            chiudiCorti();
        } else if (!ricerca.isEmpty() || !canale.isEmpty()) {
            ricerca = canale = "";
            campo.setText("");
            mostra();
        } else if (scheda != HOME) {
            vai(HOME);
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onActivityResult(int r, int esito, Intent i) {
        if (r == 2 && !aspetto.equals(Dati.testo("colore", "Blu") + Dati.italiano)) {
            recreate();
            return;
        }
        commenti.account();
        commentiCorti.account();
        lettore.regola(corti.aperti);
        if (!parlata.equals(Dati.testo("audio", ""))) lettore.nuovaPreferita();
        parlata = Dati.testo("audio", "");
        if (!accesso.equals(YouTube.cookie)) {
            Dati.PIACE.clear();
            if (lettore.voce != null) leggiPiace(lettore.voce);
        }
        pulsanti();
        // Dopo aver collegato o scollegato l'account gli elenchi cambiano.
        if (!accesso.equals(YouTube.cookie) && guarda.getVisibility() != View.VISIBLE) mostra();
        accesso = YouTube.cookie;
    }

    private String accesso = "";

    // --- riquadro sopra le altre app -------------------------------------------------
    private PictureInPictureParams parametri() {
        PictureInPictureParams.Builder b = new PictureInPictureParams.Builder();
        int l = lettore.player.getVideoSize().width, a = lettore.player.getVideoSize().height;
        float r = a > 0 ? l / (float) a : 1.78f;
        if (r > 0.42f && r < 2.39f && a > 0) b.setAspectRatio(new Rational(l, a));
        else b.setAspectRatio(new Rational(16, 9));
        if (Build.VERSION.SDK_INT >= 31) b.setAutoEnterEnabled(puoRiquadro());
        return b.build();
    }

    private boolean puoRiquadro() {
        return guarda.getVisibility() == View.VISIBLE && lettore.player.isPlaying() && Dati.si("riquadro", true)
                && getPackageManager().hasSystemFeature("android.software.picture_in_picture");
    }

    private void riquadro() {
        if (getPackageManager().hasSystemFeature("android.software.picture_in_picture")) setPictureInPictureParams(parametri());
    }

    @Override
    protected void onUserLeaveHint() {
        if (Build.VERSION.SDK_INT < 31 && puoRiquadro()) enterPictureInPictureMode(parametri());
    }

    @Override
    public void onPictureInPictureModeChanged(boolean si, Configuration c) {
        super.onPictureInPictureModeChanged(si, c);
        inPip = si;
        schermo.setUseController(!si);
        disponi();
    }

    @Override
    protected void onStart() {
        super.onStart();
        accesso = YouTube.cookie;
        Fuori.SCHERMO.postDelayed(segna, 5000);
    }

    @Override
    protected void onStop() {
        super.onStop();
        lettore.segna();
        lettore.player.pause();
        Fuori.SCHERMO.removeCallbacks(segna);
    }

    @Override
    protected void onDestroy() {
        verso.disable();
        lettore.voce = null;
        lettore.player.release();
        super.onDestroy();
    }
}
