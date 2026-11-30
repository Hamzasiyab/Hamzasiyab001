/*
 * Acting helpers: poses, walk cycles, lip-sync and faces for blocky (R6) actors.
 * Joint rotations are [x, y, z] degrees in Three.js space:
 *   x < 0 swings a limb forward/up, Arm z raises sideways (ArmL +z, ArmR -z), y = yaw.
 */
const D2R = Math.PI / 180;
const JOINTS = ['Root', 'Torso', 'Head', 'ArmL', 'ArmR', 'LegL', 'LegR'];

export class Actor {
  constructor(id, scene, faces) {
    this.id = id;
    this.object = scene;
    this.faces = faces;                         // { name: texture }
    this.j = Object.fromEntries(JOINTS.map((n) => [n, scene.getObjectByName(n)]));
    this.rootRest = this.j.Root.position.clone();
    scene.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true; o.receiveShadow = true;
      if (o.material.name === 'Face') { o.material = o.material.clone(); this.faceMat = o.material; }
      if (o.name === 'Phone') { this.phone = o; o.visible = false; }
      if (o.name === 'Knife') { this.knife = o; o.visible = false; }
    });
    this.object.visible = false;
  }

  /** Reset to a neutral standing pose before a shot applies its acting. */
  reset() {
    for (const n of JOINTS) this.j[n].rotation.set(0, 0, 0);
    this.j.Root.position.copy(this.rootRest);
    if (this.phone) this.phone.visible = false;
    if (this.knife) this.knife.visible = false;
  }

  rot(joint, [x, y, z]) { this.j[joint].rotation.set(x * D2R, y * D2R, z * D2R, 'YXZ'); }
  add(joint, [x, y, z]) {
    const r = this.j[joint].rotation;
    r.set(r.x + x * D2R, r.y + y * D2R, r.z + z * D2R, 'YXZ');
  }
  lift(y) { this.j.Root.position.y = this.rootRest.y + y; }

  place([x, z], yawDeg) {
    this.object.position.set(x, 0, z);
    this.object.rotation.set(0, yawDeg * D2R, 0);
    this.object.visible = true;
  }

  setFace(expr, open) {
    const tex = this.faces[`${this.id}_face_${expr}${open ? '_talk' : ''}`] || this.faces[`${this.id}_face_${expr}`];
    if (tex && this.faceMat.map !== tex) { this.faceMat.map = tex; this.faceMat.needsUpdate = true; }
  }
  headWorld() { return this.j.Head.getWorldPosition(this._v || (this._v = new (this.object.position.constructor)())); }
}

