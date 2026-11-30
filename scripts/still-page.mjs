// Screenshot any built page once it sets window.__ready.  Usage: node scripts/still-page.mjs <page?query> <out.png> [w] [h]
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import { setTimeout as wait } from 'node:timers/promises';
const { chromium } = createRequire(import.meta.url)('playwright');
const [pagePath, out, w = 1600, h = 600] = process.argv.slice(2);
const PORT = Number(process.env.PORT || 4185);
const server = spawn('npx', ['vite', 'preview', '--port', String(PORT), '--strictPort', '--bypass-lock'], { stdio: 'ignore' });
await wait(2500);
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  const page = await browser.newPage({ viewport: { width: Number(w), height: Number(h) } });
  page.on('pageerror', (e) => console.error('page error:', e.message));
  await page.goto(`http://localhost:${PORT}/${pagePath}`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 300000 });
  await page.screenshot({ path: out });
  console.log('✓', out);
} finally { await browser.close(); server.kill(); }
