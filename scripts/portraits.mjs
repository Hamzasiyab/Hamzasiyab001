// Render transparent character portraits for the booktube cards.
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import { setTimeout as wait } from 'node:timers/promises';
const { chromium } = createRequire(import.meta.url)('playwright');
const PORT = 4186;
const server = spawn('npx', ['vite', 'preview', '--port', String(PORT), '--strictPort', '--bypass-lock'], { stdio: 'ignore' });
await wait(2500);
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
try {
  for (const [id, expr, yaw] of [['castel', 'angry', -15], ['maria', 'neutral', 15], ['allende', 'neutral', -12], ['hunter', 'smug', 12]]) {
    const p = await b.newPage({ viewport: { width: 1024, height: 1024 } });
    await p.goto(`http://localhost:${PORT}/portrait.html?id=${id}&expr=${expr}&yaw=${yaw}`);
    await p.waitForFunction(() => window.__ready === true, null, { timeout: 120000 });
    await p.screenshot({ path: `work/booktube/assets/portrait_${id}.png`, omitBackground: true });
    console.log('✓', id); await p.close();
  }
} finally { await b.close(); server.kill(); }
