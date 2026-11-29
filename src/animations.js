import * as THREE from 'three';

/*
 * Animation library for the blocky character.
 * Each animation is a list of keyframes: { t: seconds, <Joint>: [x, y, z] (degrees) }.
 * Joints match the pivot names exported from Blender:
 *   Root (position + rotation), Torso, Head, ArmL, ArmR, LegL, LegR
 * Root also accepts `pos: [x, y, z]` offsets (in model units).
 * Add a new animation by adding an entry to ANIMATIONS — it shows up in the UI automatically.
 */
export const ANIMATIONS = {
  Idle: {
    loop: true,
    keys: [
      { t: 0,   Torso: [0, 0, 0],  Head: [0, 0, 0],   ArmL: [0, 0, 4],  ArmR: [0, 0, -4] },
      { t: 1.2, Torso: [2, 0, 0],  Head: [-4, 8, 0],  ArmL: [3, 0, 7],  ArmR: [3, 0, -7] },
      { t: 2.4, Torso: [0, 0, 0],  Head: [0, 0, 0],   ArmL: [0, 0, 4],  ArmR: [0, 0, -4] },
    ],
  },
  Walk: {
    loop: true,
    keys: [
      { t: 0,    ArmL: [-35, 0, 0], ArmR: [35, 0, 0],  LegL: [35, 0, 0],  LegR: [-35, 0, 0], pos: [0, 0, 0] },
      { t: 0.25, ArmL: [0, 0, 0],   ArmR: [0, 0, 0],   LegL: [0, 0, 0],   LegR: [0, 0, 0],   pos: [0, 0.12, 0] },
      { t: 0.5,  ArmL: [35, 0, 0],  ArmR: [-35, 0, 0], LegL: [-35, 0, 0], LegR: [35, 0, 0],  pos: [0, 0, 0] },
      { t: 0.75, ArmL: [0, 0, 0],   ArmR: [0, 0, 0],   LegL: [0, 0, 0],   LegR: [0, 0, 0],   pos: [0, 0.12, 0] },
      { t: 1.0,  ArmL: [-35, 0, 0], ArmR: [35, 0, 0],  LegL: [35, 0, 0],  LegR: [-35, 0, 0], pos: [0, 0, 0] },
    ],
  },
  Run: {
    loop: true,
    keys: [
      { t: 0,    Torso: [10, 0, 0], ArmL: [-70, 0, 0], ArmR: [70, 0, 0],  LegL: [60, 0, 0],  LegR: [-60, 0, 0], pos: [0, 0, 0] },
      { t: 0.15, Torso: [10, 0, 0], ArmL: [0, 0, 0],   ArmR: [0, 0, 0],   LegL: [0, 0, 0],   LegR: [0, 0, 0],   pos: [0, 0.35, 0] },
      { t: 0.3,  Torso: [10, 0, 0], ArmL: [70, 0, 0],  ArmR: [-70, 0, 0], LegL: [-60, 0, 0], LegR: [60, 0, 0],  pos: [0, 0, 0] },
      { t: 0.45, Torso: [10, 0, 0], ArmL: [0, 0, 0],   ArmR: [0, 0, 0],   LegL: [0, 0, 0],   LegR: [0, 0, 0],   pos: [0, 0.35, 0] },
      { t: 0.6,  Torso: [10, 0, 0], ArmL: [-70, 0, 0], ArmR: [70, 0, 0],  LegL: [60, 0, 0],  LegR: [-60, 0, 0], pos: [0, 0, 0] },
    ],
  },
  Jump: {
    loop: true,
    keys: [
      { t: 0,    ArmL: [0, 0, 0],    ArmR: [0, 0, 0],    LegL: [0, 0, 0],   LegR: [0, 0, 0],   pos: [0, 0, 0] },
      { t: 0.2,  ArmL: [20, 0, 10],  ArmR: [20, 0, -10], LegL: [-25, 0, 0], LegR: [-25, 0, 0], Torso: [12, 0, 0], pos: [0, -0.4, 0] },
      { t: 0.55, ArmL: [-170, 0, 0], ArmR: [-170, 0, 0], LegL: [0, 0, 0],   LegR: [0, 0, 0],   Torso: [0, 0, 0],  pos: [0, 3.2, 0] },
      { t: 0.9,  ArmL: [-150, 0, 20],ArmR: [-150, 0, -20],LegL: [15, 0, 0], LegR: [-10, 0, 0], Torso: [0, 0, 0],  pos: [0, 0.2, 0] },
      { t: 1.05, ArmL: [10, 0, 10],  ArmR: [10, 0, -10], LegL: [-20, 0, 0], LegR: [-20, 0, 0], Torso: [10, 0, 0], pos: [0, -0.35, 0] },
      { t: 1.5,  ArmL: [0, 0, 0],    ArmR: [0, 0, 0],    LegL: [0, 0, 0],   LegR: [0, 0, 0],   Torso: [0, 0, 0],  pos: [0, 0, 0] },
    ],
  },
  Wave: {
    loop: true,
    keys: [
      { t: 0,   ArmR: [0, 0, -160],   Head: [0, -10, 5] },
      { t: 0.3, ArmR: [0, 0, -135],   Head: [0, -10, 5] },
      { t: 0.6, ArmR: [0, 0, -165],   Head: [0, -10, 5] },
      { t: 0.9, ArmR: [0, 0, -135],   Head: [0, -10, 5] },
      { t: 1.2, ArmR: [0, 0, -160],   Head: [0, -10, 5] },
    ],
  },
  Dance: {
    loop: true,
    keys: [
      { t: 0,   Root: [0, 0, 0],   Torso: [0, 0, 8],   Head: [0, 0, -8],  ArmL: [0, 0, 130],  ArmR: [0, 0, -40],  LegL: [0, 0, 6],  LegR: [0, 0, 0],  pos: [0, 0, 0] },
      { t: 0.4, Root: [0, 45, 0],  Torso: [0, 0, 0],   Head: [10, 0, 0],  ArmL: [-90, 0, 0],  ArmR: [-90, 0, 0],  LegL: [0, 0, 0],  LegR: [0, 0, 0],  pos: [0, 0.3, 0] },
      { t: 0.8, Root: [0, 0, 0],   Torso: [0, 0, -8],  Head: [0, 0, 8],   ArmL: [0, 0, 40],   ArmR: [0, 0, -130], LegL: [0, 0, 0],  LegR: [0, 0, -6], pos: [0, 0, 0] },
      { t: 1.2, Root: [0, -45, 0], Torso: [0, 0, 0],   Head: [10, 0, 0],  ArmL: [-90, 0, 0],  ArmR: [-90, 0, 0],  LegL: [0, 0, 0],  LegR: [0, 0, 0],  pos: [0, 0.3, 0] },
      { t: 1.6, Root: [0, 0, 0],   Torso: [0, 0, 8],   Head: [0, 0, -8],  ArmL: [0, 0, 130],  ArmR: [0, 0, -40],  LegL: [0, 0, 6],  LegR: [0, 0, 0],  pos: [0, 0, 0] },
    ],
  },
};

