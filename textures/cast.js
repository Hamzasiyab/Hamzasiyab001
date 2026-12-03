/*
 * Episode cast: every character is a small spec → clothing atlases + a face set.
 * Loaded after painters.js (reuses its helpers). Adds entries to window.PAINTERS:
 *   <id>_torso, <id>_arm, <id>_leg            4x2 box atlases (see painters.js)
 *   <id>_face_<expr>, <id>_face_<expr>_talk    head decals; _talk = mouth open (lip-sync)
 * Add a character by adding a spec to CAST.
 */

// ------------------------------------------------------------------ faces
const EXPRS = ['neutral', 'happy', 'shock', 'angry', 'annoyed', 'smug'];

function brow2(ctx, x1, y1, x2, y2, bend, w, color) {
  ctx.lineWidth = w; ctx.strokeStyle = color; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.quadraticCurveTo((x1 + x2) / 2, (y1 + y2) / 2 - bend, x2, y2); ctx.stroke();
}

function mouth(ctx, expr, open, f) {
  const ink = '#141414', inside = '#3a1210', tongue = '#c0505a';
  ctx.lineWidth = 9; ctx.strokeStyle = ink; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  const y = 690;
  if (f.lips) { ctx.strokeStyle = f.lips; ctx.lineWidth = 12; }
  const openShape = (w, h, dy = 0, teeth = false) => {
    ctx.beginPath(); ctx.ellipse(512, y + dy, w, h, 0, 0, Math.PI * 2);
    ctx.fillStyle = inside; ctx.fill();
    ctx.save(); ctx.clip();
    ctx.fillStyle = tongue; ctx.beginPath(); ctx.ellipse(512, y + dy + h * 0.8, w * 0.7, h * 0.55, 0, 0, Math.PI * 2); ctx.fill();
    if (teeth) { ctx.fillStyle = '#fff'; ctx.fillRect(512 - w, y + dy - h, w * 2, h * 0.38); }
    ctx.restore();
    ctx.beginPath(); ctx.ellipse(512, y + dy, w, h, 0, 0, Math.PI * 2);   // outline the lips, not the tongue
    ctx.strokeStyle = f.lips || ink; ctx.lineWidth = f.lips ? 11 : 8; ctx.stroke();
  };
  switch (expr) {
    case 'happy':
      if (open) {
        ctx.beginPath(); ctx.moveTo(432, y - 25); ctx.quadraticCurveTo(512, y - 35, 592, y - 25); ctx.quadraticCurveTo(512, y + 90, 432, y - 25);
        ctx.fillStyle = inside; ctx.fill(); ctx.save(); ctx.clip();
        ctx.fillStyle = '#fff'; ctx.fillRect(420, y - 40, 190, 34); ctx.fillStyle = tongue; ctx.beginPath(); ctx.ellipse(512, y + 55, 50, 26, 0, 0, Math.PI * 2); ctx.fill();
        ctx.restore();
        ctx.beginPath(); ctx.moveTo(432, y - 25); ctx.quadraticCurveTo(512, y - 35, 592, y - 25); ctx.quadraticCurveTo(512, y + 90, 432, y - 25);
        ctx.stroke();
      } else { ctx.beginPath(); ctx.moveTo(445, y - 18); ctx.quadraticCurveTo(512, y + 40, 579, y - 18); ctx.stroke(); }
      break;
    case 'shock':
      openShape(open ? 44 : 26, open ? 60 : 34, 10);
      break;
    case 'angry':
      if (open) openShape(72, 46, 10, true);
      else { ctx.beginPath(); ctx.moveTo(448, y + 12); ctx.quadraticCurveTo(512, y - 22, 576, y + 12); ctx.stroke(); }
      break;
    case 'smug':
      if (open) openShape(46, 26, 0, true);
      else { ctx.beginPath(); ctx.moveTo(452, y + 4); ctx.quadraticCurveTo(530, y + 14, 586, y - 22); ctx.stroke(); }
      break;
    case 'annoyed':
      if (open) openShape(34, 24, 6);
      else { ctx.beginPath(); ctx.moveTo(468, y + 4); ctx.quadraticCurveTo(512, y - 8, 556, y + 4); ctx.stroke(); }
      break;
    default: // neutral
      if (open) openShape(38, 28, 4);
      else { ctx.beginPath(); ctx.moveTo(462, y); ctx.quadraticCurveTo(512, y + 14, 562, y); ctx.stroke(); }
  }
}

