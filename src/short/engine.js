/*
 * Short-film engine: loads the Blender set + cast, renders a 9:16 frame with cinematic
 * post-processing, and evaluates a timeline as a pure function of time t
 * (so any frame can be rendered on its own — needed for frame-accurate video export).
 */
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { BokehPass } from 'three/examples/jsm/postprocessing/BokehPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';

// 9:16 by default; ?landscape renders 16:9 (e.g. for a YouTube intro)
export const LANDSCAPE = new URLSearchParams(location.search).has('landscape');
export const W = LANDSCAPE ? 1920 : 1080, H = LANDSCAPE ? 1080 : 1920;
const D2R = Math.PI / 180;

// ------------------------------------------------------------------ keyframe sampling
export const ease = {
  linear: (x) => x,
  inOut: (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2),
  out: (x) => 1 - Math.pow(1 - x, 3),
  in: (x) => x * x * x,
  back: (x) => 1 + 2.2 * Math.pow(x - 1, 3) + 1.2 * Math.pow(x - 1, 2), // slight overshoot
  step: () => 0,
};
/** keys: [[t, value(number|array), easeName?], ...]  — easing applies to the segment ending at that key. */
export function sample(keys, t) {
  if (!keys || !keys.length) return undefined;
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [t1, v1, e = 'inOut'] = keys[i];
    if (t <= t1) {
      const [t0, v0] = keys[i - 1];
      const f = ease[e]((t - t0) / (t1 - t0));
      return Array.isArray(v0) ? v0.map((a, j) => a + (v1[j] - a) * f) : v0 + (v1 - v0) * f;
    }
  }
  return keys[keys.length - 1][1];
}
/** latest discrete value at or before t: [[t, value], ...] */
export function hold(list, t) {
  let v = list?.[0]?.[1];
  for (const [kt, kv] of list || []) if (kt <= t) v = kv;
  return v;
}
// smooth pseudo-random handheld wobble
function wobble(t, seed) {
  return Math.sin(t * 1.1 + seed) * 0.55 + Math.sin(t * 2.3 + seed * 2.1) * 0.3 + Math.sin(t * 4.7 + seed * 3.7) * 0.15;
}

// ------------------------------------------------------------------ actors
const JOINTS = ['Root', 'Torso', 'Head', 'ArmL', 'ArmR', 'LegL', 'LegR'];

export class Actor {
  static async create(gltf, faceDir, faces) {
    const a = new Actor(gltf);
    const loader = new THREE.TextureLoader();
    a.faces = {};
    await Promise.all(faces.map(async (f) => {
      const tex = await loader.loadAsync(`${faceDir}/${f}.png`);
      tex.flipY = false; tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
      a.faces[f] = tex;
    }));
    return a;
  }
  constructor(gltf) {
    this.object = gltf.scene;
    this.joints = Object.fromEntries(JOINTS.map((j) => [j, this.object.getObjectByName(j)]));
    this.rootRest = this.joints.Root.position.clone();
    this.object.traverse((o) => {
      if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; }
      if (o.isMesh && o.material.name === 'Face') this.faceMat = o.material;
    });
  }
  /** perf: { place: [[t,{pos,yaw}]], face: [[t,name]], Head: keys, ..., RootPos: keys } */
  apply(perf, t) {
    const place = hold(perf.place, t);
    if (place) {
      this.object.position.fromArray(place.pos);
      this.object.rotation.set(0, (place.yaw || 0) * D2R, 0);
    }
    this.object.visible = place ? place.visible !== false : true;
    for (const j of JOINTS) {
      const v = sample(perf[j], t) || [0, 0, 0];
      this.joints[j].rotation.set(v[0] * D2R, v[1] * D2R, v[2] * D2R, 'YXZ');
    }
    const p = sample(perf.RootPos, t) || [0, 0, 0];
    this.joints.Root.position.set(this.rootRest.x + p[0], this.rootRest.y + p[1], this.rootRest.z + p[2]);
    const face = hold(perf.face, t);
    if (face && this.faceMat && this.faceMat.map !== this.faces[face]) {
      this.faceMat.map = this.faces[face];
      this.faceMat.needsUpdate = true;
    }
  }
}

