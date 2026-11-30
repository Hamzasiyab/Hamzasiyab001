/*
 * Episode player: loads sets + cast, evaluates the shot list at time t (pure function of t,
 * so frames can be rendered in any order / in parallel), draws captions and overlays.
 * URL: episode.html?ep=in-this-town [&capture] [&t=12.5] [&scale=0.45 …quality flags, see short/engine.js]
 */
import * as THREE from 'three';
import '@fontsource/poppins/800.css';
import '@fontsource/cinzel/900.css';
import '@fontsource/eb-garamond/500.css';
import { Stage, W, H, LANDSCAPE } from '../short/engine.js';
import { Actor, POSES, walk, lipsync } from './acting.js';

const params = new URLSearchParams(location.search);
const capture = params.has('capture');
if (capture) document.body.classList.add('capture');
if (new URLSearchParams(location.search).has('landscape')) document.body.classList.add('landscape');
const ep = params.get('ep') || 'in-this-town';
const base = new URL('.', document.baseURI).href;
const D2R = Math.PI / 180;

const T = await (await fetch(`${base}episodes/${ep}/timeline.json`)).json();
const directions = import.meta.glob('../episodes/*/direction.js');
const { default: direction } = await directions[`../episodes/${ep}/direction.js`]();
const { shots, sets: setNames = ['town', 'school', 'hall', 'home'] } = direction(T);

const frame = document.getElementById('frame');
frame.style.width = `${W}px`; frame.style.height = `${H}px`;
const stage = new Stage(frame, { capture });
const S = stage.scene;
S.environmentIntensity = 0.45;

// ------------------------------------------------------------------ sets + lights
const sets = {};
const tex = new THREE.TextureLoader();
async function loadSet(name) {
  const g = await stage.load(`${base}models/sets/${name}.glb`);
  const root = g.scene;
  root.visible = false;
  S.add(root);
  sets[name] = { root, gltf: g, sun: null };
  return sets[name];
}
function addSun(set, color, intensity, offset) {
  const sun = new THREE.DirectionalLight(color, intensity);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  Object.assign(sun.shadow.camera, { left: -22, right: 22, top: 22, bottom: -22, near: 1, far: 160 });
  sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.04; sun.shadow.radius = 4;
  set.root.add(sun, sun.target);
  set.sun = sun; set.sunOffset = new THREE.Vector3(...offset);
}
const LIGHTS = {
  town: (set) => { set.root.add(new THREE.HemisphereLight('#d6e8ff', '#6f8f4a', 1.1)); addSun(set, '#fff1dc', 3.2, [35, 55, 25]); },
  school: (set) => { set.root.add(new THREE.HemisphereLight('#ffffff', '#a39a8c', 1.3)); addSun(set, '#fff8ee', 1.8, [6, 30, 10]); },
  hall: (set) => { set.root.add(new THREE.HemisphereLight('#fff6e6', '#8a6a4a', 1.2)); addSun(set, '#fff0dc', 2.0, [14, 30, 22]); },
  home: (set) => {
    set.root.add(new THREE.HemisphereLight('#fff4e6', '#7a6250', 1.15)); addSun(set, '#fff3e0', 1.8, [-20, 25, 8]);
    const tv = new THREE.PointLight('#8fc6ff', 18, 0, 2); tv.position.set(12.5, 5.4, 1); set.root.add(tv);
  },
  studio: (set) => {   // silhouettes: almost no fill, strong light from the window behind the actors
    set.root.add(new THREE.HemisphereLight('#ffe6c8', '#140e0a', 0.06));
    addSun(set, '#ffe2bc', 3.0, [0, 9, -30]);
  },
  gallery: (set) => {
    set.root.add(new THREE.HemisphereLight('#fff3e0', '#6a5040', 0.9)); addSun(set, '#ffeccc', 1.6, [10, 30, 20]);
    for (const x of [-11, 0, 11]) {   // picture lights on the back wall
      const sp = new THREE.SpotLight('#ffe2b8', 160, 0, 0.45, 0.8, 2); sp.position.set(x, 12, -9); sp.target.position.set(x, 6.5, -14.8);
      set.root.add(sp, sp.target);
    }
  },
  tunnel: (set) => {
    set.root.add(new THREE.HemisphereLight('#9fb0d0', '#201810', 0.18));
    addSun(set, '#ffe9c8', 2.4, [0, 6, -60]);              // light at the end of the tunnel → long silhouette shadows
    for (const z of [0, -16, -32, -48]) { const p = new THREE.PointLight('#ffb870', 22, 0, 2); p.position.set(0, 6, z); set.root.add(p); }
  },
};
for (const name of setNames) LIGHTS[name](await loadSet(name));
const hall = sets.hall || { root: new THREE.Group() };
const doorL = hall.root.getObjectByName('DoorL'), doorR = hall.root.getObjectByName('DoorR');