function drawFace(f, expr, open) {
  const [c, ctx] = faceBase(f.skin); ctx.__skin = f.skin;
  const ey = 465, ex = [405, 619];
  const browC = f.brow || '#1a1410';
  // eyes
  if (expr === 'happy' && !f.openHappy) {
    ctx.lineWidth = 12; ctx.strokeStyle = '#141414';
    for (const x of ex) { ctx.beginPath(); ctx.arc(x, ey + 25, 50, Math.PI * 1.15, Math.PI * 1.85); ctx.stroke(); }
  } else {
    const o = {
      neutral: [60, 54, 0.34, 0], shock: [70, 64, 0.18, 0], angry: [58, 46, 0.32, 0.25],
      annoyed: [62, 42, 0.3, 0.55], smug: [60, 44, 0.32, 0.45], happy: [60, 54, 0.34, 0],
    }[expr];
    for (const x of ex) eye(ctx, x, ey, o[0], o[1], { pupil: o[2], lid: o[3] });
    if (f.lashes) {
      ctx.lineWidth = 7; ctx.strokeStyle = '#141414';
      for (const [x, s] of [[ex[0] - o[0], -1], [ex[1] + o[0], 1]]) {
        ctx.beginPath(); ctx.moveTo(x - s * 6, ey - 8); ctx.lineTo(x + s * 22, ey - 30); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(x - s * 14, ey - 26); ctx.lineTo(x + s * 8, ey - 52); ctx.stroke();
      }
    }
    if (f.bags || expr === 'annoyed') for (const x of ex) bag(ctx, x, ey + 82, 46);
  }
  // brows
  const bw = f.browW || 20;
  const B = {
    neutral: [[330, 380, 470, 378, 10], [554, 378, 694, 380, 10]],
    happy: [[335, 372, 470, 368, 22], [554, 368, 689, 372, 22]],
    shock: [[330, 345, 465, 335, 24], [559, 335, 694, 345, 24]],
    angry: [[335, 370, 478, 412, -4], [546, 412, 689, 370, -4]],
    annoyed: [[330, 392, 470, 410, -6], [554, 410, 694, 392, -6]],
    smug: [[330, 395, 470, 400, 2], [554, 372, 694, 350, 18]],
  }[expr];
  for (const b of B) brow2(ctx, b[0], b[1], b[2], b[3], b[4], bw, browC);
  if (f.freckles) {
    ctx.fillStyle = 'rgba(120,60,30,.45)';
    for (const [x, y] of [[360, 580], [390, 600], [420, 575], [604, 575], [634, 600], [664, 580]]) { ctx.beginPath(); ctx.arc(x, y, 7, 0, 7); ctx.fill(); }
  }
  if (f.blush) {
    ctx.fillStyle = 'rgba(230,90,110,.22)';
    for (const x of [380, 644]) { ctx.beginPath(); ctx.ellipse(x, 600, 48, 26, 0, 0, 7); ctx.fill(); }
  }
  if (f.beard) { // stubble / beard around the jaw + mustache
    ctx.fillStyle = f.beard;
    ctx.globalAlpha = 0.85;
    ctx.beginPath(); ctx.moveTo(330, 600); ctx.quadraticCurveTo(512, 900, 694, 600); ctx.lineTo(694, 640);
    ctx.quadraticCurveTo(512, 960, 330, 640); ctx.fill();
    ctx.beginPath(); ctx.ellipse(470, 648, 60, 20, 0.15, 0, 7); ctx.ellipse(554, 648, 60, 20, -0.15, 0, 7); ctx.fill();
    ctx.globalAlpha = 1;
  }
  mouth(ctx, expr, open, f);
  if (f.shades) { // round dark glasses (Allende is blind)
    ctx.fillStyle = '#101014'; ctx.strokeStyle = '#2a2a2e'; ctx.lineWidth = 12;
    for (const x of ex) { ctx.beginPath(); ctx.arc(x, ey, 86, 0, 7); ctx.fill(); ctx.stroke(); }
    ctx.beginPath(); ctx.moveTo(491, ey - 6); ctx.quadraticCurveTo(512, ey - 22, 533, ey - 6); ctx.stroke();
    ctx.fillStyle = 'rgba(255,255,255,.25)'; for (const x of ex) { ctx.beginPath(); ctx.ellipse(x - 30, ey - 34, 22, 12, -0.5, 0, 7); ctx.fill(); }
  }
  if (f.mustache) { ctx.fillStyle = f.mustache; ctx.beginPath(); ctx.ellipse(482, 650, 46, 14, 0.2, 0, 7); ctx.ellipse(542, 650, 46, 14, -0.2, 0, 7); ctx.fill(); }
  if (f.glasses) { // thick frames over the eyes
    ctx.lineWidth = 16; ctx.strokeStyle = f.glasses;
    for (const x of ex) { ctx.beginPath(); ctx.roundRect(x - 88, ey - 70, 176, 140, 34); ctx.stroke(); }
    ctx.beginPath(); ctx.moveTo(493, ey - 10); ctx.quadraticCurveTo(512, ey - 24, 531, ey - 10); ctx.stroke();
  }
  return c;
}