// ------------------------------------------------------------------ grading pass
const GradeShader = {
  uniforms: {
    tDiffuse: { value: null }, time: { value: 0 },
    vignette: { value: 0.35 }, grain: { value: 0.035 },
    tint: { value: new THREE.Vector3(1, 1, 1) }, contrast: { value: 1.06 }, saturation: { value: 1.08 },
  },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform float time, vignette, grain, contrast, saturation; uniform vec3 tint;
    varying vec2 vUv;
    float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + time*7.0) * 43758.5453); }
    void main(){
      vec4 c = texture2D(tDiffuse, vUv);
      vec3 col = c.rgb * tint;
      float l = dot(col, vec3(0.2126,0.7152,0.0722));
      col = mix(vec3(l), col, saturation);
      col = (col - 0.18) * contrast + 0.18;
      vec2 d = vUv - 0.5; d.x *= 0.5625;
      col *= 1.0 - vignette * smoothstep(0.2, 0.75, length(d) * 1.6);
      col += (hash(vUv * 1000.0) - 0.5) * grain * (0.4 + l);
      gl_FragColor = vec4(max(col, 0.0), c.a);
    }`,
};

// ------------------------------------------------------------------ stage
export class Stage {
  /**
   * quality: URL flags let renders trade quality for speed (software rendering is slow):
   *   ?scale=0.67  internal resolution   ?msaa=0|2|4   ?ao=0  ?dof=0  ?bloom=0  ?shadows=pcf
   */
  constructor(container, { capture = false } = {}) {
    const q = new URLSearchParams(location.search);
    const scale = Number(q.get('scale') || 1), rw = Math.round(W * scale), rh = Math.round(H * scale);
    this.flags = { ao: q.get('ao') !== '0', dof: q.get('dof') !== '0', bloom: q.get('bloom') !== '0' };
    const r = (this.renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: capture, powerPreference: 'high-performance' }));
    r.setPixelRatio(1);
    r.setSize(rw, rh, false);
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = 1.0;
    r.shadowMap.enabled = true;
    r.shadowMap.type = q.get('shadows') === 'pcf' ? THREE.PCFSoftShadowMap : THREE.VSMShadowMap;
    container.appendChild(r.domElement);

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color('#05060a');
    const pmrem = new THREE.PMREMGenerator(r);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.3;

    this.camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 200);

    const target = new THREE.WebGLRenderTarget(rw, rh, { type: THREE.HalfFloatType, samples: Number(q.get('msaa') ?? 4) });
    const c = (this.composer = new EffectComposer(r, target));
    c.setPixelRatio(1);
    c.setSize(rw, rh);
    c.addPass(new RenderPass(this.scene, this.camera));
    this.ao = new GTAOPass(this.scene, this.camera, rw, rh);
    this.ao.updateGtaoMaterial({ radius: 0.9, distanceExponent: 1.5, thickness: 2, scale: 1.2, samples: 16 });
    this.ao.blendIntensity = 0.85;
    if (this.flags.ao) c.addPass(this.ao);
    this.dof = new BokehPass(this.scene, this.camera, { focus: 10, aperture: 0.0009, maxblur: 0.012 });
    if (this.flags.dof) c.addPass(this.dof);
    this.bloom = new UnrealBloomPass(new THREE.Vector2(rw / 2, rh / 2), 0.22, 0.5, 0.92);
    if (this.flags.bloom) c.addPass(this.bloom);
    this.grade = new ShaderPass(GradeShader);
    c.addPass(this.grade);
    c.addPass(new OutputPass());
  }

  async load(url) {
    const gltf = await new GLTFLoader().loadAsync(url);
    const aniso = this.renderer.capabilities.getMaxAnisotropy();
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true; o.receiveShadow = true;
      for (const k of ['map', 'emissiveMap']) if (o.material[k]) o.material[k].anisotropy = aniso;
    });
    return gltf;
  }

  /** Evaluate camera keys at time t. cam: { pos, target, fov, focus, shake, aperture } keyframe lists */
  applyCamera(cam, t) {
    const pos = sample(cam.pos, t), tgt = sample(cam.target, t);
    const shake = sample(cam.shake, t) ?? 0.03;
    this.camera.position.set(pos[0] + wobble(t, 1) * shake, pos[1] + wobble(t, 2) * shake, pos[2] + wobble(t, 3) * shake * 0.5);
    this.camera.lookAt(tgt[0] + wobble(t, 4) * shake * 1.5, tgt[1] + wobble(t, 5) * shake * 1.5, tgt[2]);
    this.camera.fov = sample(cam.fov, t) ?? 40;
    this.camera.updateProjectionMatrix();
    // focus distance = depth of the focus point along the view direction
    const f = new THREE.Vector3().fromArray(sample(cam.focus, t) || tgt);
    const dir = this.camera.getWorldDirection(new THREE.Vector3());
    this.dof.uniforms.focus.value = f.sub(this.camera.position).dot(dir);
    this.dof.uniforms.aperture.value = sample(cam.aperture, t) ?? 0.0009;
  }

  render(t) {
    this.grade.uniforms.time.value = t;
    this.composer.render();
  }
}
