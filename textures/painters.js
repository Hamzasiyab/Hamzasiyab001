/*
 * Texture painters — run inside a browser page (Canvas 2D) by scripts/make-textures.mjs.
 * Every painter returns a canvas. Atlases for box-shaped body parts use a 4x2 grid of
 * square tiles that blender/lib/uv.py maps onto the box faces:
 *
 *   row 0:  front | back | +X side | -X side
 *   row 1:  top   | bottom | (unused) | (unused)
 *
 * Tile (0,0) top edge = top of the body part. "front" is the side the character faces.
 */

// ------------------------------------------------------------------ helpers
function canvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return c;
}
function rng(seed) {
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}
// value noise
function makeNoise(seed = 1) {
  const r = rng(seed);
  const N = 256, perm = new Uint8Array(512), vals = new Float32Array(N);
  for (let i = 0; i < N; i++) { perm[i] = i; vals[i] = r(); }
  for (let i = N - 1; i > 0; i--) { const j = (r() * (i + 1)) | 0; [perm[i], perm[j]] = [perm[j], perm[i]]; }
  for (let i = 0; i < N; i++) perm[i + N] = perm[i];
  const lerp = (a, b, t) => a + (b - a) * t;
  const fade = (t) => t * t * (3 - 2 * t);
  const v = (x, y) => vals[perm[(perm[x & 255] + y) & 255]];
  const n2 = (x, y) => {
    const xi = Math.floor(x), yi = Math.floor(y), xf = fade(x - xi), yf = fade(y - yi);
    return lerp(lerp(v(xi, yi), v(xi + 1, yi), xf), lerp(v(xi, yi + 1), v(xi + 1, yi + 1), xf), yf);
  };
  return (x, y, oct = 4) => {
    let a = 0, amp = 0.5, f = 1, norm = 0;
    for (let o = 0; o < oct; o++) { a += n2(x * f, y * f) * amp; norm += amp; amp *= 0.5; f *= 2; }
    return a / norm;
  };
}
function hex(c) {
  const h = c.replace('#', '');
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
}
/** Fill a region with a colour modulated by noise (fabric / paint / denim). */
function noiseFill(ctx, x0, y0, w, h, color, { scale = 0.02, amount = 0.18, seed = 1, oct = 5, stretch = 1, speck = 0, speckSeed = 7 } = {}) {
  // paint offscreen, then drawImage — unlike putImageData this honours the transform and clip
  const off = canvas(w, h), octx = off.getContext('2d');
  const img = octx.createImageData(w, h);
  const n = makeNoise(seed), r = rng(speckSeed);
  const [cr, cg, cb] = hex(color);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    let k = 1 + (n((x0 + x) * scale, (y0 + y) * scale * stretch, oct) - 0.5) * 2 * amount;
    if (speck && r() < speck) k += (r() - 0.3) * 0.6;
    const i = (y * w + x) * 4;
    img.data[i] = Math.min(255, cr * k); img.data[i + 1] = Math.min(255, cg * k); img.data[i + 2] = Math.min(255, cb * k); img.data[i + 3] = 255;
  }
  octx.putImageData(img, 0, 0);
  ctx.drawImage(off, x0, y0);
}
function star(ctx, cx, cy, R, r) {
  ctx.beginPath();
  for (let i = 0; i < 10; i++) {
    const a = -Math.PI / 2 + i * Math.PI / 5, rad = i % 2 ? r : R;
    ctx.lineTo(cx + Math.cos(a) * rad, cy + Math.sin(a) * rad);
  }
  ctx.closePath();
}
const T = 512; // atlas tile size
function atlas(tiles) {
  const c = canvas(T * 4, T * 2), ctx = c.getContext('2d');
  const pos = { front: [0, 0], back: [1, 0], px: [2, 0], nx: [3, 0], top: [0, 1], bottom: [1, 1] };
  for (const [name, fn] of Object.entries(tiles)) {
    const [col, row] = pos[name];
    ctx.save();
    ctx.translate(col * T, row * T);
    ctx.beginPath(); ctx.rect(0, 0, T, T); ctx.clip();
    fn(ctx, col * T, row * T);
    ctx.restore();
  }
  return c;
}
/** Soft darkening near a tile's edges — fakes the ambient occlusion of a fabric fold. */
function edgeShade(ctx, amount = 0.25) {
  const g = ctx.createRadialGradient(T / 2, T / 2, T * 0.35, T / 2, T / 2, T * 0.75);
  g.addColorStop(0, 'rgba(0,0,0,0)');
  g.addColorStop(1, `rgba(0,0,0,${amount})`);
  ctx.fillStyle = g; ctx.fillRect(0, 0, T, T);
}
/** Draw a seam (stitched line) */
function seam(ctx, pts, color = 'rgba(0,0,0,.35)', w = 3, dash = [10, 7]) {
  ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = w; ctx.setLineDash(dash);
  ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.stroke(); ctx.restore();
}