// ------------------------------------------------------------------ outfits
function fab(ctx, color, seed, kind = 'cotton', x = 0, y = 0, w = T, h = T) {
  const k = {
    cotton: { scale: 0.012, amount: 0.2, oct: 6, speck: 0.03 },
    denim: { scale: 0.03, amount: 0.25, oct: 6, stretch: 0.15, speck: 0.06 },
    knit: { scale: 0.05, amount: 0.22, oct: 4, stretch: 0.4, speck: 0.05 },
    suit: { scale: 0.01, amount: 0.12, oct: 5, speck: 0.01 },
    skin: { scale: 0.01, amount: 0.04, oct: 3 },
  }[kind];
  noiseFill(ctx, x, y, w, h, color, { ...k, seed });
}

function outfitTorso(s) {
  const top = s.top, seed = s.seed || 1;
  const neckline = (ctx, deep = false) => {
    ctx.fillStyle = s.skin;
    ctx.beginPath(); ctx.ellipse(T / 2, -10, deep ? 130 : 95, deep ? 120 : 72, 0, 0, Math.PI); ctx.fill();
    ctx.lineWidth = 10; ctx.strokeStyle = 'rgba(0,0,0,.25)';
    ctx.beginPath(); ctx.ellipse(T / 2, -10, deep ? 130 : 95, deep ? 120 : 72, 0, 0, Math.PI); ctx.stroke();
  };
  const hem = (ctx) => { ctx.fillStyle = 'rgba(0,0,0,.16)'; ctx.fillRect(0, T - 24, T, 24); seam(ctx, [[0, T - 28], [T, T - 28]]); };
  const front = (ctx) => {
    if (top.type === 'suit') {
      fab(ctx, top.color, seed, 'suit');
      ctx.fillStyle = '#f4f4f0'; ctx.beginPath(); ctx.moveTo(T / 2 - 90, 0); ctx.lineTo(T / 2, 260); ctx.lineTo(T / 2 + 90, 0); ctx.fill();
      ctx.fillStyle = top.tie || '#b3202a'; ctx.beginPath();
      ctx.moveTo(T / 2 - 22, 18); ctx.lineTo(T / 2 + 22, 18); ctx.lineTo(T / 2 + 30, 230); ctx.lineTo(T / 2, 270); ctx.lineTo(T / 2 - 30, 230); ctx.fill();
      ctx.strokeStyle = 'rgba(255,255,255,.12)'; ctx.lineWidth = 6;
      ctx.beginPath(); ctx.moveTo(T / 2 - 90, 0); ctx.lineTo(T / 2 - 10, 300); ctx.moveTo(T / 2 + 90, 0); ctx.lineTo(T / 2 + 10, 300); ctx.stroke();
      ctx.fillStyle = '#222'; for (const y of [330, 410]) { ctx.beginPath(); ctx.arc(T / 2, y, 11, 0, 7); ctx.fill(); }
      if (top.sash) { // rainbow mayor sash, shoulder to hip
        const cols = ['#e53935', '#fb8c00', '#fdd835', '#43a047', '#1e88e5', '#8e24aa'];
        ctx.save(); ctx.translate(T / 2, T / 2); ctx.rotate(-0.75);
        cols.forEach((c, i) => { ctx.fillStyle = c; ctx.fillRect(-420, -60 + i * 20, 840, 20); });
        ctx.restore();
      }
      return;
    }
    fab(ctx, top.color, seed, top.type === 'cardigan' ? 'knit' : 'cotton');
    if (top.type === 'hoodie') {
      neckline(ctx);
      ctx.strokeStyle = 'rgba(0,0,0,.25)'; ctx.lineWidth = 6;
      ctx.beginPath(); ctx.moveTo(110, 300); ctx.lineTo(150, 440); ctx.lineTo(362, 440); ctx.lineTo(402, 300); ctx.closePath(); ctx.stroke();
      ctx.strokeStyle = '#eee'; ctx.lineWidth = 6;
      ctx.beginPath(); ctx.moveTo(220, 60); ctx.lineTo(214, 180); ctx.moveTo(292, 60); ctx.lineTo(298, 180); ctx.stroke();
    } else if (top.type === 'cardigan') {
      fab(ctx, top.under, seed + 5, 'cotton', T / 2 - 70, 0, 140, T);
      neckline(ctx);
      ctx.strokeStyle = 'rgba(0,0,0,.3)'; ctx.lineWidth = 5;
      ctx.beginPath(); ctx.moveTo(T / 2 - 70, 0); ctx.lineTo(T / 2 - 70, T); ctx.moveTo(T / 2 + 70, 0); ctx.lineTo(T / 2 + 70, T); ctx.stroke();
      ctx.fillStyle = '#f2e6d0'; for (const y of [150, 260, 370]) { ctx.beginPath(); ctx.arc(T / 2 + 92, y, 12, 0, 7); ctx.fill(); }
    } else if (top.type === 'polo') {
      ctx.fillStyle = s.skin; ctx.beginPath(); ctx.moveTo(T / 2 - 60, 0); ctx.lineTo(T / 2, 110); ctx.lineTo(T / 2 + 60, 0); ctx.fill();
      ctx.fillStyle = top.collar || '#f4f4f0';
      ctx.beginPath(); ctx.moveTo(T / 2 - 130, 0); ctx.lineTo(T / 2 - 60, 0); ctx.lineTo(T / 2 - 10, 90); ctx.lineTo(T / 2 - 120, 60); ctx.fill();
      ctx.beginPath(); ctx.moveTo(T / 2 + 130, 0); ctx.lineTo(T / 2 + 60, 0); ctx.lineTo(T / 2 + 10, 90); ctx.lineTo(T / 2 + 120, 60); ctx.fill();
      ctx.fillStyle = '#eee'; for (const y of [140, 190]) { ctx.beginPath(); ctx.arc(T / 2, y, 9, 0, 7); ctx.fill(); }
    } else { // tee
      neckline(ctx, top.scoop);
    }
    if (top.print === 'burst') { // big star-burst graphic
      ctx.save(); ctx.translate(T / 2, 300);
      ctx.fillStyle = top.printColor || '#e53935'; star(ctx, 0, 0, 150, 70); ctx.fill();
      ctx.fillStyle = '#fdd835'; star(ctx, 0, 0, 80, 36); ctx.fill(); ctx.restore();
    } else if (top.print === 'heart') {
      ctx.fillStyle = top.printColor || '#fff'; ctx.save(); ctx.translate(T / 2, 280); ctx.beginPath();
      ctx.moveTo(0, 60); ctx.bezierCurveTo(-120, -20, -60, -110, 0, -40); ctx.bezierCurveTo(60, -110, 120, -20, 0, 60); ctx.fill(); ctx.restore();
    } else if (top.print === 'stripes') {
      ctx.fillStyle = top.printColor || '#fff'; for (const y of [250, 300, 350]) ctx.fillRect(0, y, T, 18);
    } else if (top.print === 'text') {
      ctx.font = 'bold 84px Graduate'; ctx.textAlign = 'center'; ctx.fillStyle = top.printColor || '#fff'; ctx.fillText(top.text, T / 2, 320);
    }
    hem(ctx);
  };
  const plain = (n) => (ctx) => {
    fab(ctx, top.color, seed + n, top.type === 'suit' ? 'suit' : top.type === 'cardigan' ? 'knit' : 'cotton');
    if (top.type !== 'suit') hem(ctx);
  };
  return atlas({
    front: (ctx) => { front(ctx); edgeShade(ctx, 0.28); },
    back: (ctx) => { plain(2)(ctx); if (top.type === 'hoodie') { ctx.strokeStyle = 'rgba(0,0,0,.25)'; ctx.lineWidth = 6; ctx.beginPath(); ctx.arc(T / 2, -40, 170, 0.2, Math.PI - 0.2); ctx.stroke(); } edgeShade(ctx, 0.28); },
    px: (ctx) => { plain(3)(ctx); edgeShade(ctx, 0.3); },
    nx: (ctx) => { plain(4)(ctx); edgeShade(ctx, 0.3); },
    top: (ctx) => { plain(5)(ctx); ctx.fillStyle = s.skin; ctx.beginPath(); ctx.ellipse(T / 2, T / 2, 120, 150, 0, 0, 7); ctx.fill(); },
    bottom: plain(6),
  });
}

