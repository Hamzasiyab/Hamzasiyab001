import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { ANIMATIONS, buildClip } from './animations.js';

const params = new URLSearchParams(location.search);
const startAnim = params.get('anim') || 'Idle';
const hideUI = params.has('capture');           // used by the video recorder

// ------------------------------------------------------------------ scene
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: hideUI });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.getElementById('app').appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color('#9fd3ff');
scene.fog = new THREE.Fog('#9fd3ff', 30, 70);

const camera = new THREE.PerspectiveCamera(40, innerWidth / innerHeight, 0.1, 200);
const CAM_DIR = new THREE.Vector3(8, 3.5, 15);  // offset from target
function fitCamera() {                           // back off on tall/narrow (phone) screens
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  camera.position.copy(CAM_DIR).multiplyScalar(Math.max(1, 1.1 / camera.aspect)).add(new THREE.Vector3(0, 3.5, 0));
}
fitCamera();
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 3.5, 0);
controls.enableDamping = true;

scene.add(new THREE.HemisphereLight('#ffffff', '#6b8f4e', 1.2));
const sun = new THREE.DirectionalLight('#ffffff', 2.2);
sun.position.set(6, 12, 8);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -10, right: 10, top: 10, bottom: -10 });
scene.add(sun);

// studded-grass baseplate
const ground = new THREE.Mesh(
  new THREE.BoxGeometry(40, 1, 40),
  new THREE.MeshStandardMaterial({ color: '#4caf50', roughness: 0.9 }),
);
ground.position.y = -0.5;
ground.receiveShadow = true;
scene.add(ground);
const grid = new THREE.GridHelper(40, 40, '#3e8e41', '#3e8e41');
grid.position.y = 0.01;
scene.add(grid);

// ------------------------------------------------------------------ character
const modelUrl = new URL('models/character.glb', document.baseURI).href;
const gltf = await new GLTFLoader().loadAsync(modelUrl);
const character = gltf.scene;
character.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
scene.add(character);

const root = character.getObjectByName('Root');
const mixer = new THREE.AnimationMixer(character);
const actions = {};
for (const [name, def] of Object.entries(ANIMATIONS)) {
  const clip = buildClip(name, def, { Root: root.position.clone() });
  const action = mixer.clipAction(clip);
  if (!def.loop) { action.setLoop(THREE.LoopOnce); action.clampWhenFinished = true; }
  actions[name] = action;
}

let current = null;
function play(name) {
  const next = actions[name];
  if (!next || next === current) return;
  next.reset().play();
  if (current) current.crossFadeTo(next, 0.25, false);
  current = next;
  document.querySelectorAll('#ui button').forEach((b) => b.classList.toggle('active', b.dataset.anim === name));
}

// ------------------------------------------------------------------ UI
const ui = document.getElementById('ui');
for (const name of Object.keys(ANIMATIONS)) {
  const b = document.createElement('button');
  b.textContent = name;
  b.dataset.anim = name;
  b.onclick = () => play(name);
  ui.appendChild(b);
}
if (hideUI) { ui.style.display = 'none'; document.getElementById('title').style.display = 'none'; }
play(ANIMATIONS[startAnim] ? startAnim : 'Idle');

// ------------------------------------------------------------------ loop
// Recorder can drive time deterministically via window.__step(dt).
const clock = new THREE.Clock();
function render(dt) {
  mixer.update(dt);
  controls.update();
  renderer.render(scene, camera);
}
window.__step = (dt) => render(dt);
window.__ready = true;
if (!hideUI) renderer.setAnimationLoop(() => render(clock.getDelta()));
else render(0);

addEventListener('resize', () => {
  fitCamera();
  renderer.setSize(innerWidth, innerHeight);
});
