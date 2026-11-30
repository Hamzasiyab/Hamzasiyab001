// Render a 9:16 short or episode frame-by-frame (headless Chromium) and encode MP4 with ffmpeg.
// Usage:
//   node scripts/record-short.mjs                               -> renders/short.mp4 (short.html)
//   node scripts/record-short.mjs --page episode.html --out renders/ep.mp4 --workers 3 --quality "scale=0.45&…"
//   node scripts/record-short.mjs --stills 0.5,2.8              -> renders/stills/t0.50.png ...
//   --fps 30   --fresh (discard frames already on disk; by default an interrupted render resumes)
//   --landscape        16:9 (1920x1080) instead of 9:16
//   --audio file.wav   mux this audio track into the MP4
//   --profile          time rendering vs. capture for a few frames
// Quality flags (see Stage in src/short/engine.js): scale=0.45  msaa=0  ao=0  dof=0  bloom=0  shadows=pcf
// Requires `npm run build` first (serves dist/ via vite preview).
import { createRequire } from 'node:module';
import { spawn, execFileSync } from 'node:child_process';
import { mkdirSync, rmSync, existsSync } from 'node:fs';
import { setTimeout as wait } from 'node:timers/promises';
const { chromium } = createRequire(import.meta.url)('playwright');

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const stills = opt('--stills');
const pagePath = opt('--page', 'short.html');
const out = opt('--out', 'renders/short.mp4');
const workers = Number(opt('--workers', 1));
const quality = opt('--quality', '');
const PORT = Number(process.env.PORT || 4180);
const [VW, VH] = args.includes('--landscape') ? [1920, 1080] : [1080, 1920];
const url = `http://localhost:${PORT}/${pagePath}${pagePath.includes('?') ? '&' : '?'}capture${args.includes('--landscape') ? '&landscape' : ''}${quality ? '&' + quality : ''}`;

const server = spawn('npx', ['vite', 'preview', '--port', String(PORT), '--strictPort', '--bypass-lock'], { stdio: 'ignore' });
await wait(2500);
const browsers = [];
async function openPage() {   // one browser per worker: separate GPU processes render in parallel
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  browsers.push(b);
  const page = await b.newPage({ viewport: { width: VW, height: VH } });
  page.on('pageerror', (e) => console.error('page error:', e.message));
  await page.goto(url);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 600000 });
  await page.evaluate(() => document.fonts.ready);
  return page;
}
const shot = (page, path) => page.screenshot({ path, clip: { x: 0, y: 0, width: VW, height: VH },
  ...(path.endsWith('.jpg') ? { type: 'jpeg', quality: 92 } : {}) });

try {
  const page = await openPage();
  const { duration, fps: defFps } = await page.evaluate(() => window.__short);
  const fps = Number(opt('--fps', defFps));
  if (args.includes('--profile')) {
    for (const t of [0.5, 0.6, 0.7]) {
      let a = Date.now(); await page.evaluate((tt) => window.__renderAt(tt), t); const render = Date.now() - a;
      a = Date.now(); await shot(page, '/tmp/_p.jpg'); const jpg = Date.now() - a;
      console.log({ render, jpg });
    }
  } else if (stills) {
    mkdirSync('renders/stills', { recursive: true });
    for (const t of stills.split(',').map(Number)) {
      await page.evaluate((tt) => window.__renderAt(tt), t);
      await shot(page, `renders/stills/t${t.toFixed(2)}.png`);
      console.log(`✓ renders/stills/t${t.toFixed(2)}.png`);
    }
  } else {
    const tmp = `renders/.frames-${pagePath.replace(/\W+/g, '_')}`;
    if (args.includes('--fresh')) rmSync(tmp, { recursive: true, force: true });
    mkdirSync(tmp, { recursive: true });
    const n = Math.round(duration * fps), t0 = Date.now();
    const pages = [page, ...(await Promise.all(Array.from({ length: workers - 1 }, openPage)))];
    let done = 0;
    await Promise.all(pages.map(async (p, w) => {
      for (let i = w; i < n; i += workers) {
        const file = `${tmp}/${String(i).padStart(5, '0')}.jpg`;
        if (existsSync(file)) { done++; continue; }
        await p.evaluate((tt) => window.__renderAt(tt), i / fps);
        await shot(p, file);
        if (++done % 30 === 0) {
          const el = (Date.now() - t0) / 1000;
          console.log(`frame ${done}/${n}  ${el.toFixed(0)}s elapsed  ~${((el / done) * (n - done) / 60).toFixed(1)} min left`);
        }
      }
    }));
    const audio = opt('--audio');
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(fps), '-i', `${tmp}/%05d.jpg`,
      ...(audio ? ['-i', audio] : []),
      '-vf', `scale=${VW}:${VH}:flags=lanczos`, '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
      ...(audio ? ['-c:a', 'aac', '-b:a', '192k', '-shortest'] : []), '-movflags', '+faststart', out]);
    console.log(`✓ ${out}  (${((Date.now() - t0) / 60000).toFixed(1)} min)`);
  }
} finally {
  await Promise.all(browsers.map((b) => b.close()));
  server.kill();
}