// ------------------------------------------------------------------ cast (with clones for "id#n")
const instances = new Set();
for (const s of shots) for (const c of s.cast) instances.add(c.id);
const baseIds = [...new Set([...instances].map((i) => i.split('#')[0]))];
const EXPRS = ['neutral', 'happy', 'shock', 'angry', 'annoyed', 'smug'];
const faces = {};
await Promise.all(baseIds.flatMap((id) => EXPRS.flatMap((e) => ['', '_talk'].map(async (sfx) => {
  const name = `${id}_face_${e}${sfx}`;
  const t = await tex.loadAsync(`${base}textures/faces/${name}.png`);
  t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  faces[name] = t;
}))));
const gltfs = {};
await Promise.all(baseIds.map(async (id) => { gltfs[id] = await stage.load(`${base}models/cast/${id}.glb`); }));
const actors = {};
for (const inst of instances) {
  const id = inst.split('#')[0];
  const scene = inst.includes('#') ? gltfs[id].scene.clone(true) : gltfs[id].scene;
  actors[inst] = new Actor(id, scene, faces);
  S.add(scene);
}

// ------------------------------------------------------------------ evaluation helpers
const isKeys = (v) => Array.isArray(v) && Array.isArray(v[0]);
function val(v, t) {
  if (typeof v === 'function') return v(t);
  if (!isKeys(v)) return v;
  if (t <= v[0][0]) return v[0][1];
  for (let i = 1; i < v.length; i++) {
    if (t <= v[i][0]) {
      const [t0, a] = v[i - 1], [t1, b] = v[i], f = (t - t0) / (t1 - t0);
      const e = f < 0.5 ? 2 * f * f : 1 - Math.pow(-2 * f + 2, 2) / 2;
      return Array.isArray(a) ? a.map((x, j) => x + (b[j] - x) * e) : a + (b - a) * e;
    }
  }
  return v.at(-1)[1];
}
const wob = (t, s) => Math.sin(t * 1.3 + s) * 0.55 + Math.sin(t * 2.7 + s * 2.1) * 0.3 + Math.sin(t * 5.3 + s * 3.7) * 0.15;
const scratchWindows = T.lines.filter((l) => l.scratch).map((l) => [l.end, l.end + 0.6]);

function actorState(c, t) {
  if (c.walk) {
    const w = c.walk, f = Math.min(1, Math.max(0, (t - w.t0) / (w.t1 - w.t0)));
    const pos = [w.from[0] + (w.to[0] - w.from[0]) * f, w.from[1] + (w.to[1] - w.from[1]) * f];
    const yaw = c.yaw ?? (Math.atan2(w.to[0] - w.from[0], w.to[1] - w.from[1]) * 180) / Math.PI;
    return { pos, yaw, walking: f > 0 && f < 1 };
  }
  return { pos: c.at, yaw: c.yaw ?? 0, walking: false };
}