// ------------------------------------------------------------------ faces
/*
 * Head UV = planar front projection of the head's bounding box: the face texture's
 * full width = head width, full height = head height. The back of the head samples
 * the top-left pixel, so the whole texture is filled with skin first.
 */
const FACE = 1024;
function faceBase(skin) {
  const c = canvas(FACE, FACE), ctx = c.getContext('2d');
  noiseFill(ctx, 0, 0, FACE, FACE, skin, { scale: 0.01, amount: 0.035, seed: 11, oct: 3 });
  ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  // features are authored at 1x; enlarge them about the face centre (references use big, bold features)
  ctx.translate(512, 540); ctx.scale(1.22, 1.22); ctx.translate(-512, -540);
  return [c, ctx];
}
function eye(ctx, cx, cy, rx, ry, { pupil = 0.32, px = 0, py = 0, lid = 0, line = 9 } = {}) {
  ctx.save();
  ctx.beginPath(); ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
  ctx.fillStyle = '#fbfbf7'; ctx.fill();
  ctx.clip();
  ctx.fillStyle = '#121212';
  ctx.beginPath(); ctx.ellipse(cx + px * rx, cy + py * ry, rx * pupil, rx * pupil * 1.05, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(255,255,255,.9)';
  ctx.beginPath(); ctx.arc(cx + px * rx - rx * pupil * 0.35, cy + py * ry - rx * pupil * 0.4, rx * pupil * 0.28, 0, Math.PI * 2); ctx.fill();
  if (lid) { // heavy upper lid (tired / annoyed look)
    ctx.fillStyle = ctx.__skin || '#d9b48b';
    ctx.fillRect(cx - rx * 1.2, cy - ry * 1.2, rx * 2.4, ry * 2.4 * lid * 0.5);
  }
  ctx.restore();
  ctx.lineWidth = line; ctx.strokeStyle = '#141414';
  ctx.beginPath(); ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2); ctx.stroke();
  if (lid) {
    ctx.beginPath(); ctx.moveTo(cx - rx * 1.05, cy - ry + ry * 2 * lid * 0.5); ctx.lineTo(cx + rx * 1.05, cy - ry + ry * 2 * lid * 0.5); ctx.stroke();
  }
}
function brow(ctx, x1, y1, x2, y2, bend = 0, w = 22) {
  ctx.lineWidth = w; ctx.strokeStyle = '#1a1410';
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.quadraticCurveTo((x1 + x2) / 2, (y1 + y2) / 2 - bend, x2, y2); ctx.stroke();
}
function bag(ctx, cx, cy, w) {
  ctx.lineWidth = 5; ctx.strokeStyle = 'rgba(40,25,15,.55)';
  ctx.beginPath(); ctx.arc(cx, cy - w * 0.9, w, Math.PI * 0.25, Math.PI * 0.75); ctx.stroke();
}

