package org.palvideo.app;

import org.json.JSONException;
import org.json.JSONObject;

/** Un video o uno Short, come compare negli elenchi. */
final class Voce {
    String id = "", titolo = "", canale = "", idCanale = "", info = "", durata = "", foto = "";
    boolean shorts;
    long pos, dur;      // fin dove è stato visto, in millesimi

    JSONObject json() {
        try {
            return new JSONObject().put("id", id).put("titolo", titolo).put("canale", canale).put("idCanale", idCanale)
                    .put("info", info).put("durata", durata).put("foto", foto).put("shorts", shorts)
                    .put("pos", pos).put("dur", dur);
        } catch (JSONException e) {
            throw new IllegalStateException(e);
        }
    }

    static Voce da(JSONObject o) {
        Voce v = new Voce();
        v.id = o.optString("id");
        v.titolo = o.optString("titolo");
        v.canale = o.optString("canale");
        v.idCanale = o.optString("idCanale");
        v.info = o.optString("info");
        v.durata = o.optString("durata");
        v.foto = o.optString("foto");
        v.shorts = o.optBoolean("shorts");
        v.pos = o.optLong("pos");
        v.dur = o.optLong("dur");
        return v;
    }

    String link() {
        return "https://youtu.be/" + id;
    }
}
