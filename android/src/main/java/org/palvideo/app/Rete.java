package org.palvideo.app;

import org.schabi.newpipe.extractor.downloader.Downloader;
import org.schabi.newpipe.extractor.downloader.Request;
import org.schabi.newpipe.extractor.downloader.Response;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;

/** Le richieste di rete, anche per la libreria che trova gli indirizzi dei video. */
final class Rete extends Downloader {
    static final String AGENTE = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0";

    static HttpURLConnection apri(String url, String metodo) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setConnectTimeout(15000);
        c.setReadTimeout(20000);
        c.setRequestMethod(metodo);
        c.setRequestProperty("User-Agent", AGENTE);
        return c;
    }

    static byte[] leggi(InputStream da) throws IOException {
        if (da == null) return new byte[0];
        try (InputStream i = da) {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] b = new byte[16384];
            for (int n; (n = i.read(b)) > 0; ) o.write(b, 0, n);
            return o.toByteArray();
        }
    }

    static byte[] scarica(String url) throws IOException {
        HttpURLConnection c = apri(url, "GET");
        if (c.getResponseCode() != 200) {
            c.disconnect();
            throw new IOException("errore " + c.getResponseCode());
        }
        return leggi(c.getInputStream());
    }

    @Override
    public Response execute(Request r) throws IOException {
        HttpURLConnection c = apri(r.url(), r.httpMethod());
        for (Map.Entry<String, List<String>> e : r.headers().entrySet()) {
            if (!e.getValue().isEmpty()) c.setRequestProperty(e.getKey(), String.join("; ", e.getValue()));
        }
        if (r.dataToSend() != null) {
            c.setDoOutput(true);
            c.setFixedLengthStreamingMode(r.dataToSend().length);
            c.getOutputStream().write(r.dataToSend());
        }
        int codice = c.getResponseCode();
        byte[] corpo = leggi(codice >= 400 ? c.getErrorStream() : c.getInputStream());
        return new Response(codice, c.getResponseMessage(), c.getHeaderFields(), new String(corpo, StandardCharsets.UTF_8),
                c.getURL().toString());
    }
}