const FACES = {
  // annoyed / tired — default for the boy
  annoyed(skin) {
    const [c, ctx] = faceBase(skin); ctx.__skin = skin;
    const ey = 470;
    eye(ctx, 405, ey, 62, 40, { pupil: 0.3, lid: 0.55, px: 0.05 });
    eye(ctx, 619, ey, 62, 40, { pupil: 0.3, lid: 0.55, px: 0.05 });
    bag(ctx, 405, ey + 80, 46); bag(ctx, 619, ey + 80, 46);
    brow(ctx, 330, 385, 470, 410, -6); brow(ctx, 554, 410, 694, 385, -6);
    ctx.lineWidth = 9; ctx.strokeStyle = '#141414';
    ctx.beginPath(); ctx.moveTo(470, 690); ctx.quadraticCurveTo(512, 676, 556, 690); ctx.stroke();
    return c;
  },
  // shocked — wide eyes, tiny pupils, small open mouth
  shock(skin) {
    const [c, ctx] = faceBase(skin);
    const ey = 455;
    eye(ctx, 400, ey, 70, 62, { pupil: 0.18 });
    eye(ctx, 624, ey, 70, 62, { pupil: 0.18 });
    bag(ctx, 400, ey + 95, 50); bag(ctx, 624, ey + 95, 50);
    brow(ctx, 330, 355, 465, 345, 22); brow(ctx, 559, 345, 694, 355, 22);
    ctx.fillStyle = '#2a0f0c'; ctx.strokeStyle = '#141414'; ctx.lineWidth = 8;
    ctx.beginPath(); ctx.ellipse(512, 700, 30, 38, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    return c;
  },
  // blank stare — wide eyes, pinprick pupils, flat mouth, dark bags (creepy)
  stare(skin) {
    const [c, ctx] = faceBase(skin);
    const ey = 465;
    eye(ctx, 405, ey, 64, 56, { pupil: 0.15 });
    eye(ctx, 619, ey, 64, 56, { pupil: 0.15 });
    ctx.lineWidth = 7; ctx.strokeStyle = 'rgba(30,15,10,.6)';
    for (const x of [405, 619]) {
      ctx.beginPath(); ctx.arc(x, ey + 10, 82, Math.PI * 0.2, Math.PI * 0.8); ctx.stroke();
    }
    brow(ctx, 335, 375, 470, 382, 4, 14); brow(ctx, 554, 382, 689, 375, 4, 14);
    ctx.lineWidth = 9; ctx.strokeStyle = '#141414';
    ctx.beginPath(); ctx.moveTo(462, 690); ctx.lineTo(562, 686); ctx.stroke();
    return c;
  },
  // happy grin with closed eyes
  grin(skin) {
    const [c, ctx] = faceBase(skin);
    ctx.lineWidth = 12; ctx.strokeStyle = '#141414';
    for (const x of [405, 619]) { ctx.beginPath(); ctx.arc(x, 490, 52, Math.PI * 1.15, Math.PI * 1.85); ctx.stroke(); }
    brow(ctx, 345, 380, 465, 370, 18, 14); brow(ctx, 559, 370, 679, 380, 18, 14);
    ctx.beginPath(); ctx.moveTo(400, 620); ctx.quadraticCurveTo(512, 610, 624, 620); ctx.quadraticCurveTo(512, 790, 400, 620);
    ctx.fillStyle = '#fff'; ctx.fill(); ctx.lineWidth = 10; ctx.stroke();
    ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(410, 650); ctx.quadraticCurveTo(512, 665, 614, 650); ctx.stroke();
    return c;
  },
};

// ------------------------------------------------------------------ clothing atlases
const BOY = { skin: '#e6c39a', jersey: '#1f4d2e', stripe: '#eef0ea', denim: '#1e2a44', shoe: '#c9c9cf' };
const GIRL = { skin: '#c4844f', top: '#2347b8', denim: '#8fa9c4', shoe: '#151515' };

function boyTorso() {
  const fabric = (ctx, ox, oy, seed) => {
    noiseFill(ctx, 0, 0, T, T, BOY.jersey, { scale: 0.012, amount: 0.22, seed, oct: 6, speck: 0.03 });
  };
  const neck = (ctx) => { // ribbed collar + skin
    ctx.fillStyle = BOY.skin;
    ctx.beginPath(); ctx.ellipse(T / 2, -10, 92, 70, 0, 0, Math.PI); ctx.fill();
    ctx.lineWidth = 16; ctx.strokeStyle = '#173d24';
    ctx.beginPath(); ctx.ellipse(T / 2, -10, 100, 78, 0, 0, Math.PI); ctx.stroke();
    ctx.lineWidth = 4; ctx.strokeStyle = BOY.stripe;
    ctx.beginPath(); ctx.ellipse(T / 2, -10, 110, 88, 0, 0, Math.PI); ctx.stroke();
  };
  const number = (ctx, txt, y, size) => {
    ctx.font = `${size}px Graduate`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.lineJoin = 'round';
    ctx.lineWidth = 26; ctx.strokeStyle = BOY.stripe; ctx.strokeText(txt, T / 2, y);
    ctx.lineWidth = 12; ctx.strokeStyle = '#0f2817'; ctx.strokeText(txt, T / 2, y);
    ctx.fillStyle = BOY.stripe; ctx.fillText(txt, T / 2, y);
    ctx.lineWidth = 3; ctx.strokeStyle = '#9aa29a'; ctx.strokeText(txt, T / 2, y);
  };
  const hem = (ctx) => { ctx.fillStyle = 'rgba(0,0,0,.18)'; ctx.fillRect(0, T - 26, T, 26); seam(ctx, [[0, T - 30], [T, T - 30]]); };
  return atlas({
    front(ctx) {
      fabric(ctx, 0, 0, 3); neck(ctx);
      ctx.fillStyle = BOY.stripe;
      star(ctx, 195, 175, 38, 16); ctx.fill(); star(ctx, 317, 175, 38, 16); ctx.fill();
      number(ctx, '23', 330, 210);
      hem(ctx); edgeShade(ctx, 0.28);
    },
    back(ctx) { fabric(ctx, 0, 0, 4); number(ctx, '23', 290, 250); hem(ctx); edgeShade(ctx, 0.28); },
    px(ctx) { fabric(ctx, 0, 0, 5); seam(ctx, [[T / 2, 0], [T / 2, T]]); hem(ctx); edgeShade(ctx, 0.3); },
    nx(ctx) { fabric(ctx, 0, 0, 6); seam(ctx, [[T / 2, 0], [T / 2, T]]); hem(ctx); edgeShade(ctx, 0.3); },
    top(ctx) {
      fabric(ctx, 0, 0, 7);
      ctx.fillStyle = BOY.skin; ctx.beginPath(); ctx.ellipse(T / 2, T / 2, 120, 150, 0, 0, Math.PI * 2); ctx.fill();
    },
    bottom(ctx) { fabric(ctx, 0, 0, 8); },
  });
}
function boyArm() {
  const side = (seed) => (ctx) => {
    noiseFill(ctx, 0, 0, T, T, BOY.skin, { scale: 0.01, amount: 0.04, seed: 20 + seed, oct: 3 });
    const sleeve = T * 0.5;
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, T, sleeve); ctx.clip();
    noiseFill(ctx, 0, 0, T, sleeve, BOY.jersey, { scale: 0.012, amount: 0.22, seed: 30 + seed, oct: 6, speck: 0.03 });
    ctx.restore();
    ctx.fillStyle = BOY.stripe; ctx.fillRect(0, sleeve - 88, T, 16); ctx.fillRect(0, sleeve - 60, T, 16);
    ctx.fillStyle = 'rgba(0,0,0,.22)'; ctx.fillRect(0, sleeve - 14, T, 14);
    ctx.fillStyle = 'rgba(0,0,0,.12)'; ctx.fillRect(0, sleeve, T, 18); // sleeve shadow on skin
    edgeShade(ctx, 0.22);
  };
  return atlas({
    front: side(1), back: side(2), px: side(3), nx: side(4),
    top(ctx) { noiseFill(ctx, 0, 0, T, T, BOY.jersey, { scale: 0.012, amount: 0.22, seed: 40, oct: 6 }); },
    bottom(ctx) { noiseFill(ctx, 0, 0, T, T, BOY.skin, { scale: 0.01, amount: 0.04, seed: 41, oct: 3 }); },
  });
}
function boyLeg() {
  const side = (seed, front) => (ctx) => {
    const shorts = T * 0.56, shoe = T * 0.8;
    noiseFill(ctx, 0, 0, T, T, BOY.skin, { scale: 0.01, amount: 0.04, seed: 50 + seed, oct: 3 });
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, T, shorts); ctx.clip();
    noiseFill(ctx, 0, 0, T, shorts, BOY.denim, { scale: 0.03, amount: 0.25, seed: 60 + seed, oct: 6, stretch: 0.15, speck: 0.06 });
    ctx.restore();
    if (front) { // pocket + fly seams
      seam(ctx, [[40, 0], [140, 110]], 'rgba(200,170,110,.6)');
      seam(ctx, [[T - 40, 0], [T - 140, 110]], 'rgba(200,170,110,.6)');
    }
    seam(ctx, [[0, shorts - 22], [T, shorts - 22]], 'rgba(200,170,110,.6)');
    ctx.fillStyle = 'rgba(0,0,0,.18)'; ctx.fillRect(0, shorts, T, 16);
    // sneaker
    ctx.save(); ctx.beginPath(); ctx.rect(0, shoe, T, T - shoe); ctx.clip();
    noiseFill(ctx, 0, shoe, T, T - shoe, BOY.shoe, { scale: 0.04, amount: 0.12, seed: 70 + seed, oct: 4 });
    ctx.restore();
    ctx.fillStyle = '#efefef'; ctx.fillRect(0, T - 34, T, 34);
    ctx.fillStyle = '#7d7f88'; ctx.fillRect(0, T - 38, T, 5);
    ctx.strokeStyle = '#8f9099'; ctx.lineWidth = 5;
    if (front) for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.moveTo(190, shoe + 18 + i * 18); ctx.lineTo(322, shoe + 18 + i * 18); ctx.stroke(); }
    else { ctx.beginPath(); ctx.moveTo(60, T - 60); ctx.quadraticCurveTo(T / 2, shoe + 10, T - 60, T - 60); ctx.stroke(); }
    edgeShade(ctx, 0.22);
  };
  return atlas({
    front: side(1, true), back: side(2), px: side(3), nx: side(4),
    top(ctx) { noiseFill(ctx, 0, 0, T, T, BOY.denim, { scale: 0.03, amount: 0.25, seed: 80, oct: 6 }); },
    bottom(ctx) { ctx.fillStyle = '#5b5d66'; ctx.fillRect(0, 0, T, T); },
  });
}