function outfitArm(s) {
  const top = s.top, seed = (s.seed || 1) + 20;
  const long = ['hoodie', 'cardigan', 'suit'].includes(top.type) || top.long;
  const side = (n) => (ctx) => {
    fab(ctx, s.skin, seed + n, 'skin');
    const sleeve = long ? T * 0.86 : T * 0.42;
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, T, sleeve); ctx.clip();
    fab(ctx, top.color, seed + n, top.type === 'suit' ? 'suit' : top.type === 'cardigan' ? 'knit' : 'cotton', 0, 0, T, sleeve);
    ctx.restore();
    if (top.type === 'suit') { ctx.fillStyle = '#f4f4f0'; ctx.fillRect(0, sleeve - 22, T, 22); }
    else if (long) { ctx.fillStyle = 'rgba(0,0,0,.22)'; ctx.fillRect(0, sleeve - 36, T, 36); }
    else { ctx.fillStyle = 'rgba(0,0,0,.2)'; ctx.fillRect(0, sleeve - 14, T, 14); }
    ctx.fillStyle = 'rgba(0,0,0,.12)'; ctx.fillRect(0, sleeve, T, 14);
    if (top.sleeveStripe) { ctx.fillStyle = top.sleeveStripe; ctx.fillRect(0, sleeve - 70, T, 14); ctx.fillRect(0, sleeve - 46, T, 14); }
    edgeShade(ctx, 0.22);
  };
  return atlas({
    front: side(1), back: side(2), px: side(3), nx: side(4),
    top: (ctx) => fab(ctx, top.color, seed + 9, top.type === 'suit' ? 'suit' : 'cotton'),
    bottom: (ctx) => fab(ctx, s.skin, seed + 10, 'skin'),
  });
}

