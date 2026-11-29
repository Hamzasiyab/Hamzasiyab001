// Bundle the viewer into ONE self-contained HTML file (model embedded, Three.js from a pinned CDN).
// Usage: node scripts/build-share.mjs [out=share/character-animator.html]
// The result can be emailed, uploaded anywhere, or published as a claude.ai artifact.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';

const out = process.argv[2] || 'share/character-animator.html';
const THREE_CDN = 'https://cdn.jsdelivr.net/npm/three@0.170.0';

const glb = readFileSync('public/models/character.glb').toString('base64');
const strip = (src) => src
  .replace(/^import .*$/gm, '')
  .replace(/^export /gm, '');
const anims = strip(readFileSync('src/animations.js', 'utf8'));
const main = strip(readFileSync('src/main.js', 'utf8'))
  .replace(/const modelUrl = .*$/m, `const modelUrl = 'data:model/gltf-binary;base64,${glb}';`);

const page = readFileSync('index.html', 'utf8');
const style = page.match(/<style>[\s\S]*?<\/style>/)[0];
const bodyHtml = page.match(/<body>([\s\S]*?)<script/)[1];

const html = `<title>Blocky Character Animator</title>
<meta name="claude:viewport-fit-sides" content="cover">
${style}
${bodyHtml}
<script type="importmap">
{ "imports": { "three": "${THREE_CDN}/build/three.module.js", "three/addons/": "${THREE_CDN}/examples/jsm/" } }
</script>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
${anims}
${main}
</script>
`;
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, html);
console.log(`✓ ${out} (${(html.length / 1024).toFixed(0)} KB)`);