// ------------------------------------------------------------------ overlays
const cap = document.getElementById('caption');
const ov = Object.fromEntries(['rec', 'notifications', 'glow', 'sparkle', 'endcard'].map((n) => [n, document.getElementById(n)]));
if (T.endCard.style) ov.endcard.classList.add(T.endCard.style);
ov.endcard.innerHTML = `<div>${T.endCard.text.split('\n').map((l, i) => `<span class="l${i}">${l}</span>`).join('')}</div>`;
let lastWord = '';
function captions(t) {
  let word = '', t0 = 0;
  for (const l of T.lines) {
    if (t < l.start || t > l.end + 0.25) continue;
    for (const [wt, w] of l.words) if (wt <= t) { word = w; t0 = wt; }
  }
  if (t >= T.endCard.start) word = '';
  if (word !== lastWord) { cap.innerHTML = word ? `<span>${word}</span>` : ''; lastWord = word; }
  if (word) cap.firstChild.style.transform = `scale(${0.8 + 0.2 * Math.min(1, (t - t0) / 0.08)})`;
}
const NOTES = [
  ['TOWN GROUP CHAT', 'THE NEW KID IS STRAIGHT 😱😱'],
  ['Mayor\'s Office', 'Emergency meeting tonight 🚨'],
  ['Neighbourhood Watch', 'did u hear about the new kid??'],
  ['School News', 'BREAKING: straight student spotted 📸'],
  ['Aunt Linda', 'is it true??? 🌈❓'],
];
function overlays(shot, t) {
  ov.rec.hidden = shot.overlay !== 'rec';
  if (!ov.rec.hidden) ov.rec.querySelector('.time').textContent = `00:0${Math.floor((t - shot.start) % 10)}`;
  ov.notifications.hidden = shot.overlay !== 'notifications';
  if (!ov.notifications.hidden) {
    const n = Math.min(NOTES.length, Math.floor((t - shot.start - 0.05) / 0.28) + 1);
    if (ov.notifications.childElementCount !== n) {
      ov.notifications.innerHTML = NOTES.slice(0, n).map(([a, b]) => `<div class="note"><b>${a}</b><span>${b}</span></div>`).join('');
    }
  }
  ov.glow.hidden = shot.overlay !== 'glow';
  ov.sparkle.hidden = shot.overlay !== 'sparkle';
  ov.endcard.hidden = t < T.endCard.start;
  if (!ov.endcard.hidden) ov.endcard.firstElementChild.style.transform = `scale(${0.7 + 0.3 * Math.min(1, (t - T.endCard.start) / 0.25)})`;
}