function outfitLeg(s) {
  const b = s.bottom, seed = (s.seed || 1) + 40;
  const kind = b.type === 'suit' ? 'suit' : b.type === 'khaki' ? 'cotton' : 'denim';
  const side = (n, front) => (ctx) => {
    const pantsEnd = b.type === 'shorts' ? T * 0.55 : T * 0.86;
    fab(ctx, s.skin, seed + n, 'skin');
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, T, pantsEnd); ctx.clip();
    fab(ctx, b.color, seed + n, kind, 0, 0, T, pantsEnd);
    ctx.restore();
    if (front && b.type !== 'suit') {
      seam(ctx, [[40, 0], [140, 110]], b.type === 'khaki' ? 'rgba(0,0,0,.25)' : 'rgba(200,170,110,.6)');
      seam(ctx, [[T - 40, 0], [T - 140, 110]], b.type === 'khaki' ? 'rgba(0,0,0,.25)' : 'rgba(200,170,110,.6)');
    }
    if (b.type === 'suit') { ctx.strokeStyle = 'rgba(255,255,255,.08)'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(T / 2, 0); ctx.lineTo(T / 2, pantsEnd); ctx.stroke(); }
    ctx.fillStyle = 'rgba(0,0,0,.18)'; ctx.fillRect(0, pantsEnd - 10, T, 10);
    // shoes
    const shoeTop = T * 0.86;
    ctx.fillStyle = s.shoes || '#2a2a2a'; ctx.fillRect(0, shoeTop, T, T - shoeTop);
    ctx.fillStyle = s.sole || '#efefef'; ctx.fillRect(0, T - 22, T, 22);
    edgeShade(ctx, 0.22);
  };
  return atlas({
    front: side(1, true), back: side(2), px: side(3), nx: side(4),
    top: (ctx) => fab(ctx, b.color, seed + 9, kind),
    bottom: (ctx) => { ctx.fillStyle = s.sole || '#444'; ctx.fillRect(0, 0, T, T); },
  });
}

