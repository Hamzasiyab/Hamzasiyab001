// Render the booktube graphics layer (booktube.html) as transparent PNG frames, only where something is drawn.
// Usage: node scripts/booktube-overlay.mjs [--stills 30.5,61] [--workers 3]
//   full run -> work/booktube/overlay/NNNNN.png + overlay.txt (ffmpeg concat list, blank frames for the gaps)
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync, existsSync, rmSync } from 'node:fs';
import { setTimeout as wait } from 'node:timers/promises';
const { chromium } = createRequire(import.meta.url)('playwright');
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const PORT = 4187, FPS = 30, OUT = 'work/booktube/overlay';
const server = spawn('npx', ['vite', 'preview', '--port', String(PORT), '--strictPort', '--bypass-lock'], { stdio: 'ignore' });
await wait(2500);
const browsers = [];
async function open() {
  const b = await chromium.launch(); browsers.push(b);
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  p.on('pageerror', (e) => console.error('page error:', e.message));
  await p.goto(`http://localhost:${PORT}/booktube.html`);
  await p.waitForFunction(() => window.__ready === true, null, { timeout: 120000 });
  return p;
}
try {
  const page = await open();
  if (opt('--stills')) {
    mkdirSync('work/booktube/stills', { recursive: true });
    for (const t of opt('--stills').split(',').map(Number)) {
      await page.evaluate((tt) => window.__renderAt(tt), t);
      await page.screenshot({ path: `work/booktube/stills/ov_${t.toFixed(2)}.png`, omitBackground: true });
    }
  } else {
    const ranges = await page.evaluate(() => window.__active());
    const dur = await page.evaluate(() => window.__duration);
    const n = Math.ceil(dur * FPS), active = new Array(n).fill(false);
    for (const [a, b] of ranges) for (let i = Math.max(0, Math.floor(a * FPS)); i <= Math.min(n - 1, Math.ceil(b * FPS)); i++) active[i] = true;
    rmSync(OUT, { recursive: true, force: true }); mkdirSync(OUT, { recursive: true });
    const todo = active.map((v, i) => (v ? i : -1)).filter((i) => i >= 0);
    const workers = Number(opt('--workers', 3));
    const pages = [page, ...(await Promise.all(Array.from({ length: workers - 1 }, open)))];
    let done = 0; const t0 = Date.now();
    await Promise.all(pages.map(async (p, w) => {
      for (let k = w; k < todo.length; k += workers) {
        const i = todo[k];
        await p.evaluate((tt) => window.__renderAt(tt), i / FPS);
        await p.screenshot({ path: `${OUT}/${String(i).padStart(5, '0')}.png`, omitBackground: true });
        if (++done % 300 === 0) console.log(`${done}/${todo.length} frames  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
      }
    }));
    // concat list: drawn frames for 1/30 s, a transparent blank for every gap
    const blank = `${OUT}/blank.png`;
    await page.evaluate(() => window.__renderAt(-1));
    await page.screenshot({ path: blank, omitBackground: true });
    let list = '', gap = 0;
    const flush = () => { if (gap) { list += `file 'blank.png'\nduration ${(gap / FPS).toFixed(5)}\n`; gap = 0; } };
    for (let i = 0; i < n; i++) {
      if (active[i] && existsSync(`${OUT}/${String(i).padStart(5, '0')}.png`)) { flush(); list += `file '${String(i).padStart(5, '0')}.png'\nduration ${(1 / FPS).toFixed(5)}\n`; }
      else gap++;
    }
    flush(); list += `file 'blank.png'\n`;
    writeFileSync(`${OUT}/overlay.txt`, list);
    console.log(`✓ ${todo.length} overlay frames (${(100 * todo.length / n).toFixed(0)}% of the video)`);
  }
} finally { await Promise.all(browsers.map((b) => b.close())); server.kill(); }
