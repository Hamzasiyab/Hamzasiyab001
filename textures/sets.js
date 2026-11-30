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

function banner(top, bottom) {
  const c = canvas(2048, 512), ctx = c.getContext('2d');
  RAINBOW.forEach((col, i) => { ctx.fillStyle = col; ctx.fillRect(0, i * 512 / 6, 2048, 512 / 6 + 1); });
  ctx.fillStyle = 'rgba(255,255,255,.9)'; ctx.fillRect(80, 70, 1888, 372);
  ctx.textAlign = 'center'; ctx.fillStyle = '#222';
  ctx.font = 'bold 120px Graduate'; ctx.fillText(top, 1024, 210);
  ctx.font = 'bold 150px Graduate'; ctx.fillText(bottom, 1024, 390);
  return c;
}
