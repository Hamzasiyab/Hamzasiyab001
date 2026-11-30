// Cast line-up: every character from public/models/cast side by side (?expr=happy to preview a face set)
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

const IDS = ['alex', 'mum', 'dad', 'mayor', 'emily', 'student', 'student1', 'student2', 'neighbour',
  'extra1', 'extra2', 'extra3', 'extra4', 'extra5', 'extra6'];
const expr = new URLSearchParams(location.search).get('expr');
const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
r.setSize(innerWidth, innerHeight); r.toneMapping = THREE.ACESFilmicToneMapping;
r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.appendChild(r.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color('#9fb7d6');
scene.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.5;
const sun = new THREE.DirectionalLight('#fff4e6', 2.5); sun.position.set(10, 25, 20); sun.castShadow = true;
Object.assign(sun.shadow.camera, { left: -40, right: 40, top: 15, bottom: -5 }); sun.shadow.mapSize.set(2048, 1024);
scene.add(sun, new THREE.HemisphereLight('#dfe8ff', '#6b5a48', 0.6));
const floor = new THREE.Mesh(new THREE.PlaneGeometry(200, 60), new THREE.MeshStandardMaterial({ color: '#cfd5dc' }));
floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
const cam = new THREE.PerspectiveCamera(30, innerWidth / innerHeight, 0.1, 500);
cam.position.set(0, 4.5, 58); cam.lookAt(0, 2.8, 0);
const loader = new GLTFLoader(), tl = new THREE.TextureLoader();
await Promise.all(IDS.map(async (id, i) => {
  const g = await loader.loadAsync(`models/cast/${id}.glb`);
  g.scene.position.x = (i - (IDS.length - 1) / 2) * 3.6;
  g.scene.traverse((o) => {
    if (!o.isMesh) return;
    o.castShadow = true;
    if (o.name === 'Phone') o.visible = false;
    if (expr && o.material.name === 'Face') {
      const t = tl.load(`textures/faces/${id}_face_${expr}.png`); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace;
      o.material.map = t;
    }
  });
  scene.add(g.scene);
}));
await new Promise((res) => setTimeout(res, 300));
r.render(scene, cam);
window.__ready = true;
