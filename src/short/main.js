import * as THREE from 'three';
import '@fontsource/poppins/800.css';
import { Stage, Actor, sample, hold, W, H } from './engine.js';
import short from './sample-door.js';

const params = new URLSearchParams(location.search);
const capture = params.has('capture');
if (capture) document.body.classList.add('capture');

const base = new URL('.', document.baseURI).href;
const frame = document.getElementById('frame');
const stage = new Stage(frame, { capture });

// ------------------------------------------------------------------ set + cast
const room = await stage.load(`${base}models/room.glb`);
stage.scene.add(room.scene);
const door = room.scene.getObjectByName('DoorPivot');
const at = (name) => room.scene.getObjectByName(name).getWorldPosition(new THREE.Vector3());

const actors = {};
for (const [id, c] of Object.entries(short.cast)) {
  const gltf = await stage.load(`${base}models/${c.model}.glb`);
  actors[id] = await Actor.create(gltf, `${base}textures/faces`, c.faces);
  stage.scene.add(actors[id].object);
}

// ------------------------------------------------------------------ lights (placed at Blender empties)
const S = stage.scene;
S.add(new THREE.HemisphereLight('#c9d6ff', '#3a2a1c', 0.25));

const ceiling = new THREE.SpotLight('#ffe2c0', 420, 0, THREE.MathUtils.degToRad(70), 1, 2);
ceiling.position.copy(at('Light_Ceiling'));
ceiling.target.position.copy(ceiling.position).setY(0);
ceiling.castShadow = true; ceiling.shadow.mapSize.set(2048, 2048); ceiling.shadow.radius = 10; ceiling.shadow.blurSamples = 16;
ceiling.shadow.bias = -0.0004;
S.add(ceiling, ceiling.target);

const lamp = new THREE.PointLight('#ffb978', 55, 0, 2);
lamp.position.copy(at('Light_Lamp'));
S.add(lamp);

const hallPos = at('Light_Hall');
const hall = new THREE.SpotLight('#ffb070', 160, 0, THREE.MathUtils.degToRad(60), 0.9, 2);
hall.position.copy(hallPos);
hall.target.position.set(hallPos.x, 0, hallPos.z + 10);
hall.castShadow = true; hall.shadow.mapSize.set(1024, 1024); hall.shadow.radius = 8; hall.shadow.bias = -0.0004;
S.add(hall, hall.target);

const moon = new THREE.DirectionalLight('#8ea6ff', 0.5);
moon.position.copy(at('Light_Window')).add(new THREE.Vector3(10, 6, 0));
moon.target.position.set(-4, 0, 0);
S.add(moon, moon.target);

// key light on the boy's face, motivated by the ceiling fixture (keeps faces readable like the references)
const key = new THREE.SpotLight('#fff0dc', 60, 0, THREE.MathUtils.degToRad(25), 1, 2);
key.position.set(2.5, 9, 9);
key.target = actors.boy.object;
S.add(key);

// ------------------------------------------------------------------ timeline
const cap = document.getElementById('caption');
let lastWord = null;
function captionAt(t) {
  let cur = null;
  for (const c of short.captions) if (c[0] <= t) cur = c;
  if (!cur) { cap.textContent = ''; lastWord = null; return; }
  if (lastWord !== cur) { cap.innerHTML = `<span>${cur[1]}</span>`; lastWord = cur; }
  const k = Math.min(1, (t - cur[0]) / 0.09);           // pop-in
  cap.firstChild.style.transform = `scale(${0.82 + 0.18 * (1 - Math.pow(1 - k, 3))})`;
}

function evaluate(t) {
  const shot = short.shots.find((s) => t >= s.start && t < s.end) || short.shots.at(-1);
  stage.applyCamera(shot.camera, t);
  const g = shot.grade || {};
  stage.grade.uniforms.tint.value.fromArray(g.tint || [1, 1, 1]);
  stage.grade.uniforms.vignette.value = g.vignette ?? 0.35;
  stage.renderer.toneMappingExposure = g.exposure ?? 1;
  for (const [id, c] of Object.entries(short.cast)) actors[id].apply(c.perf, t);
  door.rotation.y = THREE.MathUtils.degToRad(sample(short.door, t) || 0);
  hall.intensity = 160 * (sample(short.hallLight, t) ?? 1);
  captionAt(t);
}

// ------------------------------------------------------------------ playback / capture API
window.__short = { duration: short.duration, fps: short.fps, title: short.title };
window.__renderAt = (t) => { evaluate(t); stage.render(t); };
const tParam = params.get('t');
if (capture) {
  window.__renderAt(tParam ? Number(tParam) : 0);
  window.__ready = true;
} else {
  const fit = () => {
    const wrap = document.getElementById('wrap');
    const s = Math.min(wrap.clientWidth / W, wrap.clientHeight / H);
    frame.style.transform = `scale(${s})`;
  };
  fit(); addEventListener('resize', fit);
  const play = document.getElementById('play'), scrub = document.getElementById('scrub'), time = document.getElementById('time');
  let playing = true, t = tParam ? Number(tParam) : 0, last = performance.now();
  play.onclick = () => { playing = !playing; play.textContent = playing ? 'Pause' : 'Play'; };
  scrub.oninput = () => { t = scrub.value * short.duration; playing = false; play.textContent = 'Play'; };
  const loop = (now) => {
    if (playing) t = (t + (now - last) / 1000) % short.duration;
    last = now;
    window.__renderAt(t);
    scrub.value = t / short.duration; time.textContent = `${t.toFixed(2)}s`;
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
  window.__ready = true;
}
