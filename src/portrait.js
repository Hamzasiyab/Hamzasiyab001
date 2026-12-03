// Transparent head-and-shoulders portrait of one cast member: portrait.html?id=castel&expr=angry&yaw=-18
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';

const q = new URLSearchParams(location.search);
const id = q.get('id') || 'castel', expr = q.get('expr') || 'neutral', yaw = Number(q.get('yaw') || -15);
const S = 1024;
const r = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
r.setSize(S, S); r.setClearColor(0x000000, 0); r.toneMapping = THREE.ACESFilmicToneMapping; r.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(r.domElement);
const scene = new THREE.Scene();
scene.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.55;
const key = new THREE.DirectionalLight('#fff1de', 2.4); key.position.set(4, 8, 8);
const rim = new THREE.DirectionalLight('#bcd2ff', 1.6); rim.position.set(-6, 6, -6);
scene.add(key, rim, new THREE.HemisphereLight('#ffffff', '#5a4a3a', 0.6));
const g = await new GLTFLoader().loadAsync(`models/cast/${id}.glb`);
g.scene.rotation.y = (yaw * Math.PI) / 180;
const tex = await new THREE.TextureLoader().loadAsync(`textures/faces/${id}_face_${expr}.png`);
tex.flipY = false; tex.colorSpace = THREE.SRGBColorSpace;
g.scene.traverse((o) => {
  if (!o.isMesh) return;
  if (['Phone', 'Knife'].includes(o.name)) o.visible = false;
  if (o.material.name === 'Face') { o.material = o.material.clone(); o.material.map = tex; }
});
scene.add(g.scene);
const cam = new THREE.PerspectiveCamera(30, 1, 0.1, 100);
cam.position.set(0, 4.7, 8.2); cam.lookAt(0, 4.15, 0);
r.render(scene, cam);
window.__ready = true;
