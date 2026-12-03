/*
 * Booktube «El túnel» — graphics layer. Draws every graphic for time t on a transparent 1920x1080
 * page; scripts/booktube-overlay.mjs screenshots it frame by frame and ffmpeg lays it over base.mp4.
 * Timing comes from work/booktube/edl_aligned.json (served as /booktube/edl.json).
 * Fahad stays visible: graphics sit on the left side, or in the left panel while he is shrunk to
 * the right (SIDE_* below must match tools/booktube_base.py).
 */
const SIDE = { x: 712, y: 216, w: 1152, h: 648 };
const E = await (await fetch('booktube/edl.json')).json();
const root = document.getElementById('root');

// ------------------------------------------------------------------ helpers
const clamp = (x) => Math.max(0, Math.min(1, x));
const easeOut = (x) => 1 - Math.pow(1 - clamp(x), 3);
const back = (x) => { x = clamp(x); const c = 1.7; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
/** in/out envelope for an event: 0 → 1 over `a` s at the start, back to 0 over `b` s at the end */
const env = (e, t, a = 0.35, b = 0.3) => Math.min(easeOut((t - e.start) / a), easeOut((e.end - t) / b));
const el = (html) => { const d = document.createElement('div'); d.innerHTML = html.trim(); return d.firstChild; };
const sideSegs = E.segments.filter((s) => s.side);

// ------------------------------------------------------------------ illustrations (inline SVG)
const ART = {
  buenosaires: `<svg viewBox="0 0 600 380"><defs><linearGradient id="sk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9c48a"/><stop offset="1" stop-color="#b8743d"/></linearGradient></defs>
    <rect width="600" height="380" fill="url(#sk)"/><circle cx="470" cy="110" r="46" fill="#fff1c8" opacity=".9"/>
    <g fill="#3a2418"><rect x="20" y="210" width="70" height="170"/><rect x="95" y="170" width="60" height="210"/><rect x="160" y="230" width="80" height="150"/>
    <polygon points="292,60 300,40 308,60 312,380 288,380"/><rect x="330" y="190" width="70" height="190"/><rect x="405" y="150" width="55" height="230"/>
    <rect x="465" y="220" width="70" height="160"/><rect x="540" y="185" width="60" height="195"/></g>
    <g fill="#f6d79a" opacity=".85">${Array.from({ length: 26 }, (_, i) => `<rect x="${30 + (i * 23) % 560}" y="${230 + ((i * 37) % 120)}" width="9" height="12"/>`).join('')}</g></svg>`,
  estancia: `<svg viewBox="0 0 600 380"><rect width="600" height="380" fill="#9cc4e0"/><rect y="250" width="600" height="130" fill="#b9a24a"/>
    <path d="M0 250 Q150 230 300 250 T600 245 V260 H0Z" fill="#8a7a34"/><rect x="330" y="190" width="170" height="70" fill="#f1ead8"/>
    <polygon points="320,192 415,150 510,192" fill="#a3442e"/><rect x="400" y="215" width="22" height="45" fill="#5a3a22"/>
    <rect x="350" y="208" width="26" height="20" fill="#6a8db0"/><rect x="450" y="208" width="26" height="20" fill="#6a8db0"/>
    <rect x="120" y="150" width="14" height="110" fill="#4a3424"/><circle cx="127" cy="140" r="58" fill="#3f6b30"/><circle cx="90" cy="160" r="40" fill="#4f7d3a"/>
    <g stroke="#3a3a3a" stroke-width="4"><line x1="560" y1="250" x2="560" y2="140"/><line x1="540" y1="150" x2="580" y2="130"/><line x1="545" y1="130" x2="575" y2="152"/></g></svg>`,
  tunel: `<svg viewBox="0 0 600 380"><rect width="600" height="380" fill="#0d0c0e"/>
    ${[0, 1, 2, 3, 4, 5, 6, 7].map((i) => { const s = 1 - i * 0.12; return `<path d="M${300 - 270 * s} ${380} V${380 - 200 * s} A${270 * s} ${230 * s} 0 0 1 ${300 + 270 * s} ${380 - 200 * s} V380" fill="none" stroke="rgba(160,150,140,${0.55 - i * 0.06})" stroke-width="${10 * s}"/>`; }).join('')}
    <ellipse cx="300" cy="300" rx="38" ry="44" fill="#fff4dc"/><ellipse cx="300" cy="300" rx="70" ry="80" fill="#fff4dc" opacity=".18"/>
    <rect x="292" y="300" width="16" height="52" fill="#0d0c0e"/><circle cx="300" cy="292" r="10" fill="#0d0c0e"/></svg>`,
  iquique: `<svg viewBox="0 0 600 380"><defs><linearGradient id="iq" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7ec3ec"/><stop offset="1" stop-color="#e9f5fb"/></linearGradient></defs>
    <rect width="600" height="380" fill="url(#iq)"/><path d="M0 170 Q120 90 230 150 T430 120 T600 160 V230 H0Z" fill="#d9a86c"/>
    <path d="M0 175 Q140 120 250 170 T600 175 V230 H0Z" fill="#c4874e"/>
    <g fill="#f4f1ea">${[60, 110, 160, 210, 260, 310, 360, 410, 460, 510].map((x, i) => `<rect x="${x}" y="${190 - (i % 4) * 22}" width="34" height="${40 + (i % 4) * 22}"/>`).join('')}</g>
    <rect y="228" width="600" height="152" fill="#2f86c4"/><path d="M0 250 Q75 240 150 250 T300 250 T450 250 T600 250" stroke="#bfe3f7" stroke-width="5" fill="none"/>
    <path d="M0 290 Q75 280 150 290 T300 290 T450 290 T600 290" stroke="#bfe3f7" stroke-width="4" fill="none" opacity=".7"/>
    <circle cx="500" cy="70" r="34" fill="#fff6c8"/><path d="M120 80 q10 -10 20 0 q10 -10 20 0" stroke="#333" stroke-width="3" fill="none"/></svg>`,
};

// ------------------------------------------------------------------ panels (left side while Fahad is on the right)
function quote(text, cite) {
  return `<div class="quote"><div class="qmark">“</div><div class="qtext">${text}</div><div class="qcite">${cite}</div></div>`;
}
function person(id, name, traits, color) {
  return `<div class="person"><div class="ph" style="background:${color}"><img src="booktube/portrait_${id}.png"></div>
    <div class="pname">${name}</div><div class="ptraits">${traits.map((x) => `<span>${x}</span>`).join('')}</div></div>`;
}
const PANELS = {
  buenosaires: () => `<div class="art">${ART.buenosaires}<div class="cap">Buenos Aires · años 40</div></div>
    <div class="facts"><span>Hijos de inmigrantes</span><span>Moral católica estricta</span><span>Fe en la razón… en duda</span></div>`,
  maternidad: () => `<div class="art paint"><img src="booktube/maternidad.png"><div class="ring"></div><div class="cap">«Maternidad» · la ventanita</div></div>`,
  quote1: () => quote('Bastará decir que soy Juan Pablo Castel, el pintor que mató a María Iribarne.', 'Sábato, 1948 · Capítulo I'),
  quote2: () => quote('Tengo miedo de hacerte mucho mal.', 'Carta de María · Sábato, 1948'),
  quote3: () => quote('Había un solo túnel, oscuro y solitario: el mío.', 'Castel · Sábato, 1948'),
  castel: () => person('castel', 'Juan Pablo Castel', ['Pintor', 'Solitario', 'Obsesivo', 'Racional en exceso'], '#3b2f2b'),
  maria: () => person('maria', 'María Iribarne', ['Reservada', 'Enigmática', 'La vemos por Castel'], '#5a1f26'),
  allende: () => person('allende', 'Allende', ['Esposo de María', 'Ciego', 'Tranquilo'], '#3a3d44'),
  hunter: () => person('hunter', 'Hunter', ['Primo de Allende', 'Dueño de una estancia'], '#5a4a33'),
  triangle: () => `<div class="tri">
      <div class="node n1"><img src="booktube/portrait_castel.png"><span>Castel</span></div>
      <div class="node n2"><img src="booktube/portrait_maria.png"><span>María</span></div>
      <div class="node n3"><img src="booktube/portrait_hunter.png"><span>Hunter</span></div>
      <svg viewBox="0 0 600 520"><path d="M170 150 L430 150" class="ln"/><path d="M300 360 L430 210" class="ln red"/><path d="M170 210 L290 360" class="ln red"/></svg>
      <div class="tlabel">¿sospecha? · celos</div></div>`,
  fisico: () => `<div class="list3"><div><b>🏙️</b>Buenos Aires</div><div><b>🖼️</b>Salón de Primavera</div><div><b>🌾</b>Estancia de Hunter</div></div>
    <div class="art small">${ART.buenosaires}</div>`,
  tunel: () => `<div class="art">${ART.tunel}<div class="cap">El túnel = soledad y aislamiento</div></div>`,
  ventana: () => `<div class="art paint zoom"><img src="booktube/maternidad.png"><div class="cap">La ventana = esperanza de ser comprendido</div></div>`,
  estancia: () => `<div class="art">${ART.estancia}<div class="cap">La estancia ≠ la ciudad</div></div>`,
  timeline: () => `<div class="tl"><div class="tlt">1946</div><div class="bar"></div>
      <div class="pt p1"><i></i><span>Salón de<br>Primavera</span></div><div class="pt p2"><i></i><span>Meses de<br>obsesión</span></div>
      <div class="pt p3"><i></i><span>El<br>crimen</span></div><div class="pt p4 now"><i></i><span>Confesión<br>(presente)</span></div>
      <svg viewBox="0 0 560 120" class="loop"><path d="M520 20 C 480 110, 120 110, 60 30" /><polygon points="52,22 74,30 58,44"/></svg>
      <div class="memo">Recuerdos + reflexiones</div></div>`,
  iquique: () => `<div class="art">${ART.iquique}<div class="cap">Iquique · solos entre muchos</div></div>`,
  reasons: (t) => {
    const starts = sideSegs.filter((s) => s.side === 'reasons');
    const at = (w) => (starts.find((s) => s.text.startsWith(w)) || starts[0]).start;
    const items = [['Primera', 'Corta y atrapa desde el comienzo'], ['Segunda', 'Un narrador que te hace dudar'], ['Tercera', 'Soledad e incomunicación, hoy']];
    return `<div class="reasons"><div class="rtitle">3 razones para leerlo</div>${items.map(([w, txt], i) => {
      const k = back((t - at(w)) / 0.35);
      return `<div class="reason" style="opacity:${clamp(k)};transform:translateX(${(1 - k) * -60}px)"><b>${i + 1}</b><span>${txt}</span></div>`;
    }).join('')}</div>`;
  },
};

// ------------------------------------------------------------------ renderers per event type
const R = {
  tag: (e, t) => `<div class="tag" style="opacity:${env(e, t)};transform:translateX(${(1 - env(e, t)) * -40}px)">${e.text}</div>`,
  lower: (e, t) => { const k = env(e, t, 0.45, 0.35);
    return `<div class="lower" style="${e.bottom ? `bottom:${e.bottom}px;` : ''}opacity:${k};transform:translateX(${(1 - k) * -80}px)"><b>${e.title}</b><span>${e.sub}</span></div>`; },
  chip: (e, t) => { const k = back((t - e.start) / 0.3) * easeOut((e.end - t) / 0.25);
    return `<div class="chip" style="top:${280 + (e.slot || 0) * 110}px;background:${e.color || '#f4efe6'};color:${e.color ? '#fff' : '#1b1a1f'};opacity:${clamp(k)};transform:scale(${0.6 + 0.4 * k})">${e.text}</div>`; },
  chips: (e, t) => e.items.map(([d, txt], i) => { const k = back((t - e.start - d) / 0.3) * easeOut((e.end - t) / 0.25);
    return `<div class="chip" style="top:${280 + i * 110}px;opacity:${clamp(k)};transform:scale(${0.6 + 0.4 * k})">${txt}</div>`; }).join(''),
  themes: (e, t) => `<div class="themes">${e.items.map(([d, txt]) => { const k = back((t - e.start - d) / 0.3) * easeOut((e.end - t) / 0.3);
    return `<div class="theme" style="opacity:${clamp(k)};transform:scale(${0.5 + 0.5 * k})">${txt}</div>`; }).join('')}</div>`,
  stamp: (e, t) => { const s = (t - e.start) / 0.22, k = clamp(s), fade = easeOut((e.end - t) / 0.3);
    const scale = s < 1 ? 1.8 - 0.8 * easeOut(s) : 1, pos = e.pos === 'panel' ? 'left:150px;top:330px' : `left:70px;top:${250 + (e.slot || 0) * 150}px`;
    return `<div class="stamp" style="${pos};color:${e.color || '#c62828'};border-color:${e.color || '#c62828'};opacity:${k * fade};transform:rotate(-8deg) scale(${scale})">${e.text}</div>`; },
  flash: (e, t) => `<div class="flash" style="opacity:${Math.max(0, 1 - (t - e.start) / 0.5) * 0.65}"></div>`,
  duo: (e, t) => { const k1 = back((t - e.start) / 0.3), k2 = back((t - e.start - 0.6) / 0.3), f = easeOut((e.end - t) / 0.3);
    return `<div class="duo"><div style="opacity:${clamp(k1) * f};transform:scale(${0.6 + 0.4 * k1})">${e.a}</div>
      <div class="b" style="opacity:${clamp(k2) * f};transform:scale(${0.6 + 0.4 * k2})">${e.b}</div></div>`; },
  big: (e, t) => { const k = env(e, t, 0.4, 0.4), j = Math.sin(t * 40) * 3 * (1 - k);
    return `<div class="big" style="opacity:${k};transform:translate(${j}px,0)">${e.text}</div>`; },
  book: (e, t) => { const k = back((t - e.start) / 0.45), f = easeOut((e.end - t) / 0.35);
    return `<div class="book" style="opacity:${clamp(k) * f};transform:perspective(900px) rotateY(${(1 - k) * 50 - 12}deg) scale(${0.7 + 0.3 * k})">
      <div class="bt">EL TÚNEL</div><div class="ba">Ernesto Sabato</div><div class="by">1948 · Editorial Sur</div></div>`; },
  panel: (e, t) => { const k = env(e, t, 0.4, 0.3);
    return `<div class="frame"></div><div class="panel" style="opacity:${k};transform:translateX(${(1 - k) * -60}px)">${PANELS[e.panel](t)}</div>`; },
  question: (e, t) => { const k = env(e, t, 0.4, 0.35);
    return `<div class="question" style="opacity:${k};transform:translateY(${(1 - k) * -30}px)"><b>Pregunta ${e.n}</b><span>${e.text}</span></div>`; },
  endcard: (e, t) => { const k = easeOut((t - e.start) / 0.6);
    return `<div class="endcard" style="opacity:${k}"><div class="et">EL TÚNEL</div><div class="ea">Ernesto Sabato</div><div class="ename">Fahad Siyab · 1° Medio A</div>
      <div class="ebye">¡Nos vemos en el próximo libro!</div></div>`; },
};

let lastHTML = '';
window.__renderAt = (t) => {
  const html = E.events.filter((e) => t >= e.start && t < e.end).map((e) => R[e.type](e, t)).join('');
  if (html !== lastHTML) { root.innerHTML = html; lastHTML = html; }
  return html.length > 0;
};
/** Time ranges where anything is drawn (the recorder only captures these frames). */
window.__active = () => E.events.map((e) => [e.start, e.end]);
window.__duration = E.duration;
await document.fonts.ready;
window.__ready = true;
