/* Set textures for the episode (town street, school hallway, town hall, home). Loaded after painters.js. */
const RAINBOW = ['#e53935', '#fb8c00', '#fdd835', '#43a047', '#1e88e5', '#8e24aa'];

function grid(ctx, S, n, color, w) {
  ctx.strokeStyle = color; ctx.lineWidth = w;
  for (let i = 0; i <= n; i++) {
    const p = (i * S) / n;
    ctx.beginPath(); ctx.moveTo(p, 0); ctx.lineTo(p, S); ctx.moveTo(0, p); ctx.lineTo(S, p); ctx.stroke();
  }
}
function tile(color, seed, o = {}) { const c = canvas(1024, 1024); noiseFill(c.getContext('2d'), 0, 0, 1024, 1024, color, { seed, ...o }); return c; }

Object.assign(window.PAINTERS, {
  grass: () => tile('#5f9e3f', 301, { scale: 0.05, amount: 0.3, oct: 6, speck: 0.25 }),
  asphalt: () => tile('#47494f', 302, { scale: 0.08, amount: 0.22, oct: 5, speck: 0.35 }),
  concrete: () => { const c = tile('#c9c6bf', 303, { scale: 0.02, amount: 0.12, speck: 0.15 }); grid(c.getContext('2d'), 1024, 2, 'rgba(0,0,0,.25)', 6); return c; },
  plaza: () => { const c = tile('#d9cdb6', 304, { scale: 0.03, amount: 0.16, speck: 0.1 }); grid(c.getContext('2d'), 1024, 4, 'rgba(90,70,50,.35)', 5); return c; },
  roof: () => {
    const c = tile('#3b3f4a', 305, { scale: 0.03, amount: 0.2 }), ctx = c.getContext('2d');
    ctx.strokeStyle = 'rgba(0,0,0,.45)'; ctx.lineWidth = 6;
    for (let y = 0; y < 1024; y += 64) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(1024, y); ctx.stroke();
      for (let x = (y / 64) % 2 ? 0 : 64; x < 1024; x += 128) { ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y + 64); ctx.stroke(); }
    }
    return c;
  },
  ...Object.fromEntries([['blue', '#8fb3d9'], ['yellow', '#ecd58f'], ['white', '#eeebe3'], ['sage', '#a9bf9a'], ['pink', '#e7a9b8']].map(([n, col], i) => [
    `siding_${n}`, () => {
      const c = tile(col, 310 + i, { scale: 0.01, amount: 0.06 }), ctx = c.getContext('2d');
      for (let y = 0; y < 1024; y += 48) { ctx.fillStyle = 'rgba(0,0,0,.16)'; ctx.fillRect(0, y + 40, 1024, 8); ctx.fillStyle = 'rgba(255,255,255,.12)'; ctx.fillRect(0, y, 1024, 5); }
      return c;
    }])),
  school_floor: () => {
    const c = tile('#cfd2d4', 320, { scale: 0.02, amount: 0.1, speck: 0.3 }), ctx = c.getContext('2d');
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) if ((i + j) % 2) { ctx.fillStyle = 'rgba(70,80,90,.12)'; ctx.fillRect(i * 256, j * 256, 256, 256); }
    grid(ctx, 1024, 4, 'rgba(60,60,60,.3)', 4); return c;
  },
  lockers: () => { // 4 lockers per texture width, full height
    const c = tile('#b8322e', 321, { scale: 0.015, amount: 0.1 }), ctx = c.getContext('2d');
    for (let i = 0; i < 4; i++) {
      const x = i * 256;
      ctx.fillStyle = 'rgba(0,0,0,.4)'; ctx.fillRect(x, 0, 8, 1024);
      ctx.fillStyle = 'rgba(255,255,255,.12)'; ctx.fillRect(x + 8, 0, 6, 1024);
      for (let v = 0; v < 6; v++) { ctx.fillStyle = 'rgba(0,0,0,.45)'; ctx.fillRect(x + 70, 80 + v * 26, 116, 10); }
      ctx.fillStyle = '#c9c9c9'; ctx.fillRect(x + 200, 470, 18, 90);
      ctx.fillStyle = 'rgba(0,0,0,.35)'; ctx.fillRect(x + 90, 880, 76, 14);
    }
    return c;
  },
  wall_cream: () => paint('#efe6d2', 322),
  wall_hallgreen: () => paint('#c8d8c0', 323),
  wood_panel: () => tile('#8a5a34', 324, { scale: 0.004, stretch: 12, amount: 0.3 }),
  curtain: () => {
    const c = tile('#8c1c24', 325, { scale: 0.006, amount: 0.15 }), ctx = c.getContext('2d');
    for (let x = 0; x < 1024; x += 64) { const g = ctx.createLinearGradient(x, 0, x + 64, 0); g.addColorStop(0, 'rgba(0,0,0,.35)'); g.addColorStop(0.5, 'rgba(255,255,255,.08)'); g.addColorStop(1, 'rgba(0,0,0,.35)'); ctx.fillStyle = g; ctx.fillRect(x, 0, 64, 1024); }
    return c;
  },
  rainbow_flag: () => { const c = canvas(768, 512), ctx = c.getContext('2d'); RAINBOW.forEach((col, i) => { ctx.fillStyle = col; ctx.fillRect(0, i * 512 / 6, 768, 512 / 6 + 1); }); return c; },
  banner_town: () => banner('WELCOME TO THE', 'HAPPIEST TOWN IN THE WORLD'),
  banner_hall: () => banner('EMERGENCY', 'TOWN MEETING'),
  banner_school: () => banner('PRIDE', 'WEEK!'),
  tv_screen: () => { // cartoon on the telly
    const c = canvas(1024, 576), ctx = c.getContext('2d');
    const g = ctx.createLinearGradient(0, 0, 0, 576); g.addColorStop(0, '#6ec6ff'); g.addColorStop(1, '#bdf0ff'); ctx.fillStyle = g; ctx.fillRect(0, 0, 1024, 576);
    ctx.fillStyle = '#7cc04f'; ctx.fillRect(0, 420, 1024, 156);
    ctx.fillStyle = '#fff59d'; ctx.beginPath(); ctx.arc(820, 110, 60, 0, 7); ctx.fill();
    ctx.fillStyle = '#ff7043'; ctx.fillRect(380, 260, 140, 160); ctx.fillStyle = '#ffe0b2'; ctx.fillRect(400, 190, 100, 80);
    return c;
  },
  sky_day: () => {
    const c = canvas(1024, 1024), ctx = c.getContext('2d');
    const g = ctx.createLinearGradient(0, 0, 0, 1024); g.addColorStop(0, '#4f93e0'); g.addColorStop(0.7, '#a9d2f5'); g.addColorStop(1, '#e3f1fb');
    ctx.fillStyle = g; ctx.fillRect(0, 0, 1024, 1024);
    const r = rng(9);
    for (let i = 0; i < 9; i++) { // soft clouds
      const x = r() * 1024, y = 120 + r() * 420;
      ctx.fillStyle = 'rgba(255,255,255,.75)';
      for (let k = 0; k < 6; k++) { ctx.beginPath(); ctx.arc(x + k * 34 - 90, y + Math.sin(k) * 14, 40 + r() * 26, 0, 7); ctx.fill(); }
    }
    return c;
  },
});

