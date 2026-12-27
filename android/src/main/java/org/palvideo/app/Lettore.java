package org.palvideo.app;

import android.content.Context;
import android.net.Uri;

import androidx.annotation.OptIn;
import androidx.media3.common.AudioAttributes;
import androidx.media3.common.C;
import androidx.media3.common.MediaItem;
import androidx.media3.common.MimeTypes;
import androidx.media3.common.PlaybackException;
import androidx.media3.common.Player;
import androidx.media3.common.TrackSelectionParameters;
import androidx.media3.common.Tracks;
import androidx.media3.common.util.UnstableApi;
import androidx.media3.datasource.DefaultHttpDataSource;
import androidx.media3.exoplayer.DefaultLoadControl;
import androidx.media3.exoplayer.ExoPlayer;
import androidx.media3.exoplayer.hls.HlsManifest;
import androidx.media3.exoplayer.hls.playlist.HlsMultivariantPlaylist;
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory;
import androidx.media3.exoplayer.source.MediaSource;
import androidx.media3.exoplayer.source.MergingMediaSource;

import org.schabi.newpipe.extractor.NewPipe;
import org.schabi.newpipe.extractor.ServiceList;
import org.schabi.newpipe.extractor.localization.ContentCountry;
import org.schabi.newpipe.extractor.localization.Localization;
import org.schabi.newpipe.extractor.stream.AudioStream;
import org.schabi.newpipe.extractor.stream.AudioTrackType;
import org.schabi.newpipe.extractor.stream.DeliveryMethod;
import org.schabi.newpipe.extractor.stream.StreamInfo;
import org.schabi.newpipe.extractor.stream.SubtitlesStream;
import org.schabi.newpipe.extractor.stream.VideoStream;

import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/** Trova gli indirizzi di un video e lo riproduce. Uno solo per video e Shorts. */
@OptIn(markerClass = UnstableApi.class)
final class Lettore implements Player.Listener {
    interface Ascolta {
        void trovato(Voce v, StreamInfo i);

        /** Si sa in che lingue c'è il video aperto. */
        void lingue();

        void finito();

        void errore(String testo);
    }

    private static final class Trovato {
        final StreamInfo info;
        final long quando = System.currentTimeMillis();

        Trovato(StreamInfo info) {
            this.info = info;
        }
    }

    private static final Map<String, Trovato> TROVATI = Collections.synchronizedMap(new LinkedHashMap<String, Trovato>() {
        @Override
        protected boolean removeEldestEntry(Map.Entry<String, Trovato> e) {
            return size() > 30;
        }
    });
    // ExoPlayer cambia nome a qualche lingua.
    private static final Map<String, String> NOMI = Map.of("ms-ind", "id", "hbs-hrv", "hr", "hbs-srp", "sr", "no-nob", "nb");
    private static final Map<String, String> SCELTE = new HashMap<>();     // la lingua scelta per un video solo
    /** Le lingue dell'audio, ognuna con true se è l'originale. */
    final Map<String, Boolean> lingue = new LinkedHashMap<>();
    final ExoPlayer player;
    Voce voce;
    private final Context c;
    private final Ascolta ascolta;
    private final DefaultMediaSourceFactory fonti;
    private boolean hls;
    private boolean diretti;    // l'HLS non è andato: si usano i file diretti
    private int riprove;

    Lettore(Context c, Ascolta ascolta) {
        this.c = c;
        this.ascolta = ascolta;
        fonti = new DefaultMediaSourceFactory(new DefaultHttpDataSource.Factory().setUserAgent(Rete.AGENTE)
                .setAllowCrossProtocolRedirects(true));
        player = new ExoPlayer.Builder(c, fonti)
                // Riparte presto e tiene pronti fino a 50 secondi.
                .setLoadControl(new DefaultLoadControl.Builder().setBufferDurationsMs(20000, 50000, 1000, 2500).build())
                .setAudioAttributes(new AudioAttributes.Builder().setUsage(C.USAGE_MEDIA)
                        .setContentType(C.AUDIO_CONTENT_TYPE_MOVIE).build(), true)
                .setHandleAudioBecomingNoisy(true).setWakeMode(C.WAKE_MODE_NETWORK)
                .setSeekBackIncrementMs(10000).setSeekForwardIncrementMs(10000).build();
        player.addListener(this);
    }

    /** Gli indirizzi del video; chiamare fuori dallo schermo. */
    static StreamInfo trova(String id) throws Exception {
        Trovato t = TROVATI.get(id);
        if (t != null && System.currentTimeMillis() - t.quando < 3600_000) return t.info;
        if (NewPipe.getDownloader() == null) NewPipe.init(new Rete());
        String url = "https://www.youtube.com/watch?v=" + id;
        StreamInfo i;
        NewPipe.setupLocalization(new Localization(YouTube.lingua), new ContentCountry(YouTube.paese));
        try {
            i = StreamInfo.getInfo(ServiceList.YouTube, url);
        } catch (Exception e) {
            NewPipe.setupLocalization(new Localization("en"), new ContentCountry(YouTube.paese));
            i = StreamInfo.getInfo(ServiceList.YouTube, url);
        }
        TROVATI.put(id, new Trovato(i));
        return i;
    }