// ------------------------------------------------------------------ the cast
// hair: style is built in Blender (blender/build_cast.py); colour comes from hair_<colour>.png
const CAST = {
  // Alex keeps his exact outfit (boy_torso/arm/leg) — only his face set is generated here
  alex: { skin: '#e6c39a', face: { bags: true }, keepOutfit: 'boy' },
  mum: { skin: '#eab995', seed: 3, face: { lashes: true, lips: '#b84a5e', blush: true, brow: '#5a3020' },
    top: { type: 'cardigan', color: '#c9577a', under: '#f3eee2' }, bottom: { type: 'jeans', color: '#3d5f92' }, shoes: '#6b4a36', sole: '#d8d0c4' },
  dad: { skin: '#e2b48c', seed: 5, face: { beard: 'rgba(70,45,30,.35)', brow: '#3a2416', glasses: '#2b2b2b' },
    top: { type: 'polo', color: '#3e7d6a', collar: '#3e7d6a' }, bottom: { type: 'khaki', color: '#b59a72' }, shoes: '#4a3424', sole: '#3a2a1c' },
  mayor: { skin: '#dcae88', seed: 7, face: { glasses: '#1c1c1c', brow: '#777', bags: true },
    top: { type: 'suit', color: '#1d1f26', tie: '#c62828', sash: true }, bottom: { type: 'suit', color: '#1d1f26' }, shoes: '#0f0f0f', sole: '#0f0f0f' },
  emily: { skin: '#f1cba8', seed: 9, face: { lashes: true, blush: true, lips: '#d0607a', brow: '#a8743a' },
    top: { type: 'hoodie', color: '#f08bb4' }, bottom: { type: 'jeans', color: '#e9e6ef' }, shoes: '#ffffff', sole: '#f06292' },
  student: { skin: '#f0c9a4', seed: 11, face: { brow: '#5a3a20' },
    top: { type: 'tee', color: '#f4f4f2', print: 'burst', printColor: '#e53935' }, bottom: { type: 'jeans', color: '#2c3e66' }, shoes: '#c62828' },
  student1: { skin: '#8d5a3b', seed: 13, face: { lashes: true, brow: '#1a120c' },
    top: { type: 'tee', color: '#f6c445', print: 'heart', printColor: '#ffffff', scoop: true }, bottom: { type: 'shorts', color: '#5b7fae' }, shoes: '#f4f4f4' },
  student2: { skin: '#d9a77c', seed: 15, face: { freckles: true, brow: '#7a3b1a' },
    top: { type: 'hoodie', color: '#4f6b3a' }, bottom: { type: 'jeans', color: '#2a2a33' }, shoes: '#222', sole: '#fff' },
  neighbour: { skin: '#e8bc96', seed: 17, face: { beard: 'rgba(110,70,40,.9)', brow: '#6b4226' },
    top: { type: 'polo', color: '#2f5fa8', collar: '#ffffff' }, bottom: { type: 'khaki', color: '#8f7d5c' }, shoes: '#5a3e2a', sole: '#2a1e14' },
  // El túnel (1946): Castel, María and gallery visitors (hats are built in Blender)
  castel: { skin: '#e3b991', seed: 41, face: { brow: '#16100c', browW: 26, bags: true },
    top: { type: 'suit', color: '#1e1c1c', tie: '#0e0e10' }, bottom: { type: 'suit', color: '#1a1818' }, shoes: '#111', sole: '#111' },
  maria: { skin: '#efc9a6', seed: 43, face: { lashes: true, lips: '#8c2a34', brow: '#3a2014' },
    top: { type: 'cardigan', color: '#7a1f26', under: '#efe3d0', long: true }, bottom: { type: 'suit', color: '#2a2224' }, shoes: '#1a1a1a', sole: '#1a1a1a' },
  allende: { skin: '#e2b896', seed: 55, face: { shades: true, brow: '#777' },
    top: { type: 'suit', color: '#3d3a36', tie: '#2a2a30' }, bottom: { type: 'suit', color: '#34312e' }, shoes: '#111', sole: '#111' },
  hunter: { skin: '#e9c09c', seed: 57, face: { brow: '#3a2414', beard: 'rgba(60,35,20,.0)', mustache: '#3a2414' },
    top: { type: 'suit', color: '#6b5a3e', tie: '#7a2a24' }, bottom: { type: 'suit', color: '#5a4a33' }, shoes: '#3a2416', sole: '#3a2416' },
  visitorA: { skin: '#e8be98', seed: 45, face: { brow: '#444' },
    top: { type: 'suit', color: '#22242a', tie: '#111' }, bottom: { type: 'suit', color: '#1e2026' }, shoes: '#111', sole: '#111' },
  visitorB: { skin: '#f0cfb2', seed: 47, face: { lashes: true, lips: '#9a3a48', brow: '#3a2418' },
    top: { type: 'suit', color: '#3a4f86', tie: '#f1efe8' }, bottom: { type: 'suit', color: '#2a3555' }, shoes: '#1a1a1a', sole: '#1a1a1a' },
  visitorC: { skin: '#dcae88', seed: 49, face: { brow: '#222', beard: 'rgba(40,30,20,.3)' },
    top: { type: 'suit', color: '#2b2622', tie: '#5b1e22' }, bottom: { type: 'suit', color: '#25201c' }, shoes: '#111', sole: '#111' },
  visitorD: { skin: '#f0c9a8', seed: 51, face: { lashes: true, lips: '#7a2a34', brow: '#2a1a12' },
    top: { type: 'cardigan', color: '#2a2a30', under: '#d8d0c0', long: true }, bottom: { type: 'suit', color: '#1f1f24' }, shoes: '#1a1a1a', sole: '#1a1a1a' },
  visitorE: { skin: '#c99670', seed: 53, face: { glasses: '#222', brow: '#333' },
    top: { type: 'suit', color: '#3a3a3e', tie: '#2a2a2e' }, bottom: { type: 'suit', color: '#303034' }, shoes: '#111', sole: '#111' },
  // background extras (townsfolk / couples / crowd)
  extra1: { skin: '#f0c4a0', seed: 21, face: {}, top: { type: 'tee', color: '#7e57c2', print: 'stripes', printColor: '#fff' }, bottom: { type: 'jeans', color: '#33415c' } },
  extra2: { skin: '#a86b45', seed: 23, face: { beard: 'rgba(30,20,15,.8)' }, top: { type: 'hoodie', color: '#e0e0e0' }, bottom: { type: 'jeans', color: '#1f2b44' } },
  extra3: { skin: '#e8b48e', seed: 25, face: { lashes: true, lips: '#c2185b' }, top: { type: 'tee', color: '#26a69a', scoop: true }, bottom: { type: 'jeans', color: '#e8e3d8' }, shoes: '#c97b4a' },
  extra4: { skin: '#5e3a26', seed: 27, face: { lashes: true }, top: { type: 'cardigan', color: '#ffb74d', under: '#fff' }, bottom: { type: 'khaki', color: '#3e3e46' } },
  extra5: { skin: '#f2d0b0', seed: 29, face: { glasses: '#6d4c41' }, top: { type: 'polo', color: '#c62828', collar: '#c62828' }, bottom: { type: 'shorts', color: '#d8c8a8' } },
  extra6: { skin: '#c68d62', seed: 31, face: {}, top: { type: 'tee', color: '#1565c0', print: 'text', text: 'PRIDE', printColor: '#fdd835' }, bottom: { type: 'jeans', color: '#24324f' } },
};

for (const [id, spec] of Object.entries(CAST)) {
  const exprs = spec.exprs || EXPRS;
  for (const e of exprs) {
    window.PAINTERS[`${id}_face_${e}`] = () => drawFace({ skin: spec.skin, ...spec.face }, e, false);
    window.PAINTERS[`${id}_face_${e}_talk`] = () => drawFace({ skin: spec.skin, ...spec.face }, e, true);
  }
  if (spec.keepOutfit) continue;
  window.PAINTERS[`${id}_torso`] = () => outfitTorso(spec);
  window.PAINTERS[`${id}_arm`] = () => outfitArm(spec);
  window.PAINTERS[`${id}_leg`] = () => outfitLeg(spec);
}
window.PAINTERS.hair_black = () => hair('#1d1714', 203);
window.PAINTERS.hair_blonde = () => hair('#c99a4a', 204);
window.PAINTERS.hair_grey = () => hair('#8c8c8c', 205);
window.PAINTERS.hair_dark = () => hair('#3b2417', 206);
window.PAINTERS.cap_red = () => fabricTile('#c62828', 61, { amount: 0.12 });
window.CAST_IDS = Object.keys(CAST);