// ------------------------------------------------------------------ poses (t = seconds, s = per-actor seed)
const sin = Math.sin;
export const POSES = {
  idle(a, t, s = 0) {
    a.add('Torso', [1.2 * sin(t * 1.6 + s), 0, 0]);
    a.add('Head', [1.5 * sin(t * 1.1 + s * 2), 3 * sin(t * 0.7 + s), 0]);
    a.add('ArmL', [2 * sin(t * 1.6 + s), 0, 3]);
    a.add('ArmR', [2 * sin(t * 1.6 + s + 1), 0, -3]);
  },
  wave(a, t, s = 0) { POSES.idle(a, t, s); a.rot('ArmR', [0, 0, -150 + 18 * sin(t * 9 + s)]); a.add('Head', [0, 0, 6]); },
  cheer(a, t, s = 0) {
    const b = Math.abs(sin(t * 6 + s));
    a.rot('ArmL', [-10, 0, 150 + 15 * sin(t * 6 + s)]); a.rot('ArmR', [-10, 0, -150 - 15 * sin(t * 6 + s)]);
    a.lift(b * 0.35);
  },
  point(a, t, s = 0) { POSES.idle(a, t, s); a.rot('ArmR', [-90, 0, 4]); },
  phone(a, t, s = 0) { // filming with the phone held up in front
    POSES.idle(a, t, s); a.rot('ArmR', [-82, 0, 18]); a.rot('ArmL', [-70, 0, -22]); a.add('Head', [6, 0, 0]);
    if (a.phone) a.phone.visible = true;
  },
  call(a, t, s = 0) { // phone at the ear
    POSES.idle(a, t, s); a.rot('ArmR', [-150, 0, 28]); a.add('Head', [0, 0, -8]);
    if (a.phone) a.phone.visible = true;
  },
  shrug(a, t, s = 0, k = 1) {
    POSES.idle(a, t, s);
    a.rot('ArmL', [-25 * k, 0, 32 * k]); a.rot('ArmR', [-25 * k, 0, -32 * k]); a.add('Head', [0, 0, 8 * k]); a.add('Torso', [-3 * k, 0, 0]);
  },
  shout(a, t, s = 0) { // leaning in, arms tense
    a.rot('Torso', [10, 0, 0]); a.rot('Head', [-6 + 3 * sin(t * 14), 0, 0]);
    a.rot('ArmL', [-15, 0, 16 + 4 * sin(t * 12)]); a.rot('ArmR', [-15, 0, -16 - 4 * sin(t * 12)]);
  },
  flinch(a, t, s = 0) { a.rot('ArmL', [-30, 0, 28]); a.rot('ArmR', [-30, 0, -28]); a.rot('Torso', [-6, 0, 0]); a.rot('Head', [-8, 0, 0]); },
  facepalm(a, t, s = 0, k = 1) { // head in hands, k = 0..1 progress
    a.rot('ArmL', [-150 * k, 0, -18 * k]); a.rot('ArmR', [-150 * k, 0, 18 * k]); a.rot('Head', [24 * k, 0, 0]); a.rot('Torso', [8 * k, 0, 0]);
  },
  sit(a, t, s = 0) {
    POSES.idle(a, t, s);
    a.rot('LegL', [-90, 0, 0]); a.rot('LegR', [-90, 0, 0]); a.lift(0.9);
  },
  stab(a, t, s = 0, k = 0) { // knife raised high; k = 0..1 brings it down
    a.rot('ArmR', [-175 + 95 * k, 0, 12]); a.rot('ArmL', [-40, 0, 25]); a.rot('Torso', [6 + 14 * k, 0, 0]);
    a.rot('LegL', [-18, 0, 0]); a.rot('LegR', [14, 0, 0]);
    if (a.knife) a.knife.visible = true;
  },
  recoil(a, t, s = 0) { // falling back, arms up to protect
    a.rot('Torso', [-22, 0, 0]); a.rot('ArmL', [-130, 0, 30]); a.rot('ArmR', [-120, 0, -40]); a.rot('Head', [-12, 0, 0]);
    a.rot('LegL', [-40, 0, 0]); a.rot('LegR', [-10, 0, 0]); a.lift(-0.6);
  },
  argue(a, t, s = 0) { // gesturing at someone
    a.rot('ArmR', [-60 + 25 * sin(t * 5 + s), 0, 10]); a.rot('ArmL', [-20 + 15 * sin(t * 4 + s), 0, -12]);
    a.rot('Head', [-4 + 4 * sin(t * 7 + s), 10 * sin(t * 2 + s), 0]); a.rot('Torso', [5, 6 * sin(t * 2 + s), 0]);
  },
  gossip(a, t, s = 0) { // leaning in to whisper
    POSES.idle(a, t, s); a.rot('Torso', [6, 0, 0]); a.rot('ArmR', [-40, 0, 20]); a.add('Head', [4, 0, 10 * sin(t * 3 + s)]);
  },
  present(a, t, s = 0) { POSES.idle(a, t, s); a.rot('ArmL', [-50, 0, 40]); a.rot('ArmR', [-50, 0, -40]); },
  handsHips(a, t, s = 0) { POSES.idle(a, t, s); a.rot('ArmL', [10, 0, 28]); a.rot('ArmR', [10, 0, -28]); },
};

/** Walk cycle. pace = cycles per second. */
export function walk(a, t, pace = 1.7, amp = 34, s = 0) {
  const p = t * pace * Math.PI * 2 + s;
  a.rot('LegL', [amp * sin(p), 0, 0]); a.rot('LegR', [-amp * sin(p), 0, 0]);
  a.rot('ArmL', [-amp * 0.9 * sin(p), 0, 3]); a.rot('ArmR', [amp * 0.9 * sin(p), 0, -3]);
  a.rot('Torso', [2, 0, 0]);
  a.lift(Math.abs(sin(p)) * 0.12);
}

/** Talking adds small head motion; returns whether the mouth is open this frame. */
export function lipsync(timeline, id, t) {
  for (const l of timeline.lines) {
    if (l.who !== id || l.vo || t < l.start || t > l.end) continue;
    const v = l.mouth[Math.floor((t - l.start) * 30)] ?? 0;
    return { speaking: true, open: v > 0.33, level: v };
  }
  return { speaking: false, open: false, level: 0 };
}