    void apri(Voce v) {
        riprove = 0;
        diretti = false;
        voce = v;
        lingue.clear();
        player.stop();
        player.clearMediaItems();
        carica(v, 0);
    }

    private void carica(Voce v, long da) {
        Fuori.fai(() -> trova(v.id), (i, e) -> {
            if (voce != v) return;
            if (e != null) {
                ascolta.errore(e.getMessage());
                return;
            }
            v.titolo = i.getName();
            v.canale = i.getUploaderName();
            String u = i.getUploaderUrl() == null ? "" : i.getUploaderUrl();
            if (u.contains("/channel/")) v.idCanale = u.substring(u.indexOf("/channel/") + 9);
            Dati.ricorda(v);
            ascolta.trovato(v, i);
            Voce vista = Dati.trova(Dati.cronologia, v.id);
            long inizio = da;
            if (da == 0 && !v.shorts && vista != null && Dati.si("riprendi", true)
                    && vista.pos > 15000 && vista.pos < vista.dur - 20000) inizio = vista.pos;
            avvia(v, i, inizio);
        });
    }

    private void avvia(Voce v, StreamInfo i, long da) {
        MediaItem.Builder b = new MediaItem.Builder().setMediaId(v.id);
        SubtitlesStream s = v.shorts ? null : sottotitoli(i.getSubtitles());
        if (s != null) {
            b.setSubtitleConfigurations(Collections.singletonList(new MediaItem.SubtitleConfiguration.Builder(
                    Uri.parse(s.getContent().replaceAll("fmt=\\w+", "fmt=vtt"))).setMimeType(MimeTypes.TEXT_VTT)
                    .setLanguage(s.getLanguageTag())
                    .setSelectionFlags(Dati.si("sottotitoli", false) ? C.SELECTION_FLAG_DEFAULT : 0).build()));
        }
        regola(v.shorts);
        MediaSource m = null;
        lingue.clear();
        for (AudioStream a : i.getAudioStreams()) {
            if (a.getAudioLocale() != null) {
                lingue.merge(a.getAudioLocale().toLanguageTag(), a.getAudioTrackType() == AudioTrackType.ORIGINAL, Boolean::logicalOr);
            }
        }
        regolaLingua();
        hls = !diretti && i.getHlsUrl() != null && !i.getHlsUrl().isEmpty();
        if (hls) {
            m = fonti.createMediaSource(b.setUri(i.getHlsUrl()).setMimeType(MimeTypes.APPLICATION_M3U8).build());
        } else {
            VideoStream video = scegli(i.getVideoOnlyStreams(), Dati.qualita(c, v.shorts));
            AudioStream audio = null;
            for (AudioStream a : i.getAudioStreams()) {
                if (a.getAudioLocale() != null && !lingua().isEmpty() && !a.getAudioLocale().toLanguageTag().equals(lingua())) continue;
                if (a.getDeliveryMethod() == DeliveryMethod.PROGRESSIVE_HTTP && a.isUrl()
                        && (audio == null || a.getAverageBitrate() > audio.getAverageBitrate())) audio = a;
            }
            if (video != null && audio != null) {
                m = new MergingMediaSource(true, fonti.createMediaSource(b.setUri(video.getContent()).build()),
                        fonti.createMediaSource(MediaItem.fromUri(audio.getContent())));
            } else if (!i.getVideoStreams().isEmpty()) {
                m = fonti.createMediaSource(b.setUri(i.getVideoStreams().get(0).getContent()).build());
            }
        }
        if (m == null) {
            ascolta.errore(Dati.T("Questo video non ha un formato che so aprire.", "This video has no format I can open."));
            return;
        }
        player.setRepeatMode(v.shorts ? Player.REPEAT_MODE_ONE : Player.REPEAT_MODE_OFF);
        player.setPlaybackSpeed(v.shorts ? 1 : Float.parseFloat(Dati.testo("velocita", "1")));
        player.setMediaSource(m, da);
        player.prepare();
        player.play();
        ascolta.lingue();
    }

    /** La lingua scelta per questo video, poi la preferita, poi l'originale; "" se il video non lo dice. */
    String lingua() {
        for (String voluta : new String[]{voce == null ? null : SCELTE.get(voce.id), Dati.testo("audio", "")}) {
            if (voluta == null || voluta.isEmpty()) continue;
            String trovata = "";
            for (Map.Entry<String, Boolean> e : lingue.entrySet()) {
                // Può arrivare come «en» o «en-US»; se ci sono tutte e due vince l'originale.
                boolean uguale = e.getKey().equalsIgnoreCase(voluta) || e.getKey().split("-")[0].equalsIgnoreCase(voluta);
                if (uguale && (trovata.isEmpty() || e.getValue())) trovata = e.getKey();
            }
            if (!trovata.isEmpty()) return trovata;
        }
        for (Map.Entry<String, Boolean> e : lingue.entrySet()) if (e.getValue()) return e.getKey();
        return "";
    }

