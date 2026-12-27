-- La barra dei comandi di PalVideo, disegnata sopra il video.
local BLU, BIANCO = mp.get_opt("palvideo-colore") or "F8B48A", "FFFFFF"      -- colori in ordine BGR
local capitoli = {}
local VIRGOLA = mp.get_opt("palvideo-virgola") == "no" and "." or ","
local tela = mp.create_osd_overlay("ass-events")
local p = {}                                 -- proprietà osservate
local mx, my, dentro = -1, -1, false
local visibile, trascina, meta = false, nil, nil
local zone = {}
local ultimo_salto = 0

local function ora(t)
    t = math.max(0, math.floor(t or 0))
    local h, m, s = math.floor(t / 3600), math.floor(t / 60) % 60, t % 60
    return h > 0 and string.format("%d:%02d:%02d", h, m, s) or string.format("%d:%02d", m, s)
end

local function misure()
    local d = p["osd-dimensions"] or {}
    local w, h = d.w or 0, d.h or 0
    return w, h, math.max(1, math.min(1.8, h / 800))
end

local function limita(v) return math.max(0, math.min(1, v)) end

local function disegna()
    local w, h, k = misure()
    if not visibile or w < 50 or not p.duration and not p["time-pos"] then
        zone = {}
        tela:remove()
        return
    end
    local r = {}
    local function forma(x, y, colore, alfa, percorso, extra)
        r[#r + 1] = string.format("{\\an7\\pos(%.1f,%.1f)\\bord0\\shad0\\1c&H%s&\\1a&H%02X&%s\\p1}%s{\\p0}",
                                  x, y, colore, alfa, extra or "", percorso)
    end
    local function rett(x, y, l, a, colore, alfa, extra)
        if l > 0 then
            forma(x, y, colore, alfa, string.format("m 0 0 l %.1f 0 %.1f %.1f 0 %.1f", l, l, a, a), extra)
        end
    end
    local function cerchio(x, y, g, colore)
        local c = g * 0.5523
        forma(x, y, colore, 0, string.format(
            "m %.2f 0 b %.2f %.2f %.2f %.2f 0 %.2f b %.2f %.2f %.2f %.2f %.2f 0 " ..
            "b %.2f %.2f %.2f %.2f 0 %.2f b %.2f %.2f %.2f %.2f %.2f 0",
            g, g, c, c, g, g, -c, g, -g, c, -g, -g, -c, -c, -g, -g, c, -g, g, -c, g))
    end
    local function scritta(x, y, an, px, testo, alfa)
        testo = testo:gsub("\\", "\\\226\129\160"):gsub("{", "\\{"):gsub("\n", " ")
        r[#r + 1] = string.format("{\\an%d\\pos(%.1f,%.1f)\\fs%.1f\\bord0\\shad0\\1c&HFFFFFF&\\1a&H%02X&\\q2}%s",
                                  an, x, y, px * k, alfa or 0, testo)
    end

    -- Sfumatura scura sotto i comandi.
    local alta, passi = 110 * k, 22
    for i = 0, passi - 1 do
        rett(0, h - alta + i * alta / passi, w, alta / passi + 0.5, "000000",
             math.floor(255 - 185 * ((i + 1) / passi) ^ 1.4))
    end
    if p.fullscreen then
        for i = 0, passi - 1 do
            rett(0, i * 80 * k / passi, w, 80 * k / passi + 0.5, "000000",
                 math.floor(255 - 160 * (1 - i / passi) ^ 1.4))
        end
        scritta(20 * k, 18 * k, 7, 22, p["media-title"] or "")
    end

    -- Linea del tempo.
    local margine, yl = 18 * k, h - 52 * k
    local lungo = w - 2 * margine
    local dur, pos = p.duration or 0, p["time-pos"] or 0
    zone = {tempo = {margine - 6 * k, yl - 12 * k, w - margine + 6 * k, yl + 10 * k}}
    local function sopra(z) return z and dentro and mx >= z[1] and mx <= z[3] and my >= z[2] and my <= z[4] end
    local attiva = trascina == "tempo" or (not trascina and sopra(zone.tempo))
    local spesso = (attiva and 6 or 4) * k
    local quota = dur > 0 and limita(((trascina == "tempo" and meta) or pos) / dur) or 0
    rett(margine, yl - spesso / 2, lungo, spesso, BIANCO, 0xB4)
    if dur > 0 then
        local fino = limita((p["demuxer-cache-time"] or 0) / dur)
        rett(margine, yl - spesso / 2, lungo * fino, spesso, BIANCO, 0x8C)
        rett(margine, yl - spesso / 2, lungo * quota, spesso, BLU, 0)
        for _, c in ipairs(capitoli) do
            if c[1] > 1 and c[1] < dur then rett(margine + lungo * c[1] / dur - 1.2 * k, yl - spesso / 2, 2.4 * k, spesso, "000000", 0) end
        end
        cerchio(margine + lungo * quota, yl, (attiva and 8 or 6) * k, BLU)
    end
    if attiva and dur > 0 then
        local f = limita((mx - margine) / lungo)
        local testo = ora(f * dur)
        local lettere = #testo
        for i = #capitoli, 1, -1 do
            if capitoli[i][1] <= f * dur then
                testo = testo .. "  " .. capitoli[i][2]
                lettere = lettere + 2 + select(2, capitoli[i][2]:gsub("[^\128-\191]", ""))
                break
            end
        end
        local mezzo = math.min(lungo / 2, (lettere * 4.7 + 12) * k)
        local x = math.max(margine + mezzo, math.min(w - margine - mezzo, margine + f * lungo))
        rett(x - mezzo, yl - 41 * k, 2 * mezzo, 25 * k, "1A1717", 0x20)
        scritta(x, yl - 28.5 * k, 5, 17, testo)
    end

    -- Pulsanti: ognuno ha una zona cliccabile larga e si schiarisce col mouse.
    local yb = h - 23 * k
    local function tasto(nome, x, largo)
        zone[nome] = {x - largo / 2, yb - 18 * k, x + largo / 2, yb + 18 * k}
        return sopra(zone[nome]) and 0 or 0x28
    end
    local x = margine + 12 * k
    local a = tasto("pausa", x, 40 * k)
    if p["eof-reached"] or p.pause then
        forma(x - 7 * k, yb - 10 * k, BIANCO, a, string.format("m 0 0 l %.1f %.1f 0 %.1f", 17 * k, 10 * k, 20 * k))
    else
        rett(x - 8 * k, yb - 10 * k, 5.5 * k, 20 * k, BIANCO, a)
        rett(x + 2.5 * k, yb - 10 * k, 5.5 * k, 20 * k, BIANCO, a)
    end

    x = x + 44 * k
    a = tasto("muto", x, 36 * k)
    local vol = p.mute and 0 or (p.volume or 0)
    forma(x - 11 * k, yb - 9 * k, BIANCO, a, string.format("m 0 %.1f l %.1f %.1f %.1f 0 %.1f %.1f %.1f %.1f 0 %.1f",
          6 * k, 5 * k, 6 * k, 11 * k, 11 * k, 18 * k, 5 * k, 12 * k, 12 * k))
    if vol == 0 then
        forma(x + 4 * k, yb - 5 * k, BIANCO, a, string.format(
            "m 0 %.1f l %.1f 0 %.1f %.1f %.1f %.1f m 0 %.1f l %.1f %.1f %.1f %.1f %.1f 0",
            1.5 * k, 1.5 * k, 10 * k, 8.5 * k, 8.5 * k, 10 * k, 8.5 * k, 1.5 * k, 10 * k, 10 * k, 1.5 * k, 8.5 * k))
    else
        local function onda(dx, g)
            forma(x + dx * k, yb - g * k, BIANCO, a, string.format(
                "m 0 0 b %.1f %.1f %.1f %.1f 0 %.1f l 0 %.1f b %.1f %.1f %.1f %.1f 0 %.1f",
                g * k, g * .5 * k, g * k, g * 1.5 * k, 2 * g * k, (2 * g - 2.2) * k,
                (g - 2.4) * k, g * 1.45 * k, (g - 2.4) * k, g * .55 * k, 2.2 * k))
        end
        onda(3, 5)
        if vol > 50 then onda(5, 9) end
    end
    local vx, vl = x + 24 * k, 70 * k
    zone.volume = {vx - 6 * k, yb - 14 * k, vx + vl + 6 * k, yb + 14 * k}
    rett(vx, yb - 1.5 * k, vl, 3 * k, BIANCO, 0xA0)
    rett(vx, yb - 1.5 * k, vl * limita(vol / 100), 3 * k, BIANCO, 0)
    cerchio(vx + vl * limita(vol / 100), yb, 5 * k, BIANCO)

    scritta(vx + vl + 20 * k, yb, 4, 18, ora(trascina == "tempo" and meta or pos) ..
            (dur > 0 and " / " .. ora(dur) or ""), 0x10)

    x = w - margine - 10 * k
    a = tasto("schermo", x, 40 * k)
    local g, l, s = 9 * k, 6.5 * k, 2.4 * k      -- metà lato, lunghezza e spessore degli angoli
    for _, v in ipairs({{-1, -1}, {1, -1}, {1, 1}, {-1, 1}}) do
        local sx, sy = v[1], v[2]
        local cx, cy, dx, dy = x + sx * g, yb + sy * g * .85, -sx, -sy
        if p.fullscreen then cx, cy, dx, dy = x + sx * 3 * k, yb + sy * 3 * k, sx, sy end
        rett(math.min(cx, cx + dx * l), math.min(cy, cy + dy * s), l, s, BIANCO, a)
        rett(math.min(cx, cx + dx * s), math.min(cy, cy + dy * l), s, l, BIANCO, a)
    end
    x = x - 48 * k
    a = tasto("velocita", x, 48 * k)
    scritta(x, yb, 5, 18, (string.format("%.2f", p.speed or 1):gsub("0+$", ""):gsub("%.$", ""):gsub("%.", VIRGOLA)) .. "×", a)

    x = x - 50 * k
    a = tasto("cc", x, 44 * k)
    scritta(x, yb, 5, 18, "CC", a)
    if p["sub-visibility"] and p.sid then rett(x - 11 * k, yb + 11 * k, 22 * k, 2.5 * k, BLU, 0) end

    -- L'ingranaggio: un anello con otto denti.
    x = x - 46 * k
    a = tasto("impostazioni", x, 44 * k)
    local denti = {}
    for i = 0, 31 do
        local t, raggio = (i - 0.5) / 32 * 2 * math.pi, (i % 4 < 2 and 10 or 7.4) * k
        denti[#denti + 1] = string.format("%.2f %.2f", math.cos(t) * raggio, math.sin(t) * raggio)
    end
    local buco, c = 3.4 * k, 3.4 * k * 0.5523
    forma(x, yb, BIANCO, a, "m " .. denti[1] .. " l " .. table.concat(denti, " ", 2) .. string.format(
        " m %.2f 0 b %.2f %.2f %.2f %.2f 0 %.2f b %.2f %.2f %.2f %.2f %.2f 0 " ..
        "b %.2f %.2f %.2f %.2f 0 %.2f b %.2f %.2f %.2f %.2f %.2f 0",
        buco, buco, -c, c, -buco, -buco, -c, -buco, -buco, -c, -buco,
        -buco, c, -c, buco, buco, c, buco, buco, c, buco))

    tela.res_x, tela.res_y = w, h
    tela.data = table.concat(r, "\n")
    tela:update()
end

local nascondi
nascondi = mp.add_timeout(2.2, function()
    if trascina or p.pause then return end
    visibile = false
    disegna()
end)

local function mostra()
    visibile = true
    nascondi:kill()
    nascondi:resume()
    disegna()
end

local function zona()
    for _, nome in ipairs({"tempo", "volume", "pausa", "muto", "velocita", "schermo", "cc", "impostazioni"}) do
        local z = visibile and zone[nome]
        if z and mx >= z[1] and mx <= z[3] and my >= z[2] and my <= z[4] then return nome end
    end
end

local function sposta(fine)
    local w, _, k = misure()
    if trascina == "tempo" and (p.duration or 0) > 0 then
        meta = limita((mx - 18 * k) / (w - 36 * k)) * p.duration
        -- Mentre si trascina bastano salti veloci e radi; al rilascio quello preciso.
        if fine or mp.get_time() - ultimo_salto > 0.25 then
            ultimo_salto = mp.get_time()
            mp.commandv("seek", meta, fine and "absolute+exact" or "absolute+keyframes")
        end
    elseif trascina == "volume" and zone.volume then
        local z = zone.volume
        mp.set_property_bool("mute", false)
        mp.set_property_number("volume", math.floor(limita((mx - z[1] - 6 * k) / (z[3] - z[1] - 12 * k)) * 100 + .5))
    end
end

local azioni = {
    pausa = function()
        if p["eof-reached"] then mp.commandv("seek", 0, "absolute") mp.set_property_bool("pause", false)
        else mp.commandv("cycle", "pause") end
    end,
    muto = function() mp.commandv("cycle", "mute") end,
    schermo = function() mp.commandv("cycle", "fullscreen") end,
    cc = function()
        if p.sid then mp.commandv("cycle", "sub-visibility")
        else mp.set_property_bool("sub-visibility", true) mp.commandv("script-message", "sottotitoli") end
    end,
    velocita = function() mp.commandv("cycle-values", "speed", "1", "1.25", "1.5", "2", "0.5", "0.75") end,
}

local premuto                                -- il menu si apre al rilascio: prima il mouse è ancora di mpv
mp.add_forced_key_binding("MBTN_LEFT", "clic", function(e)
    if e.event == "down" or e.event == "press" then
        local z = zona()
        if z == "tempo" or z == "volume" then
            trascina = z
            sposta(false)
        elseif z == "impostazioni" then
            premuto = true
        else
            (azioni[z] or azioni.pausa)()
        end
        mostra()
    end
    if (e.event == "up" or e.event == "press") and trascina then
        sposta(true)
        trascina, meta = nil, nil
        mostra()
    end
    if (e.event == "up" or e.event == "press") and premuto then
        premuto = false
        if zona() == "impostazioni" then mp.commandv("script-message", "impostazioni") end
    end
end, {complex = true})

mp.add_forced_key_binding("MBTN_LEFT_DBL", "doppio", function()
    if not zona() then azioni.schermo() end
end)

mp.observe_property("mouse-pos", "native", function(_, m)
    if not m then return end
    local mosso = m.x ~= mx or m.y ~= my
    mx, my = m.x, m.y
    dentro = m.hover
    if trascina then sposta(false) end
    if not dentro and not trascina and not p.pause then
        visibile = false
        disegna()
    elseif mosso and dentro then
        mostra()
    end
end)

for _, nome in ipairs({"osd-dimensions", "duration", "time-pos", "pause", "mute", "volume", "speed", "fullscreen",
                       "media-title", "eof-reached", "demuxer-cache-time", "sid", "sub-visibility"}) do
    mp.observe_property(nome, "native", function(_, v)
        -- Il tempo cambia a ogni fotogramma: si ridisegna solo quando si vede.
        local prima = p[nome]
        p[nome] = v
        if nome == "pause" and prima ~= nil and prima ~= v then
            mostra()
        elseif visibile then
            if nome == "time-pos" and prima and v and math.abs(v - (p.disegnato or -9)) < 0.2 then return end
            if nome == "time-pos" then p.disegnato = v end
            disegna()
        end
    end)
end

mp.register_script_message("capitoli", function(j)
    capitoli = require("mp.utils").parse_json(j) or {}
end)

-- Punto raggiunto, per riprendere il video; e avviso quando finisce.
local function segna()
    local pos, dur = mp.get_property_number("time-pos"), mp.get_property_number("duration")
    if pos and dur and not p["eof-reached"] then mp.commandv("script-message", "posizione", pos, dur) end
end
mp.add_periodic_timer(3, segna)
mp.observe_property("pause", "bool", segna)
mp.observe_property("eof-reached", "bool", function(_, v) if v then mp.commandv("script-message", "fine") end end)

-- Cerchio di puntini mentre il video si carica.
local attesa = mp.create_osd_overlay("ass-events")
local carica, giro = true, 0
local gira
gira = mp.add_periodic_timer(0.09, function()
    local w, h, k = misure()
    if w < 50 then return end
    giro = (giro + 1) % 10
    local r = {}
    for i = 0, 9 do
        local a, g = i / 10 * 2 * math.pi, 4.2 * k
        local x, y, c = w / 2 + math.cos(a) * 25 * k, h / 2 + math.sin(a) * 25 * k, g * 0.5523
        r[#r + 1] = string.format("{\\an7\\pos(%.1f,%.1f)\\bord0\\shad0\\1c&H%s&\\1a&H%02X&\\p1}" ..
            "m %.2f 0 b %.2f %.2f %.2f %.2f 0 %.2f b %.2f %.2f %.2f %.2f %.2f 0 " ..
            "b %.2f %.2f %.2f %.2f 0 %.2f b %.2f %.2f %.2f %.2f %.2f 0{\\p0}",
            x, y, BLU, ((giro - i) % 10) * 24, g, g, c, c, g, g, -c, g, -g, c, -g, -g, -c, -c, -g, -g, c, -g, g, -c, g)
    end
    attesa.res_x, attesa.res_y, attesa.data = w, h, table.concat(r, "\n")
    attesa:update()
end)
local stato = {}
local function controlla()
    local si = carica or (stato["paused-for-cache"] or stato.seeking) and not stato.pause and not stato["eof-reached"]
    if si and not gira:is_enabled() then gira:resume()
    elseif not si and gira:is_enabled() then gira:kill() attesa:remove() end
end
for _, nome in ipairs({"paused-for-cache", "seeking", "pause", "eof-reached"}) do
    mp.observe_property(nome, "bool", function(_, v) stato[nome] = v controlla() end)
end
mp.register_event("playback-restart", function() carica = false controlla() end)
mp.register_script_message("carica", function(v) carica = v == "si" controlla() end)
