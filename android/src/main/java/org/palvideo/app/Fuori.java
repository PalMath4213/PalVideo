package org.palvideo.app;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.util.LruCache;
import android.widget.ImageView;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** I lavori fuori dallo schermo: rete e immagini. */
final class Fuori {
    interface Poi<X> {
        void fatto(X risultato, Throwable errore);
    }

    static final Handler SCHERMO = new Handler(Looper.getMainLooper());
    private static final ExecutorService LAVORI = Executors.newFixedThreadPool(6);
    private static final ExecutorService FOTO = Executors.newFixedThreadPool(4);
    private static final LruCache<String, Bitmap> MEMORIA =
            new LruCache<String, Bitmap>((int) Math.min(48 << 20, Runtime.getRuntime().maxMemory() / 6)) {
                @Override
                protected int sizeOf(String k, Bitmap b) {
                    return b.getByteCount();
                }
            };

    static <X> void fai(Callable<X> lavoro, Poi<X> poi) {
        LAVORI.execute(() -> {
            X x = null;
            Throwable errore = null;
            try {
                x = lavoro.call();
            } catch (Throwable e) {
                errore = e;
                Log.w("PalVideo", e);
            }
            X r = x;
            Throwable t = errore;
            SCHERMO.post(() -> poi.fatto(r, t));
        });
    }

    /** Mette nell'immagine la prima di queste foto che esiste. */
    static void foto(ImageView dove, int larga, String... url) {
        String prima = "";
        for (String u : url) if (prima.isEmpty()) prima = u;
        String chiave = prima;
        dove.setTag(chiave);
        Bitmap b = MEMORIA.get(chiave);
        dove.setImageBitmap(b);
        if (b != null || chiave.isEmpty()) return;
        File cartella = dove.getContext().getCacheDir();
        FOTO.execute(() -> {
            if (dove.getTag() != chiave) return;     // la scheda è già passata a un altro video
            for (String u : url) {
                Bitmap n = u.isEmpty() ? null : prendi(cartella, u, larga);
                if (n == null) continue;
                MEMORIA.put(chiave, n);
                SCHERMO.post(() -> {
                    if (dove.getTag() == chiave) dove.setImageBitmap(n);
                });
                return;
            }
        });
    }

    private static Bitmap prendi(File cartella, String url, int larga) {
        File f = new File(cartella, "foto-" + Integer.toHexString(url.hashCode()) + "-" + url.length());
        try {
            byte[] b;
            if (f.exists()) {
                b = Files.readAllBytes(f.toPath());
            } else {
                b = Rete.scarica(url);
                try (FileOutputStream o = new FileOutputStream(f)) {
                    o.write(b);
                }
            }
            BitmapFactory.Options o = new BitmapFactory.Options();
            o.inJustDecodeBounds = true;
            BitmapFactory.decodeByteArray(b, 0, b.length, o);
            o.inSampleSize = Math.max(1, Integer.highestOneBit(Math.max(1, o.outWidth / Math.max(1, larga))));
            o.inJustDecodeBounds = false;
            o.inPreferredConfig = Bitmap.Config.RGB_565;
            return BitmapFactory.decodeByteArray(b, 0, b.length, o);
        } catch (IOException e) {
            return null;
        }
    }

    /** Tiene le miniature degli ultimi giorni, al massimo una quarantina di MB. */
    static void pulisci(Context c) {
        LAVORI.execute(() -> {
            File[] f = c.getCacheDir().listFiles((d, n) -> n.startsWith("foto-"));
            if (f == null) return;
            java.util.Arrays.sort(f, (a, b) -> Long.compare(b.lastModified(), a.lastModified()));
            long tutto = 0;
            for (File x : f) if ((tutto += x.length()) > 40 << 20) x.delete();
        });
    }
}