// ------------------------------------------------------------------ evaluate one frame
const tmp = new THREE.Vector3(), dir = new THREE.Vector3();
function evaluate(tReal) {
  let t = tReal, freeze = 0;
  for (const [a, b] of scratchWindows) if (tReal >= a && tReal < b) { t = a; freeze = (tReal - a) / (b - a); }
  const shot = shots.find((s) => tReal >= s.start && tReal < s.end) || shots.at(-1);
  for (const [name, set] of Object.entries(sets)) set.root.visible = name === shot.set;
  S.environmentIntensity = shot.set === 'studio' ? 0.02 : 0.45;   // silhouettes need (almost) no fill light
  S.background = new THREE.Color(shot.set === 'town' ? '#a9d2f5' : ['tunnel', 'studio'].includes(shot.set) ? '#000' : '#111');

  // actors
  for (const a of Object.values(actors)) a.object.visible = false;
  for (const c of shot.cast) {
    const a = actors[c.id];
    const st = actorState(c, t);
    a.reset();
    a.place(st.pos, st.yaw);
    a.object.position.y = c.y || 0;
    const seed = c.seed ?? 0;
    if (st.walking) walk(a, t, c.walk.pace ?? 1.7, c.walk.amp ?? 34, seed);
    else (POSES[c.pose || 'idle'])(a, t, seed);
    if (c.sitting || c.pose === 'sit') {
      a.rot('LegL', [-90, 0, 0]); a.rot('LegR', [-90, 0, 0]);
    }
    if (c.lift !== undefined) a.lift(c.lift);
    if (c.do) c.do(a, t, POSES, c.k ? c.k(t) : 1);
    const ls = lipsync(T, a.id, tReal < T.endCard.start ? t : -1);
    if (ls.speaking) a.add('Head', [-4 * ls.level, 0, 0]);
    a.setFace(c.expr || 'neutral', ls.open && !freeze);
  }
  if (doorL) {
    const ang = (shot.doors ? val(shot.doors, t) : 0) * D2R;
    doorL.rotation.y = ang; doorR.rotation.y = -ang;
  }

  // camera
  const pos = val(shot.cam.pos, t), tgt = val(shot.cam.target, t);
  const shake = shot.cam.shake ?? 0.025;
  stage.camera.position.set(pos[0] + wob(t, 1) * shake, pos[1] + wob(t, 2) * shake, pos[2] + wob(t, 3) * shake);
  stage.camera.lookAt(tgt[0] + wob(t, 4) * shake * 1.5, tgt[1] + wob(t, 5) * shake * 1.5, tgt[2]);
  let fov = val(shot.cam.fov ?? 38, t);
  for (const [tp, amt] of shot.punch || []) if (t > tp) fov *= 1 - amt * (1 - Math.pow(1 - Math.min(1, (t - tp) / 0.12), 3));
  if (freeze) fov *= 1 - 0.14 * Math.min(1, freeze * 4);
  stage.camera.fov = fov;
  stage.camera.updateProjectionMatrix();
  stage.dof.enabled = !!shot.dof && stage.flags.dof;
  if (stage.dof.enabled) {
    stage.camera.getWorldDirection(dir);
    stage.dof.uniforms.focus.value = tmp.fromArray(tgt).sub(stage.camera.position).dot(dir);
    stage.dof.uniforms.aperture.value = 0.0011;
  }
  // shadows follow the action
  const set = sets[shot.set];
  if (set.sun) {
    set.sun.target.position.fromArray(tgt).setY(0);
    set.sun.position.copy(set.sun.target.position).add(set.sunOffset);
  }
  const g = shot.grade || {};
  stage.grade.uniforms.tint.value.fromArray(g.tint || [1.02, 1.0, 0.97]);
  stage.grade.uniforms.vignette.value = freeze ? 0.55 : (g.vignette ?? 0.3);
  stage.grade.uniforms.saturation.value = freeze ? 0.55 : (g.saturation ?? 1.1);
  stage.renderer.toneMappingExposure = g.exposure ?? (shot.set === 'town' ? 1.0 : 1.05);
  captions(tReal);
  overlays(shot, tReal);
}

// ------------------------------------------------------------------ playback / capture API
window.__short = { duration: T.duration, fps: T.fps, title: T.title };
window.__renderAt = (t) => { evaluate(t); stage.render(t); };
const tParam = params.get('t');
if (capture) {
  window.__renderAt(tParam ? Number(tParam) : 0);
  window.__ready = true;
} else {
  const fit = () => {
    const wrap = document.getElementById('wrap');
    frame.style.transform = `scale(${Math.min(wrap.clientWidth / W, wrap.clientHeight / H)})`;
  };
  fit(); addEventListener('resize', fit);
  const audio = new Audio(`${base}episodes/${ep}/dialogue.wav`);
  const play = document.getElementById('play'), scrub = document.getElementById('scrub'), time = document.getElementById('time');
  let playing = false, t = tParam ? Number(tParam) : 0, last = performance.now();
  play.onclick = () => {
    playing = !playing; play.textContent = playing ? 'Pause' : 'Play';
    if (playing) { audio.currentTime = t; audio.play().catch(() => {}); } else audio.pause();
  };
  scrub.oninput = () => { t = scrub.value * T.duration; audio.currentTime = t; };
  const loop = (now) => {
    if (playing) t = Math.min(T.duration, t + (now - last) / 1000);
    last = now;
    window.__renderAt(t);
    scrub.value = t / T.duration; time.textContent = `${t.toFixed(2)}s`;
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
  window.__ready = true;
}
