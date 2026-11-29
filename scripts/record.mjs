// Record an animation to MP4 + GIF using headless Chromium + ffmpeg.
// Usage: node scripts/record.mjs <AnimName|all> [seconds=4] [fps=30]
// Requires `npm run build` first (serves dist/ via `vite preview`).
import { createRequire } from 'node:module';
// require() also honours NODE_PATH, so a globally installed Playwright works too (else: npm i -D playwright)
const { chromium } = createRequire(import.meta.url)('playwright');
import { spawn, execFileSync } from 'node:child_process';
import { mkdirSync, rmSync } from 'node:fs';
import { setTimeout as wait } from 'node:timers/promises';

const [animArg = 'Walk', secs = '4', fpsArg = '30'] = process.argv.slice(2);
const fps = Number(fpsArg), frames = Math.round(Number(secs) * fps);
const PORT = 4179;

const server = spawn('npx', ['vite', 'preview', '--port', String(PORT), '--strictPort'], { stdio: 'ignore' });
await wait(1500);

const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: 960, height: 720 } });

const { ANIMATIONS } = await import('../src/animations.js');
const names = animArg === 'all' ? Object.keys(ANIMATIONS) : [animArg];

mkdirSync('renders', { recursive: true });
for (const name of names) {
  const tmp = `renders/.frames-${name}`;
  rmSync(tmp, { recursive: true, force: true });
  mkdirSync(tmp, { recursive: true });
  await page.goto(`http://localhost:${PORT}/?capture&anim=${name}`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 30000 });
  await page.evaluate(() => window.__step(0.3)); // let the first crossfade settle
  for (let i = 0; i < frames; i++) {
    await page.evaluate((dt) => window.__step(dt), 1 / fps);
    await page.locator('canvas').screenshot({ path: `${tmp}/${String(i).padStart(4, '0')}.png` });
  }
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(fps), '-i', `${tmp}/%04d.png`,
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2', `renders/${name}.mp4`]);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', `renders/${name}.mp4`, '-vf',
    'fps=20,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse', `renders/${name}.gif`]);
  rmSync(tmp, { recursive: true, force: true });
  console.log(`✓ renders/${name}.mp4  renders/${name}.gif`);
}
await browser.close();
server.kill();
