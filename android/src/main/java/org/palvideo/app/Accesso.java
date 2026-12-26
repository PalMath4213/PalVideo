package org.palvideo.app;

import static org.palvideo.app.Dati.T;
import static org.palvideo.app.Stile.*;

import android.app.Activity;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.CookieManager;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;
import android.widget.TextView;

/** L'accesso a YouTube nella pagina vera di Google: PalVideo non vede la password, tiene solo i cookie di YouTube. */
public final class Accesso extends Activity {
    private WebView web;
    private TextView dove;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        Dati.apri(this);
        misura(this);
        dove = testo(this, "accounts.google.com", 14, TENUE, false);
        dove.setSingleLine();
        LinearLayout sopra = pila(this, false);
        sopra.addView(icona(this, Icona.CHIUDI, T("Chiudi", "Close"), this::finish), new LinearLayout.LayoutParams(dp(48), dp(48)));
        sopra.addView(dove, lp(0, GIUSTO, 1, 6, 0, 12, 0));
        web = new WebView(this);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return !"https".equals(r.getUrl().getScheme());     // niente collegamenti ad altre app
            }

            @Override
            public void onPageStarted(WebView v, String url, android.graphics.Bitmap f) {
                dove.setText(Uri.parse(url).getHost());
            }

            @Override
            public void onPageFinished(WebView v, String url) {
                String host = Uri.parse(url).getHost();
                if (host == null || !host.endsWith("youtube.com") || host.startsWith("accounts.")) return;
                CookieManager.getInstance().flush();
                Dati.leggiAccesso();
                if (YouTube.collegato()) {
                    setResult(RESULT_OK);
                    finish();
                }
            }
        });
        LinearLayout tutto = pila(this, true);
        tutto.setBackgroundColor(BARRA);
        tutto.addView(sopra, lp(PIENO, GIUSTO, 0, 4, 2, 4, 2));
        tutto.addView(web, lp(PIENO, 0, 1, 0, 0, 0, 0));
        Principale.margini(tutto);
        setContentView(tutto);
        web.loadUrl("https://accounts.google.com/ServiceLogin?service=youtube&hl=" + YouTube.lingua
                + "&continue=https%3A%2F%2Fwww.youtube.com%2Fsignin%3Faction_handle_signin%3Dtrue%26app%3Ddesktop%26next%3D%252F");
    }

    static void esci(Runnable poi) {
        android.webkit.WebStorage.getInstance().deleteAllData();
        CookieManager.getInstance().removeAllCookies(x -> {
            CookieManager.getInstance().flush();
            Dati.leggiAccesso();
            poi.run();
        });
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override
    protected void onDestroy() {
        web.destroy();
        super.onDestroy();
    }
}
