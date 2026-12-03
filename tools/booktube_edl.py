"""
Booktube «El túnel» — edit decision list.

Reads work/booktube/transcripts.json (VAD speech segments per clip) and the hand-made plan below,
and writes work/booktube/edl.json with:
  segments  : every kept piece of speech, in order, with source in/out, layout and zoom (silences removed)
  events    : graphics for the overlay page, in output-timeline seconds
  subs      : subtitle lines (corrected text) in output-timeline seconds
  music/sfx : soundtrack cues
Usage: python3 tools/booktube_edl.py
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
T = json.load(open(f"{ROOT}/work/booktube/transcripts.json"))
PRE, POST, INTRO = 0.08, 0.14, 556 / 30          # padding kept around speech; length of the animated intro

# ----------------------------------------------------------------------------- the plan
# (clip, segment index, corrected subtitle text, options)
# options: side=<panel id> (Fahad shrinks to the right, panel on the left), fx=[(frac, event)], sfx=[(frac, type)],
#          out=<custom end>, pause=<extra silence after>, echo=True, music=<cue>, tag=<section label>
S = lambda clip, i, text, **o: (clip, i, text, o)
PLAN = [
    # ---- Presentación
    S("14", 0, "Hola, soy Fahad Siyab, de Primero Medio A,", music="soft", tag="PRESENTACIÓN",
      fx=[(0.05, {"type": "lower", "title": "Fahad Siyab", "sub": "Booktube · 1° Medio A", "dur": 4.5})]),
    S("14", 1, "y lo que acabas de ver es cómo empieza esta novela."),
    S("09", 0, "Hoy te recomiendo un libro corto, que se lee rápido y se queda mucho tiempo en la cabeza:"),
    S("09", 1, "El túnel, de Ernesto Sabato.", fx=[(0.0, {"type": "book", "dur": 3.6})], sfx=[(0.0, "whoosh")]),
    # ---- Introducción
    S("03", 0, "¿Te imaginas un libro que empieza con el narrador confesando un crimen?", music="none", tag="INTRODUCCIÓN",
      fx=[(0.55, {"type": "chip", "text": "¿Un crimen en la primera línea?", "pos": "left", "dur": 3.2, "color": "#d23b3b"})]),
    S("03", 1, "Eso es lo que hace El túnel:"),
    S("03", 2, "en la primera línea, un pintor te dice que mató a una mujer.", sfx=[(0.62, "thump")],
      fx=[(0.62, {"type": "flash", "dur": 0.5})]),
    S("03", 3, "Ya sabes qué pasó; lo que no sabes es por qué.",
      fx=[(0.15, {"type": "duo", "a": "QUÉ PASÓ ✔", "b": "POR QUÉ ?", "dur": 3.0})]),
    S("02", 0, "Es una novela existencialista y urbana,", music="mystery", sfx=[(0.1, "page")],
      fx=[(0.05, {"type": "chips", "pos": "left", "items": [[0.0, "Existencialista"], [0.55, "Urbana"]], "dur": 5.2})]),
    S("02", 1, "con estructura casi policial.", sfx=[(0.3, "page")],
      fx=[(0.3, {"type": "chip", "text": "Casi policial 🔍", "pos": "left", "dur": 2.4, "color": "#2f5fa8", "slot": 2})]),
    S("10", 0, "Retrata un Buenos Aires de hijos de inmigrantes y de moral católica", side="buenosaires"),
    S("10", 1, "estricta, donde el divorcio llegó recién en 1987,", side="buenosaires", sfx=[(0.6, "ding")],
      fx=[(0.6, {"type": "stamp", "text": "DIVORCIO: 1987", "pos": "panel", "dur": 4.2})]),
    S("10", 2, "y una fe en la razón que Sabato pone en duda.", side="buenosaires"),
    S("07", 0, "Varias editoriales la rechazaron y salió gracias al préstamo de un amigo.", sfx=[(0.12, "stamp")],
      fx=[(0.12, {"type": "stamp", "text": "RECHAZADA", "pos": "left", "dur": 9.0, "slot": 0})]),
    S("07", 1, "Después, Camus la elogió.", sfx=[(0.2, "stamp")],
      fx=[(0.2, {"type": "stamp", "text": "ELOGIADA POR CAMUS", "pos": "left", "dur": 6.2, "slot": 1, "color": "#2e7d4f"})]),
    S("07", 2, "Y en España, la censura la frenó por mostrar un amor ilícito.", sfx=[(0.25, "stamp")],
      fx=[(0.25, {"type": "stamp", "text": "CENSURADA EN ESPAÑA", "pos": "left", "dur": 3.4, "slot": 2})]),
    S("13", 0, "Juan Pablo Castel, un pintor obsesivo, ve a una desconocida mirando con atención la ventana pintada en uno de sus cuadros",
      side="maternidad", music="suspense"),
    S("13", 1, "y siente que solo ella lo entiende.", side="maternidad"),
    S("13", 2, "Cuando la encuentra, su obsesión crece:"),
    S("13", 3, "mientras más intenta explicarla con lógica, más se hunde en la duda y los celos.",
      fx=[(0.72, {"type": "chip", "text": "DUDA → CELOS", "pos": "left", "dur": 2.6, "color": "#d23b3b"})]),
    S("01", 0, "Los temas: la soledad,", music="none", sfx=[(0.55, "pop")],
      fx=[(0.0, {"type": "themes", "dur": 7.4, "items": [[0.55, "Soledad"], [2.3, "Incomunicación"], [4.2, "Celos"], [5.4, "Límites de la razón"]]})]),
    S("01", 1, "la incomunicación,", sfx=[(0.1, "pop")]),
    S("01", 2, "los celos y los límites de la razón.", sfx=[(0.05, "pop"), (0.6, "pop")]),
    # ---- Análisis: narrador
    S("12", 0, "La historia la cuenta el propio Juan Pablo Castel, en primera persona:", tag="ANÁLISIS · NARRADOR"),
    S("12", 1, "es narrador y protagonista.",
      fx=[(0.0, {"type": "chips", "pos": "left", "items": [[0.0, "1ª persona"], [0.4, "Narrador + protagonista"]], "dur": 4.6})]),
    S("12", 2, "Narra mirando hacia atrás, después del crimen,"),
    S("12", 3, "y empieza con la frase que escuchaste al inicio:"),
    S("12", 4, "«Bastará decir que soy Juan Pablo Castel,", side="quote1"),
    S("12", 5, "el pintor que mató a María Iribarne».", side="quote1", pause=0.3),
    S("12", 6, "Por eso ya sabemos qué pasó; lo que nos mantiene"),
    S("12", 7, "leyendo es el porqué."),
    S("12", 8, "Pero ojo:"),
    S("12", 9, "es un narrador poco confiable: todo lo vemos a través de sus obsesiones y sus celos, así que nunca sabemos cuánto es verdad",
      sfx=[(0.12, "heartbeat")], fx=[(0.1, {"type": "chip", "text": "⚠ NARRADOR POCO CONFIABLE", "pos": "left", "dur": 5.5, "color": "#d23b3b"})]),
    S("12", 10, "y cuánto está en su cabeza."),
    # ---- Personajes
    S("05", 0, "Hay cuatro personajes clave. El primero es Castel, el protagonista: un pintor solitario y racional",
      side="castel", music="mystery", tag="ANÁLISIS · PERSONAJES", sfx=[(0.35, "click")]),
    S("05", 1, "hasta el exceso; quiere explicarlo todo con lógica, incluso lo que siente. María Iribarne,", side="castel"),
    S("05", 2, "el centro de su obsesión:", side="maria", sfx=[(0.0, "click")]),
    S("06", 0, "reservada y enigmática, es la única que se detiene en la ventana de su cuadro.", side="maria"),
    S("06", 1, "Todo lo que sabemos de ella lo sabemos por Castel.", side="maria"),
    S("15", 0, "También está Allende, el esposo de María,", side="allende", sfx=[(0.1, "click")]),
    S("15", 1, "que es ciego. Por otro lado está Hunter, primo de Allende y dueño de una estancia.", side="hunter", sfx=[(0.3, "click")]),
    S("15", 2, "Castel comienza a sospechar de la relación entre María y Hunter,", side="triangle"),
    S("15", 3, "", side="triangle"),
    S("17", 0, "…de sus celos.", side="triangle"),
    S("17", 1, "esto demuestra cómo sus interpretaciones afectan la manera en que ve a los demás.", side="triangle"),
    S("17", 2, "María expresa su preocupación en una carta diciendo:", side="quote2"),
    S("17", 3, "«Tengo miedo de hacerte mucho mal».", side="quote2", pause=0.3),
    # ---- Espacio
    S("16", 0, "El espacio de la novela tiene una dimensión física y otra psicológica.", music="city", tag="ANÁLISIS · ESPACIO",
      fx=[(0.1, {"type": "chips", "pos": "left", "items": [[0.0, "Físico"], [0.45, "Psicológico"]], "dur": 4.2})]),
    S("16", 1, "En el espacio físico encontramos Buenos Aires, el Salón de Primavera,", side="fisico"),
    S("16", 2, "donde Castel ve por primera vez", side="fisico"),
    S("16", 3, "a María, y la estancia…", side="fisico"),
    S("19", 0, "", side="tunel"),
    S("19", 1, "En el espacio psicológico destaca la imagen del túnel,", side="tunel", echo=True, music="none"),
    S("19", 2, "que representa la soledad y el aislamiento", side="tunel"),
    S("19", 3, "que siente Castel.", side="tunel"),
    S("19", 4, "También es importante la ventana del cuadro Maternidad, porque representa la esperanza", side="ventana"),
    S("19", 5, "de encontrar a alguien que lo comprenda.", side="ventana"),
    S("29", 0, "El espacio también tiene una dimensión social:",
      fx=[(0.1, {"type": "chip", "text": "Social", "pos": "left", "dur": 3.0, "color": "#7a4fb8"})]),
    S("29", 1, "vemos ambientes relacionados con el arte, las relaciones de pareja",
      fx=[(0.1, {"type": "chips", "pos": "left", "items": [[0.0, "🎨 Arte"], [0.55, "💔 Pareja"]], "dur": 5.0})]),
    S("29", 2, "y las diferencias entre los personajes."),
    S("29", 3, "La estancia, por ejemplo, representa un ambiente distinto al de la ciudad.", side="estancia"),
    S("29", 4, "Castel describe su soledad con esta frase:", side="quote3"),
    S("29", 5, "«Había un solo túnel, oscuro y solitario: el mío».", side="quote3", pause=1.0),
    # ---- Tiempo
    S("35", 0, "La historia se sitúa en Buenos Aires, alrededor de 1946.", side="timeline", music="tick", tag="ANÁLISIS · TIEMPO"),
    S("35", 1, "El relato comienza con Castel hablando desde el presente de su confesión y después vuelve a los acontecimientos anteriores.", side="timeline"),
    S("35", 2, "La narración avanza principalmente siguiendo los recuerdos del protagonista,", side="timeline"),
    S("35", 3, "pero también incluye reflexiones sobre lo que piensa."),
    S("35", 4, "Por eso, conocemos los hechos a través de su memoria y de su propia interpretación."),
    # ---- Mundo
    S("33", 0, "El mundo de El túnel es realista, porque presenta lugares, situaciones y personajes que podrían existir en la vida cotidiana.",
      music="soft", tag="ANÁLISIS · MUNDO", fx=[(0.15, {"type": "stamp", "text": "MUNDO REALISTA", "pos": "left", "dur": 5.0, "color": "#2e7d4f"})]),
    S("33", 1, "No hay elementos sobrenaturales: el conflicto se desarrolla por las decisiones,",
      fx=[(0.1, {"type": "chips", "pos": "left", "items": [[0.0, "✖ Sobrenatural"], [0.5, "✔ Decisiones humanas"]], "dur": 5.6})]),
    S("33", 2, "pensamientos"),
    S("34", 0, "y emociones de los personajes."),
    S("34", 1, "Sin embargo, la manera en que Castel interpreta lo que ocurre hace que la historia tenga una atmósfera de tensión y misterio.",
      fx=[(0.6, {"type": "chip", "text": "Tensión + misterio", "pos": "left", "dur": 3.5, "color": "#d23b3b"})]),
    S("34", 2, "Esto se relaciona con la descripción de su realidad"),
    S("34", 3, "y sus pensamientos a lo largo de la novela."),
    # ---- Experiencia lectora
    S("27", 0, "Lo que más me costó entender fue la forma en que Castel interpretaba las acciones de María.", music="none",
      tag="EXPERIENCIA LECTORA"),
    S("27", 1, "A veces sacaba conclusiones de cosas pequeñas y pensaba demasiado en lo que hacía ella."),
    S("27", 2, "Me resultó confuso porque no siempre sabía si lo que contaba era verdad",
      fx=[(0.2, {"type": "big", "text": "¿Realidad o imaginación?", "dur": 4.6})]),
    S("27", 3, "o si eran imaginaciones suyas."),
    S("27", 4, "Lo superé prestando atención a sus pensamientos y leyendo nuevamente algunas partes.",
      fx=[(0.3, {"type": "chips", "pos": "left", "items": [[0.0, "👀 Atención"], [0.5, "🔁 Releer"]], "dur": 4.0})]),
    S("20", 0, "Una parte que me llamó mucho la atención fue cuando Castel comienza a sentir celos y desconfianza hacia María.", music="piano"),
    S("20", 1, "Sentí tensión y frustración porque, aunque quería comprenderla,",
      fx=[(0.1, {"type": "chips", "pos": "left", "items": [[0.0, "Tensión"], [0.45, "Frustración"]], "dur": 4.0})]),
    S("20", 2, "cada vez desconfiaba más de ella."),
    S("20", 3, "Me hizo pensar en cómo los celos pueden afectar la forma en que una persona ve la realidad.", pause=0.6),
    S("22", 0, "Esto lo conecto con la vida cotidiana en Iquique, porque a veces podemos sentirnos solos incluso cuando estamos rodeados de otras personas.",
      side="iquique", music="waves"),
    S("22", 1, "Castel me hizo pensar en la importancia de comunicarnos y no sacar conclusiones sin conocer realmente lo que piensa la otra persona.",
      side="iquique"),
    S("25", 0, "Si vas a leerlo, te recomiendo que no creas automáticamente todo lo que cuenta Castel.", music="soft",
      fx=[(0.4, {"type": "chip", "text": "Consejo: duda de Castel", "pos": "left", "dur": 4.0, "color": "#2f5fa8"})]),
    S("25", 1, "Pregúntate qué es un hecho y qué es una interpretación suya.",
      fx=[(0.05, {"type": "duo", "a": "HECHO", "b": "INTERPRETACIÓN", "dur": 3.2})]),
    S("25", 2, "Es un libro corto, pero te hace pensar bastante en la soledad, los celos y la desconfianza."),
    # ---- Testimonio (entrevista a un compañero; clips ya volteados por Fahad, sin zoom: salen los dos)
    S("38", 0, "Primera pregunta: ¿qué significó para ti leer este libro?", music="none", tag="TESTIMONIO", zoom=1.0,
      fx=[(0.0, {"type": "lower", "title": "Testimonio", "sub": "Entrevista a un compañero", "dur": 4.5, "bottom": 330}),
          (0.1, {"type": "question", "n": 1, "text": "¿Qué significó leer este libro?", "dur": 14.0})]),
    S("38", 1, "Bueno, al principio sentí que iba a ser una historia de crimen normal, pero me sorprendió que se centra más en los pensamientos de Castel. "
               "Me hizo darme cuenta de lo solo que se puede sentir alguien, incluso cuando está rodeado de gente. Me dejó pensando harto tiempo después de…", zoom=1.0),
    S("37", 0, "Segunda pregunta: ¿qué parte te marcó? ¿Hubo alguna parte que te marcara especialmente? "
               "Sí, cuando Castel empieza a desconfiar de María y a imaginarse cosas que no sabemos si son verdad. "
               "Me dio rabia y un poco de angustia, porque se notaba que se estaba haciendo daño solo con sus propios pensamientos.", zoom=1.0,
      fx=[(0.05, {"type": "question", "n": 2, "text": "¿Qué parte te marcó?", "dur": 19.5})]),
    S("39", 0, "…por qué el libro se llama El túnel.", zoom=1.0),
    S("39", 1, "Ya, pregunta tres: ¿lo recomendarías a alguien?", zoom=1.0, gain=9,
      fx=[(0.1, {"type": "question", "n": 3, "text": "¿Lo recomendarías? ¿A quién?", "dur": 14.5})]),
    S("39", 2, "Se lo recomendaría a alguien que le guste la historia de misterio o de psicología, y que quiera un libro corto pero que lo haga pensar. "
               "Eso sí, que lo lea sabiendo que no tiene un final feliz.", zoom=1.0),
    # ---- Cierre
    S("21", 0, "Para cerrar, tengo tres razones para recomendar El túnel.", side="reasons", tag="CIERRE", music="soft"),
    S("21", 1, "Primera:", side="reasons", sfx=[(0.0, "ding")]),
    S("21", 2, "es una novela breve que atrapa desde el comienzo.", side="reasons"),
    S("21", 3, "Segunda: su narrador te hace dudar de lo que estás leyendo.", side="reasons", sfx=[(0.0, "ding")]),
    S("21", 4, "Tercera: trata temas como la soledad y la incomunicación,", side="reasons", sfx=[(0.0, "ding")]),
    S("21", 5, "que siguen siendo importantes hoy.", side="reasons"),
    S("26", 0, "Para mí, esta novela fue interesante porque me hizo pensar en cómo nuestros pensamientos", music="softlow"),
    S("26", 1, "pueden cambiar la forma en que vemos la realidad."),
    S("26", 2, "También aprendí que no siempre debemos sacar conclusiones sin conocer toda la verdad."),
    S("26", 3, "Es un libro que te deja reflexionando incluso después de terminarlo."),
    S("23", 0, "Si te gustan las historias de misterio y los personajes psicológicamente complejos,", music="soft"),
    S("23", 1, "te recomiendo leer El túnel. Espero que te haya interesado esta recomendación."),
    S("23", 2, "¡Nos vemos en el próximo video!", pause=0.4),
]

# ----------------------------------------------------------------------------- build the timeline
# Pieces = contiguous stretches of one clip that are kept. Inside a clip, every pause up to MAX_GAP is
# kept as is (natural speech); only longer silences are cut, leaving KEEP seconds of air on each side.
# A layout change (side panel on/off) splits a piece at the middle of a pause (no time removed).
# All in/out points sit on the 30 fps frame grid so audio and video can never drift apart.
import numpy as np
import subprocess

FPS, MAX_GAP, KEEP, PRE, POST = 30, 0.6, 0.28, 0.22, 0.32
q = lambda x: round(x * FPS) / FPS


def envelope(clip):   # 10 ms RMS of the clip audio, used to snap subtitle breaks to real pauses
    raw = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", f"{ROOT}/work/booktube/clips/{clip}.mp4",
                          "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32)
    h = 160
    return np.sqrt(np.convolve(a ** 2, np.ones(h) / h, "same")[::h] + 1e-12)


ENV = {}
runs = []   # consecutive plan entries of the same clip
for clip, i, text, o in PLAN:
    if runs and runs[-1]["clip"] == clip and i == runs[-1]["items"][-1][0] + 1:
        runs[-1]["items"].append((i, text, o))
    else:
        runs.append({"clip": clip, "items": [(i, text, o)]})

segments, events, subs, music, sfx = [], [], [], [], []
t = INTRO
for r in runs:
    clip, items = r["clip"], r["items"]
    segs, dur_clip = T[clip]["segments"], T[clip]["duration"]
    ENV.setdefault(clip, envelope(clip))
    pieces = []
    a = max(0.0, segs[items[0][0]]["start"] - PRE)
    for k, (i, text, o) in enumerate(items):
        seg = segs[i]
        if k + 1 < len(items):
            nxt = segs[items[k + 1][0]]
            gap = nxt["start"] - seg["end"]
            if gap > MAX_GAP:                                   # cut the long silence
                pieces.append([a, seg["end"] + KEEP, k]); a = nxt["start"] - KEEP
            elif o.get("side") != items[k + 1][2].get("side"):  # layout change at mid-pause
                m = (seg["end"] + nxt["start"]) / 2
                pieces.append([a, m, k]); a = m
        else:
            b = min(dur_clip - 0.04, seg["end"] + POST + o.get("pause", 0))
            pieces.append([a, b, k])
    # emit pieces
    k0 = 0
    for pa, pb, klast in pieces:
        pa, pb = q(pa), q(pb)
        if pb - pa < 1 / FPS:
            k0 = klast + 1; continue
        first_o = items[k0][2]
        zoom = 1.0 if first_o.get("side") else first_o.get("zoom", [1.0, 1.13][len(segments) % 2])
        segments.append({"n": len(segments), "clip": clip, "in": pa, "out": pb, "start": round(t, 4), "end": round(t + pb - pa, 4),
                         "zoom": zoom, "side": first_o.get("side"), "echo": bool(first_o.get("echo")), "gain": first_o.get("gain", 0),
                         "text": " ".join(x[1] for x in items[k0:klast + 1])})
        for i, text, o in items[k0:klast + 1]:
            seg = segs[i]
            s0, s1 = t + (seg["start"] - pa), t + (min(seg["end"], pb) - pa)
            if text:
                subs.append({"start": round(s0, 3), "end": round(s1 + 0.05, 3), "text": text, "clip": clip,
                             "src": [seg["start"], min(seg["end"], pb)], "off": round(t - pa, 4)})
            for frac, ev in o.get("fx", []):
                e = dict(ev); e["start"] = round(s0 + frac * (s1 - s0), 3); e["end"] = round(e["start"] + e.pop("dur", 3), 3)
                events.append(e)
            for frac, kind in o.get("sfx", []):
                sfx.append([round(s0 + frac * (s1 - s0), 3), kind])
            if "music" in o:
                music.append([round(max(t, s0 - 0.3), 3), o["music"]])
            if "tag" in o:
                events.append({"type": "tag", "text": o["tag"], "start": round(max(t, s0 - 0.3), 3), "end": round(s0 + 4.2, 3)})
        t += pb - pa
        k0 = klast + 1

# subtitle chunks: split long lines and snap each break to the quietest moment near its proportional time
def chunks(text, maxw=7):
    import re
    words, out, cur = text.split(), [], []
    for w in words:
        cur.append(w)
        if len(cur) >= maxw or (len(cur) >= 4 and re.search(r"[,.:;!?»]$", w)):
            out.append(" ".join(cur)); cur = []
    if cur:
        out.append(" ".join(cur))
    return out


sub_lines = []
for s_ in subs:
    parts = chunks(s_["text"])
    a0, a1 = s_["src"]; env = ENV[s_["clip"]]
    total = sum(len(p) for p in parts)
    bounds, acc = [a0], 0
    for p in parts[:-1]:
        acc += len(p)
        guess = a0 + (a1 - a0) * acc / total
        lo, hi = int(max(a0 + 0.3, guess - 0.45) * 100), int(min(a1 - 0.3, guess + 0.45) * 100)
        if hi > lo:
            guess = (lo + int(np.argmin(env[lo:hi]))) / 100
        bounds.append(max(bounds[-1] + 0.25, guess))
    bounds.append(a1 + 0.05)
    for p, x0, x1 in zip(parts, bounds, bounds[1:]):
        sub_lines.append({"start": round(x0 + s_["off"], 3), "end": round(x1 + s_["off"], 3), "text": p})
subs = sub_lines

# side panels: one event per contiguous run of the same panel id
run = None
for s in segments:
    if s["side"] and run and run["panel"] == s["side"] and abs(run["end"] - s["start"]) < 0.01:
        run["end"] = s["end"]
    elif s["side"]:
        run = {"type": "panel", "panel": s["side"], "start": s["start"], "end": s["end"]}
        events.append(run)
    else:
        run = None
if music and music[0][0] > INTRO:
    music.insert(0, [INTRO - 3.6, "soft"])      # instrumental under the intro's title card (script: Portada)
END = 5.0
events.append({"type": "endcard", "start": round(t, 3), "end": round(t + END, 3)})
music.append([round(t, 3), "outro"])
total = round(t + END, 3)
on_screen = sum(s["end"] - s["start"] for s in segments)
json.dump({"intro": INTRO, "duration": total, "segments": segments, "events": sorted(events, key=lambda e: e["start"]),
           "subs": subs, "music": music, "sfx": sorted(sfx)}, open(f"{ROOT}/work/booktube/edl.json", "w"), ensure_ascii=False, indent=1)
print(f"segments {len(segments)}, length {total:.1f}s ({int(total // 60)}:{total % 60:04.1f}), "
      f"Fahad on screen {on_screen:.1f}s = {100 * on_screen / total:.0f}%")
