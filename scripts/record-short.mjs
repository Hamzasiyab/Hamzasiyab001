// Render the 9:16 short frame-by-frame (headless Chromium) and encode MP4 with ffmpeg.
// Usage:
//   node scripts/record-short.mjs                     -> renders/short.mp4 (full length)
//   node scripts/record-short.mjs --stills 0.5,2.8    -> renders/stills/t0.50.png ...
//   node scripts/record-short.mjs --out renders/x.mp4 --fps 60 [--fresh]
//   --quality "scale=0.67&ao=0"   (see Stage flags in src/short/engine.js)
// Requires `npm run build` first (serves dist/ via vite preview).
import { createRequire } from 'node:module';
import { spawn, execFileSync } from 'node:child_process';
import { mkdirSync, rmSync, existsSync } from 'node:fs';
import { setTimeout as wait } from 'node:timers/promises';
const { chromium } = createRequire(import.meta.url)('playwright');

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const stills = opt('--stills');
const out = opt('--out', 'renders/short.mp4');
const PORT = Number(process.env.PORT || 4180);

const server = spawn('npx', ['vite', 'preview', '--port', String(PORT), '--strictPort', '--bypass-lock'], { stdio: 'ignore' });
await wait(1500);
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
page.on('pageerror', (e) => console.error('page error:', e.message));
await page.goto(`http://localhost:${PORT}/short.html?capture${opt('--quality', '') ? '&' + opt('--quality') : ''}`);
await page.waitForFunction(() => window.__ready === true, null, { timeout: 180000 });
await page.evaluate(() => document.fonts.ready);
const { duration, fps: defFps } = await page.evaluate(() => window.__short);
const fps = Number(opt('--fps', defFps));
const shot = (path) => page.screenshot({ path, clip: { x: 0, y: 0, width: 1080, height: 1920 } });

try {
  if (args.includes('--profile')) {   // time rendering vs. capture for a few frames
    for (const t of [0.5, 0.6, 0.7]) {
      let a = Date.now(); await page.evaluate((tt) => window.__renderAt(tt), t); const render = Date.now() - a;
      a = Date.now(); await page.screenshot({ path: '/tmp/_p.jpg', type: 'jpeg', quality: 92 }); const jpg = Date.now() - a;
      a = Date.now(); await shot('/tmp/_p.png'); const png = Date.now() - a;
      console.log({ render, png, jpg });
    }
  } else if (stills) {
    mkdirSync('renders/stills', { recursive: true });
    for (const t of stills.split(',').map(Number)) {
      await page.evaluate((tt) => window.__renderAt(tt), t);
      await shot(`renders/stills/t${t.toFixed(2)}.png`);
      console.log(`✓ renders/stills/t${t.toFixed(2)}.png`);
    }
  } else {
    const tmp = 'renders/.frames-short';
    // frames already on disk are kept (resume an interrupted render; pass --fresh to start over)
    if (args.includes('--fresh')) rmSync(tmp, { recursive: true, force: true });
    mkdirSync(tmp, { recursive: true });
    const n = Math.round(duration * fps), t0 = Date.now();
    for (let i = 0; i < n; i++) {
      const file = `${tmp}/${String(i).padStart(4, '0')}.png`;
      if (existsSync(file)) continue;
      await page.evaluate((tt) => window.__renderAt(tt), i / fps);
      await shot(file);
      if (i % 10 === 0) console.log(`frame ${i}/${n}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
    }
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(fps), '-i', `${tmp}/%04d.png`,
      '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out]);
    rmSync(tmp, { recursive: true, force: true });
    console.log(`✓ ${out}`);
  }
} finally {
  await browser.close();
  server.kill();
}