function girlTorso() {
  const fabric = (ctx, seed) => noiseFill(ctx, 0, 0, T, T, GIRL.top, { scale: 0.02, amount: 0.2, seed, oct: 5, speck: 0.22, speckSeed: seed + 3 });
  const neck = (ctx) => {
    ctx.fillStyle = GIRL.skin;
    ctx.beginPath(); ctx.ellipse(T / 2, -20, 150, 120, 0, 0, Math.PI); ctx.fill();
    ctx.lineWidth = 6; ctx.strokeStyle = 'rgba(10,20,70,.6)';
    ctx.beginPath(); ctx.ellipse(T / 2, -20, 150, 120, 0, 0, Math.PI); ctx.stroke();
  };
  return atlas({
    front(ctx) { fabric(ctx, 101); neck(ctx); edgeShade(ctx, 0.3); },
    back(ctx) { fabric(ctx, 102); edgeShade(ctx, 0.3); },
    px(ctx) { fabric(ctx, 103); edgeShade(ctx, 0.3); },
    nx(ctx) { fabric(ctx, 104); edgeShade(ctx, 0.3); },
    top(ctx) { fabric(ctx, 105); ctx.fillStyle = GIRL.skin; ctx.beginPath(); ctx.ellipse(T / 2, T / 2, 150, 170, 0, 0, Math.PI * 2); ctx.fill(); },
    bottom(ctx) { fabric(ctx, 106); },
  });
}
function girlArm() {
  const side = (seed) => (ctx) => {
    noiseFill(ctx, 0, 0, T, T, GIRL.skin, { scale: 0.01, amount: 0.05, seed: 110 + seed, oct: 3 });
    const sl = T * 0.28;
    ctx.save(); ctx.beginPath();
    ctx.moveTo(0, 0); ctx.lineTo(T, 0); ctx.lineTo(T, sl);
    for (let x = T; x >= 0; x -= T / 6) ctx.quadraticCurveTo(x - T / 12, sl + 26, x - T / 6, sl); // ruffle edge
    ctx.closePath(); ctx.clip();
    noiseFill(ctx, 0, 0, T, sl + 30, GIRL.top, { scale: 0.02, amount: 0.2, seed: 120 + seed, oct: 5, speck: 0.22 });
    ctx.restore();
    edgeShade(ctx, 0.22);
  };
  return atlas({
    front: side(1), back: side(2), px: side(3), nx: side(4),
    top(ctx) { noiseFill(ctx, 0, 0, T, T, GIRL.top, { scale: 0.02, amount: 0.2, seed: 130, speck: 0.2 }); },
    bottom(ctx) { noiseFill(ctx, 0, 0, T, T, GIRL.skin, { scale: 0.01, amount: 0.05, seed: 131, oct: 3 }); },
  });
}
function girlLeg() {
  const side = (seed) => (ctx) => {
    const shorts = T * 0.34, shoe = T * 0.9;
    noiseFill(ctx, 0, 0, T, T, GIRL.skin, { scale: 0.01, amount: 0.05, seed: 140 + seed, oct: 3 });
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, T, shorts); ctx.clip();
    noiseFill(ctx, 0, 0, T, shorts, GIRL.denim, { scale: 0.03, amount: 0.25, seed: 150 + seed, oct: 6, stretch: 0.15, speck: 0.08 });
    ctx.restore();
    const r = rng(seed); ctx.strokeStyle = '#dfe6ee'; ctx.lineWidth = 3; // frayed hem
    for (let x = 0; x < T; x += 6) { ctx.beginPath(); ctx.moveTo(x, shorts - 6); ctx.lineTo(x + (r() - 0.5) * 6, shorts + 6 + r() * 18); ctx.stroke(); }
    ctx.fillStyle = GIRL.shoe; ctx.fillRect(0, shoe, T, T - shoe);
    ctx.fillStyle = '#3a3a3a'; ctx.fillRect(0, T - 12, T, 12);
    edgeShade(ctx, 0.22);
  };
  return atlas({
    front: side(1), back: side(2), px: side(3), nx: side(4),
    top(ctx) { noiseFill(ctx, 0, 0, T, T, GIRL.denim, { scale: 0.03, amount: 0.25, seed: 160 }); },
    bottom(ctx) { ctx.fillStyle = '#222'; ctx.fillRect(0, 0, T, T); },
  });
}
// hair: soft vertical streaks so the clumps catch light like the references
function hair(base, seed) {
  const c = canvas(512, 512), ctx = c.getContext('2d');
  noiseFill(ctx, 0, 0, 512, 512, base, { scale: 0.05, amount: 0.35, seed, oct: 5, stretch: 0.06 });
  return c;
}

