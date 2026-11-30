// Paint every texture in textures/painters.js with a headless browser canvas and save PNGs.
// Usage: node scripts/make-textures.mjs [name ...]   (no names = all)
// Output: assets/textures/*.png (Blender inputs) and public/textures/faces/*.png (runtime face swaps)
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync, mkdirSync, copyFileSync } from 'node:fs';
const { chromium } = createRequire(import.meta.url)('playwright');

const only = process.argv.slice(2);
const font = readFileSync('node_modules/@fontsource/graduate/files/graduate-latin-400-normal.woff2').toString('base64');
const garamond = readFileSync('node_modules/@fontsource/eb-garamond/files/eb-garamond-latin-600-normal.woff2').toString('base64');
mkdirSync('assets/textures', { recursive: true });
mkdirSync('public/textures/faces', { recursive: true });

const browser = await chromium.launch();
const page = await browser.newPage();
await page.setContent(`<style>@font-face{font-family:Graduate;src:url(data:font/woff2;base64,${font})}
  @font-face{font-family:"EB Garamond";font-weight:600;src:url(data:font/woff2;base64,${garamond})}</style>
  <div style="font-family:Graduate">23</div><div style="font:600 20px 'EB Garamond'">Á</div>`);
await page.addScriptTag({ content: readFileSync('textures/painters.js', 'utf8') });
await page.addScriptTag({ content: readFileSync('textures/cast.js', 'utf8') });
await page.addScriptTag({ content: readFileSync('textures/sets.js', 'utf8') });
await page.evaluate(() => Promise.all([document.fonts.load('200px Graduate'), document.fonts.load('600 120px "EB Garamond"')]));
const names = await page.evaluate(() => Object.keys(window.PAINTERS));
for (const name of names) {
  if (only.length && !only.includes(name)) continue;
  const t0 = Date.now();
  const url = await page.evaluate((n) => {
    let c = window.PAINTERS[n]();
    if (n.includes('_face_') && !n.startsWith('boy_') && !n.startsWith('girl_')) { // 512px is plenty for faces
      const d = document.createElement('canvas'); d.width = d.height = 512;
      d.getContext('2d').drawImage(c, 0, 0, 512, 512); c = d;
    }
    return c.toDataURL('image/png');
  }, name);
  const file = `assets/textures/${name}.png`;
  writeFileSync(file, Buffer.from(url.split(',')[1], 'base64'));
  if (name.includes('_face_')) copyFileSync(file, `public/textures/faces/${name}.png`);
  console.log(`✓ ${file} (${Date.now() - t0} ms)`);
}
await browser.close();