// ---- El túnel: gallery paintings + tunnel stone
function oil(ctx, w, h, seed) { // canvas-like texture over a painting
  const n = makeNoise(seed), img = ctx.getImageData(0, 0, w, h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const k = 1 + (n(x * 0.05, y * 0.05, 3) - 0.5) * 0.18 + ((x + y) % 4 === 0 ? -0.03 : 0);
    const i = (y * w + x) * 4; img.data[i] *= k; img.data[i + 1] *= k; img.data[i + 2] *= k;
  }
  ctx.putImageData(img, 0, 0);
}
function strokes(ctx, w, h, seed, count, size, sample) {
  // dab short brush strokes whose colour is sampled from the underpainting (impressionist look)
  const r = rng(seed), src = ctx.getImageData(0, 0, w, h).data;
  for (let i = 0; i < count; i++) {
    const x = r() * w, y = r() * h, k = ((y | 0) * w + (x | 0)) * 4;
    const j = () => (r() - 0.5) * 40;
    ctx.fillStyle = `rgb(${src[k] + j()},${src[k + 1] + j()},${src[k + 2] + j()})`;
    ctx.save(); ctx.translate(x, y); ctx.rotate(r() * 0.8 - 0.4 + (sample || 0));
    ctx.beginPath(); ctx.ellipse(0, 0, size * (0.6 + r()), size * 0.35, 0, 0, 7); ctx.fill(); ctx.restore();
  }
}
function crowdPainting(seed, bg, palette, w = 1024, h = 768) { // colourful figures in a park / salon
  const c = canvas(w, h), ctx = c.getContext('2d'), r = rng(seed);
  const g = ctx.createLinearGradient(0, 0, 0, h); g.addColorStop(0, bg[0]); g.addColorStop(1, bg[1]); ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
  for (let i = 0; i < 14; i++) {
    const x = r() * w, y = h * (0.45 + r() * 0.4), s = 40 + r() * 50;
    ctx.fillStyle = palette[(r() * palette.length) | 0]; ctx.beginPath(); ctx.moveTo(x - s, y + s * 3); ctx.quadraticCurveTo(x, y - s * 0.5, x + s, y + s * 3); ctx.fill();
    ctx.fillStyle = '#e8c09a'; ctx.beginPath(); ctx.arc(x, y - s * 0.3, s * 0.4, 0, 7); ctx.fill();
    if (r() < 0.6) { ctx.fillStyle = palette[(r() * palette.length) | 0]; ctx.beginPath(); ctx.ellipse(x, y - s * 0.65, s * 0.7, s * 0.18, 0, 0, 7); ctx.fill(); }
  }
  strokes(ctx, w, h, seed + 1, 9000, 9); oil(ctx, w, h, seed + 2);
  return c;
}
Object.assign(window.PAINTERS, {
  painting_e: () => crowdPainting(81, ['#7fa7c9', '#d9c38f'], ['#f2f0e8', '#c63b3b', '#2f5fa8', '#e7b23a', '#2a2a2a']),
  painting_f: () => crowdPainting(82, ['#d98b4a', '#6b8f4a'], ['#f4e3c8', '#3a5fa0', '#a0283a', '#1e1e24']),
  painting_g: () => crowdPainting(83, ['#3f6e8f', '#e0b070'], ['#f6efe2', '#e35d4a', '#3a8a5a', '#f0c94a'], 768, 1024),
  salon_text: () => { // painted lettering on the gallery wall
    const c = canvas(1024, 768), ctx = c.getContext('2d');
    ctx.fillStyle = '#ece8df'; ctx.fillRect(0, 0, 1024, 768);
    noiseFill(ctx, 0, 0, 1024, 768, '#ece8df', { scale: 0.004, amount: 0.05, seed: 76, oct: 6 });
    ctx.fillStyle = '#2c2620'; ctx.textAlign = 'center'; ctx.font = '600 120px "EB Garamond", serif';
    ctx.fillText('SALÓN DE', 512, 250); ctx.fillText('PRIMAVERA', 512, 390); ctx.font = '600 150px "EB Garamond", serif'; ctx.fillText('1946', 512, 570);
    return c;
  },
  // "Maternidad": a mother with her child, and in the upper-left corner a small window
  // showing a lonely woman on a beach, looking at the sea (the detail only María notices)
  maternidad: () => {
    const c = canvas(1024, 1280), ctx = c.getContext('2d');
    const g = ctx.createLinearGradient(0, 0, 0, 1280); g.addColorStop(0, '#6b5a48'); g.addColorStop(1, '#3d3128');
    ctx.fillStyle = g; ctx.fillRect(0, 0, 1024, 1280);
    ctx.fillStyle = '#7d2f2b'; ctx.beginPath(); ctx.moveTo(300, 1280); ctx.quadraticCurveTo(560, 640, 820, 1280); ctx.fill();   // skirt
    ctx.fillStyle = '#c9a46c'; ctx.beginPath(); ctx.ellipse(560, 560, 110, 170, 0, 0, 7); ctx.fill();                          // torso
    ctx.fillStyle = '#e8c3a0'; ctx.beginPath(); ctx.arc(560, 360, 85, 0, 7); ctx.fill();                                         // head
    ctx.fillStyle = '#2a1c14'; ctx.beginPath(); ctx.arc(560, 330, 92, Math.PI, 0); ctx.fill();
    ctx.fillStyle = '#f2d6bc'; ctx.beginPath(); ctx.arc(520, 640, 62, 0, 7); ctx.fill();                                         // child
    ctx.fillStyle = '#e9e2d2'; ctx.beginPath(); ctx.ellipse(540, 740, 120, 70, 0.2, 0, 7); ctx.fill();
    // the window
    ctx.fillStyle = '#d8cbb0'; ctx.fillRect(70, 90, 300, 240);
    const sea = ctx.createLinearGradient(0, 100, 0, 320); sea.addColorStop(0, '#9fc3dd'); sea.addColorStop(0.5, '#4e7fa6'); sea.addColorStop(0.52, '#d9c79b'); sea.addColorStop(1, '#c9b384');
    ctx.fillStyle = sea; ctx.fillRect(86, 106, 268, 208);
    ctx.fillStyle = '#1d1d24'; ctx.fillRect(250, 222, 12, 46); ctx.beginPath(); ctx.arc(256, 214, 9, 0, 7); ctx.fill();               // lonely woman
    ctx.strokeStyle = '#3a2e24'; ctx.lineWidth = 10; ctx.strokeRect(80, 100, 280, 220);
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, 1024, 1280); ctx.rect(70, 90, 300, 240); ctx.clip('evenodd');
    strokes(ctx, 1024, 1280, 70, 14000, 10); ctx.restore();   // brushwork everywhere except the little window
    oil(ctx, 1024, 1280, 71);
    return c;
  },
  painting_a: () => { const c = canvas(1024, 768), ctx = c.getContext('2d'); // landscape
    const g = ctx.createLinearGradient(0, 0, 0, 768); g.addColorStop(0, '#e9b872'); g.addColorStop(1, '#a8603a'); ctx.fillStyle = g; ctx.fillRect(0, 0, 1024, 768);
    ctx.fillStyle = '#5b3a2a'; ctx.beginPath(); ctx.moveTo(0, 768); ctx.lineTo(0, 470); ctx.quadraticCurveTo(300, 360, 560, 500); ctx.quadraticCurveTo(800, 600, 1024, 430); ctx.lineTo(1024, 768); ctx.fill();
    oil(ctx, 1024, 768, 72); return c; },
  painting_b: () => { const c = canvas(768, 1024), ctx = c.getContext('2d'); // portrait
    ctx.fillStyle = '#26333d'; ctx.fillRect(0, 0, 768, 1024);
    ctx.fillStyle = '#c99a78'; ctx.beginPath(); ctx.ellipse(384, 420, 150, 200, 0, 0, 7); ctx.fill();
    ctx.fillStyle = '#1b1410'; ctx.beginPath(); ctx.ellipse(384, 300, 170, 120, 0, Math.PI, 0); ctx.fill();
    ctx.fillStyle = '#4a2028'; ctx.fillRect(170, 640, 430, 384);
    oil(ctx, 768, 1024, 73); return c; },
  painting_c: () => { const c = canvas(1024, 1024), ctx = c.getContext('2d'); // abstract
    ctx.fillStyle = '#ece4d4'; ctx.fillRect(0, 0, 1024, 1024);
    [['#b8322e', 120, 140, 420, 360], ['#2f4f8a', 520, 300, 380, 520], ['#e3b23c', 200, 600, 260, 300], ['#222', 90, 90, 840, 18]].forEach(([col, x, y, w, h]) => { ctx.fillStyle = col; ctx.fillRect(x, y, w, h); });
    oil(ctx, 1024, 1024, 74); return c; },
  painting_d: () => { const c = canvas(1024, 768), ctx = c.getContext('2d'); // night harbour
    ctx.fillStyle = '#18233a'; ctx.fillRect(0, 0, 1024, 768); ctx.fillStyle = '#f1e3a8'; ctx.beginPath(); ctx.arc(780, 160, 60, 0, 7); ctx.fill();
    ctx.fillStyle = '#0d1424'; ctx.fillRect(0, 480, 1024, 288); ctx.fillStyle = '#3a2a22'; ctx.fillRect(160, 380, 260, 110); ctx.fillRect(270, 250, 12, 140);
    oil(ctx, 1024, 768, 75); return c; },
  gallery_wall: () => paint('#ece8df', 76),
  tunnel_stone: () => {
    const c = tile('#4a4540', 77, { scale: 0.03, amount: 0.3, oct: 6, speck: 0.2 }), ctx = c.getContext('2d');
    ctx.strokeStyle = 'rgba(0,0,0,.55)'; ctx.lineWidth = 7;
    for (let y = 0; y < 1024; y += 96) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(1024, y); ctx.stroke();
      for (let x = (y / 96) % 2 ? 0 : 96; x < 1024; x += 192) { ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y + 96); ctx.stroke(); } }
    return c;
  },
});

function banner(top, bottom) {
  const c = canvas(2048, 512), ctx = c.getContext('2d');
  RAINBOW.forEach((col, i) => { ctx.fillStyle = col; ctx.fillRect(0, i * 512 / 6, 2048, 512 / 6 + 1); });
  ctx.fillStyle = 'rgba(255,255,255,.9)'; ctx.fillRect(80, 70, 1888, 372);
  ctx.textAlign = 'center'; ctx.fillStyle = '#222';
  ctx.font = 'bold 120px Graduate'; ctx.fillText(top, 1024, 210);
  ctx.font = 'bold 150px Graduate'; ctx.fillText(bottom, 1024, 390);
  return c;
}