    void scegliLingua(String codice) {
        SCELTE.put(voce.id, codice);
        cambiaLingua();
    }

    /** Dalle Impostazioni: la nuova preferita vale anche dove se n'era scelta un'altra. */
    void nuovaPreferita() {
        SCELTE.clear();
        if (voce != null) cambiaLingua();
    }

    private void cambiaLingua() {
        if (lingue.size() < 2) return;
        if (hls) regolaLingua();
        else carica(voce, Math.max(1, player.getCurrentPosition()));
    }

    /** Senza una lingua indicata ExoPlayer sceglierebbe quella del telefono, anche se il video è doppiato. */
    private void regolaLingua() {
        String l = lingua();
        player.setTrackSelectionParameters(player.getTrackSelectionParameters().buildUpon()
                .setPreferredAudioLanguage(l.isEmpty() ? null : l).build());
    }

    @Override
    public void onTracksChanged(Tracks tutte) {
        if (voce == null || !hls || tutte.isEmpty()) return;
        Set<String> originali = new HashSet<>();
        if (player.getCurrentManifest() instanceof HlsManifest) {
            for (HlsMultivariantPlaylist.Rendition r : ((HlsManifest) player.getCurrentManifest()).multivariantPlaylist.audios) {
                if (String.valueOf(r.url).contains("acont%3Doriginal")) originali.add(r.format.language);
            }
        }
        Map<String, Boolean> nuove = new LinkedHashMap<>();
        for (Tracks.Group g : tutte.getGroups()) {
            for (int i = 0; g.getType() == C.TRACK_TYPE_AUDIO && i < g.length; i++) {
                String l = g.getTrackFormat(i).language;
                if (l != null) nuove.put(NOMI.getOrDefault(l, l), originali.contains(l));
            }
        }
        if (nuove.equals(lingue)) return;
        lingue.clear();
        lingue.putAll(nuove);
        regolaLingua();
        ascolta.lingue();
    }

    /** Applica qualità e fluidità scelte; vale subito anche per il video aperto. */
    void regola(boolean shorts) {
        int q = Dati.qualita(c, shorts);
        TrackSelectionParameters.Builder p = player.getTrackSelectionParameters().buildUpon()
                .setMaxVideoFrameRate(Dati.si("fps30", false) ? 30 : Integer.MAX_VALUE);
        if (q == 0) {
            p.clearVideoSizeConstraints().setViewportSizeToPhysicalDisplaySize(c, true);
        } else {
            // Conta il lato lungo: così vale per i video orizzontali e per quelli verticali.
            p.setMaxVideoSize(q * 16 / 9 + 8, q * 16 / 9 + 8).clearViewportSizeConstraints();
        }
        player.setTrackSelectionParameters(p.build());
    }

    private static VideoStream scegli(List<VideoStream> tutti, int limite) {
        VideoStream r = null;
        for (VideoStream v : tutti) {
            if (v.getDeliveryMethod() != DeliveryMethod.PROGRESSIVE_HTTP || !v.isUrl()
                    || String.valueOf(v.getCodec()).startsWith("av01")) continue;
            int a = Math.min(v.getHeight(), v.getWidth() > 0 ? v.getWidth() : v.getHeight());
            int m = r == null ? 0 : Math.min(r.getHeight(), r.getWidth() > 0 ? r.getWidth() : r.getHeight());
            if (a > (limite == 0 ? 720 : limite)) continue;
            if (r == null || a > m || a == m && v.getCodec().startsWith("avc")) r = v;
        }
        return r;
    }

    private static SubtitlesStream sottotitoli(List<SubtitlesStream> tutti) {
        String[] lingue = Dati.italiano ? new String[]{"it", "en"} : new String[]{"en", "it"};
        for (String l : lingue) {
            for (boolean auto : new boolean[]{false, true}) {
                for (SubtitlesStream s : tutti) {
                    if (s.isAutoGenerated() == auto && s.getLanguageTag().startsWith(l) && s.isUrl()) return s;
                }
            }
        }
        return null;
    }

    void segna() {
        if (voce != null && !voce.shorts && player.getDuration() > 0 && player.getPlaybackState() != Player.STATE_IDLE) {
            Dati.segna(voce.id, player.getCurrentPosition(), player.getDuration());
        }
    }

    void ferma() {
        segna();
        voce = null;
        player.stop();
        player.clearMediaItems();
    }

    @Override
    public void onPlaybackStateChanged(int stato) {
        if (stato == Player.STATE_ENDED && voce != null) {
            segna();
            ascolta.finito();
        }
    }

    @Override
    public void onPlayerError(PlaybackException e) {
        if (voce == null) return;
        if (riprove++ < 2) {
            // Indirizzo scaduto o rifiutato: se ne chiede un altro, poi si prova con i file diretti.
            long da = player.getCurrentPosition();
            TROVATI.remove(voce.id);
            diretti = riprove == 2;
            carica(voce, da);
        } else {
            ascolta.errore(e.getErrorCodeName());
        }
    }
}