const JOINTS = ['Root', 'Torso', 'Head', 'ArmL', 'ArmR', 'LegL', 'LegR'];
const D2R = Math.PI / 180;

/** Convert a keyframe definition into a THREE.AnimationClip that targets pivots by name. */
export function buildClip(name, def, restPositions) {
  const tracks = [];
  const euler = new THREE.Euler();
  const q = new THREE.Quaternion();

  for (const joint of JOINTS) {
    // Every clip drives every joint (missing = rest pose) so blending never leaves a limb stuck.
    const times = [], values = [];
    for (const k of def.keys) {
      const [x, y, z] = k[joint] || [0, 0, 0];
      euler.set(x * D2R, y * D2R, z * D2R, 'YXZ');
      q.setFromEuler(euler);
      times.push(k.t);
      values.push(q.x, q.y, q.z, q.w);
    }
    tracks.push(new THREE.QuaternionKeyframeTrack(`${joint}.quaternion`, times, values));
  }

  const rest = restPositions.Root;
  tracks.push(new THREE.VectorKeyframeTrack(
    'Root.position',
    def.keys.map((k) => k.t),
    def.keys.flatMap((k) => {
      const p = k.pos || [0, 0, 0];
      return [rest.x + p[0], rest.y + p[1], rest.z + p[2]];
    }),
  ));
  const duration = Math.max(...def.keys.map((k) => k.t));
  return new THREE.AnimationClip(name, duration, tracks);
}