// ------------------------------------------------------------------ environment
function woodFloor() {
  const S = 2048, c = canvas(S, S), ctx = c.getContext('2d');
  const r = rng(5), n = makeNoise(9);
  const plankW = 128;
  const img = ctx.createImageData(S, S);
  const tones = ['#b8743d', '#c9844a', '#a9672f', '#d39158', '#bf7a41', '#b06c36'];
  for (let p = 0; p < S / plankW; p++) {
    // each plank row is split into boards of random length
    let y = -Math.floor(r() * 600);
    while (y < S) {
      const len = 500 + Math.floor(r() * 700);
      const [cr, cg, cb] = hex(tones[(r() * tones.length) | 0]);
      const seedX = r() * 1000, seedY = r() * 1000;
      for (let yy = Math.max(0, y); yy < Math.min(S, y + len); yy++) {
        for (let xx = p * plankW; xx < (p + 1) * plankW; xx++) {
          const lx = xx - p * plankW;
          const grain = n(seedX + lx * 0.09 + n(yy * 0.004, lx * 0.02, 2) * 6, seedY + yy * 0.004, 5);
          const ring = 0.5 + 0.5 * Math.sin(grain * 40);
          let k = 0.82 + grain * 0.3 + ring * 0.07;
          if (lx < 3 || yy - y < 3) k *= 0.45;                   // gaps between boards
          if (lx > plankW - 4) k *= 0.8;                          // bevel shade
          const i = (yy * S + xx) * 4;
          img.data[i] = Math.min(255, cr * k); img.data[i + 1] = Math.min(255, cg * k); img.data[i + 2] = Math.min(255, cb * k); img.data[i + 3] = 255;
        }
      }
      y += len;
    }
  }
  ctx.putImageData(img, 0, 0);
  return c;
}
function paint(color, seed = 3) { // matte wall paint with faint roller texture
  const c = canvas(1024, 1024), ctx = c.getContext('2d');
  noiseFill(ctx, 0, 0, 1024, 1024, color, { scale: 0.004, amount: 0.05, seed, oct: 6, speck: 0.02 });
  return c;
}
function fabricTile(color, seed, opts = {}) {
  const c = canvas(1024, 1024), ctx = c.getContext('2d');
  noiseFill(ctx, 0, 0, 1024, 1024, color, { scale: 0.01, amount: 0.18, seed, oct: 6, ...opts });
  return c;
}
function plaid() { // duvet cover
  const c = canvas(1024, 1024), ctx = c.getContext('2d');
  noiseFill(ctx, 0, 0, 1024, 1024, '#2c3e6b', { scale: 0.01, amount: 0.15, seed: 31, oct: 5 });
  ctx.globalAlpha = 0.35;
  for (let i = 0; i < 1024; i += 128) {
    ctx.fillStyle = '#d9d2c3'; ctx.fillRect(i + 40, 0, 26, 1024); ctx.fillRect(0, i + 40, 1024, 26);
    ctx.fillStyle = '#8a2c2c'; ctx.fillRect(i + 90, 0, 10, 1024); ctx.fillRect(0, i + 90, 1024, 10);
  }
  ctx.globalAlpha = 1;
  return c;
}
function rug() {
  const c = canvas(1024, 1024), ctx = c.getContext('2d');
  noiseFill(ctx, 0, 0, 1024, 1024, '#7d2f2b', { scale: 0.03, amount: 0.2, seed: 41, oct: 5, speck: 0.15 });
  ctx.strokeStyle = '#d8c39a'; ctx.lineWidth = 26; ctx.strokeRect(70, 70, 884, 884);
  ctx.strokeStyle = '#2f3f5f'; ctx.lineWidth = 14; ctx.strokeRect(120, 120, 784, 784);
  ctx.fillStyle = '#d8c39a';
  ctx.save(); ctx.translate(512, 512); ctx.rotate(Math.PI / 4); ctx.fillRect(-150, -150, 300, 300); ctx.restore();
  ctx.fillStyle = '#7d2f2b';
  ctx.save(); ctx.translate(512, 512); ctx.rotate(Math.PI / 4); ctx.fillRect(-100, -100, 200, 200); ctx.restore();
  return c;
}
function poster() { // framed painting: dusk mountains
  const c = canvas(768, 1024), ctx = c.getContext('2d');
  const g = ctx.createLinearGradient(0, 0, 0, 1024);
  g.addColorStop(0, '#26355e'); g.addColorStop(0.55, '#e48b5a'); g.addColorStop(1, '#f4c27c');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 768, 1024);
  ctx.fillStyle = '#fff2c4'; ctx.beginPath(); ctx.arc(520, 520, 70, 0, Math.PI * 2); ctx.fill();
  const ridge = (y0, col, seed) => {
    const n = makeNoise(seed); ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(0, 1024);
    for (let x = 0; x <= 768; x += 8) ctx.lineTo(x, y0 - n(x * 0.006, seed, 4) * 260);
    ctx.lineTo(768, 1024); ctx.fill();
  };
  ridge(760, '#7a4a5e', 1); ridge(880, '#3e2c45', 2); ridge(1000, '#1c1626', 3);
  return c;
}
function nightSky() { // seen through the window
  const c = canvas(1024, 1024), ctx = c.getContext('2d');
  const g = ctx.createLinearGradient(0, 0, 0, 1024);
  g.addColorStop(0, '#060b1d'); g.addColorStop(0.6, '#1b2a55'); g.addColorStop(1, '#3a3f6a');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 1024, 1024);
  const r = rng(77);
  for (let i = 0; i < 140; i++) { ctx.fillStyle = `rgba(255,255,255,${0.3 + r() * 0.6})`; ctx.fillRect(r() * 1024, r() * 600, 2, 2); }
  ctx.fillStyle = '#f3f0d8'; ctx.shadowColor = '#cfd8ff'; ctx.shadowBlur = 60;
  ctx.beginPath(); ctx.arc(760, 220, 60, 0, Math.PI * 2); ctx.fill(); ctx.shadowBlur = 0;
  // neighbour house silhouettes + lit windows
  ctx.fillStyle = '#0b0e18';
  const houses = [[0, 720, 300], [280, 760, 260], [520, 700, 280], [790, 740, 260]];
  for (const [x, y, w] of houses) {
    ctx.beginPath(); ctx.moveTo(x, 1024); ctx.lineTo(x, y); ctx.lineTo(x + w / 2, y - 120); ctx.lineTo(x + w, y); ctx.lineTo(x + w, 1024); ctx.fill();
  }
  ctx.fillStyle = '#ffc56b';
  for (const [x, y] of [[60, 800], [180, 800], [360, 830], [600, 780], [700, 780], [860, 820]]) ctx.fillRect(x, y, 46, 56);
  // tree
  ctx.fillStyle = '#05070d';
  for (let i = 0; i < 9; i++) { ctx.beginPath(); ctx.arc(130 + r() * 140, 560 + r() * 160, 70 + r() * 40, 0, Math.PI * 2); ctx.fill(); }
  return c;
}

window.PAINTERS = {
  // characters
  boy_face_annoyed: () => FACES.annoyed(BOY.skin),
  boy_face_shock: () => FACES.shock(BOY.skin),
  boy_face_grin: () => FACES.grin(BOY.skin),
  girl_face_stare: () => FACES.stare(GIRL.skin),
  girl_face_grin: () => FACES.grin(GIRL.skin),
  boy_torso: boyTorso, boy_arm: boyArm, boy_leg: boyLeg,
  girl_torso: girlTorso, girl_arm: girlArm, girl_leg: girlLeg,
  hair_brown: () => hair('#5a2f1a', 201),
  hair_auburn: () => hair('#6b3418', 202),
  // environment
  wood_floor: woodFloor,
  wall_blue: () => paint('#b4cbe0', 3),
  wall_hall: () => paint('#a89f8f', 4),
  paint_white: () => paint('#f1f1ec', 5),
  wood_dark: () => fabricTile('#5a3a22', 51, { scale: 0.004, stretch: 12, amount: 0.3 }),
  wood_chair: () => fabricTile('#a5551f', 52, { scale: 0.004, stretch: 12, amount: 0.3 }),
  cushion: () => fabricTile('#a8bf2e', 53, { amount: 0.14 }),
  duvet: plaid,
  pillow: () => fabricTile('#e9e4d8', 54, { amount: 0.08 }),
  rug, poster, night_sky: nightSky,
};
