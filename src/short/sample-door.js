/*
 * Sample short: "She just watches" — 4 s, 9:16, two shots.
 *
 *   Shot 1 (0–2 s)  medium close-up, slow push-in. The boy hears the door handle behind him,
 *                   flinches and looks over his shoulder.
 *   Shot 2 (2–4 s)  over-the-shoulder toward the door. It creaks open; his sister stands in the
 *                   dark hallway, staring.
 *
 * All values are in Three.js world units (Y-up). Joint rotations are [x, y, z] degrees:
 * x = pitch (nod / swing), y = yaw (turn), z = roll (tilt / raise sideways).
 * Each key is [time, value, easing?] — easing shapes the segment that ends at that key.
 */
const BOY_POS = [-1.6, 0, 1.5];
const GIRL_POS = [-4.6, 0, -11.9];

export default {
  title: 'She just watches',
  duration: 4,
  fps: 30,

  captions: [
    [0.08, 'my'], [0.36, 'sister'], [0.7, 'never'], [1.02, 'knocks...'],
    [2.08, 'she'], [2.34, 'just'], [2.62, 'watches'],
  ],

  shots: [
    {
      start: 0, end: 2,
      camera: {
        pos: [[0, [-1.2, 4.3, 11.2]], [2, [-1.45, 4.4, 8.4], 'linear']],
        target: [[0, [-1.6, 3.75, 1.5]], [2, [-1.6, 3.95, 1.5], 'linear']],
        focus: [[0, [-1.6, 4.6, 2.1]]],
        fov: [[0, 38]],
        aperture: [[0, 0.0011]],
        shake: [[0, 0.02], [1.18, 0.02], [1.26, 0.07, 'out'], [1.7, 0.025]],
      },
      grade: { tint: [1.03, 1.0, 0.96], vignette: 0.32, exposure: 1.0 },
    },
    {
      start: 2, end: 4,
      camera: {
        pos: [[2, [1.55, 5.35, 7.9]], [4, [1.15, 5.25, 6.4], 'linear']],
        target: [[2, [-4.6, 4.2, -11.9]], [4, [-4.6, 4.35, -11.9], 'linear']],
        focus: [[2, [-4.6, 4.5, -11.9]]],
        fov: [[2, 33], [4, 30, 'linear']],
        aperture: [[2, 0.0008]],
        shake: [[2, 0.03]],
      },
      grade: { tint: [0.9, 0.96, 1.07], vignette: 0.55, exposure: 0.82 },
    },
  ],

  door: [[0, 0], [2.3, 0], [2.42, -5, 'out'], [3.4, -64], [4, -70, 'out']],

  // sound cues: [time, type, duration?]  (synthesised by scripts/make-sfx.mjs)
  sfx: [[0, 'drone', 4], [1.12, 'click'], [1.2, 'click'], [1.24, 'hit'], [1.85, 'whoosh'], [2.4, 'creak', 1.0], [3.05, 'buzz', 0.25]],

  // flicker of the hallway light during the reveal (multiplier)
  hallLight: [[0, 1], [3.0, 1], [3.06, 0.35, 'linear'], [3.12, 1.0, 'linear'], [3.2, 0.6, 'linear'], [3.28, 1, 'linear']],

  cast: {
    boy: {
      model: 'boy', faces: ['boy_face_annoyed', 'boy_face_shock'],
      perf: {
        place: [[0, { pos: BOY_POS, yaw: 0 }], [2, { pos: BOY_POS, yaw: -163 }]],
        face: [[0, 'boy_face_annoyed'], [1.22, 'boy_face_shock']],
        Head: [[0, [0, 0, 0]], [0.6, [-3, 5, 0]], [1.15, [0, 3, 0]], [1.42, [-4, -50, 3], 'back'], [1.99, [-2, -55, 2]],
          [2.0, [2, 0, 0], 'step'], [4, [5, -4, 0]]],
        Torso: [[0, [0, 0, 0]], [1.0, [1.5, 0, 0]], [1.15, [0, 0, 0]], [1.4, [-3, -14, 0], 'back'], [1.99, [-2, -16, 0]],
          [2.0, [0, 0, 0], 'step'], [4, [2, 0, 0]]],
        ArmL: [[0, [0, 0, 3]], [1.15, [1, 0, 4]], [1.35, [-14, 0, 11], 'back'], [1.99, [-11, 0, 9]],
          [2.0, [0, 0, 3], 'step'], [4, [-4, 0, 4]]],
        ArmR: [[0, [0, 0, -3]], [1.15, [1, 0, -4]], [1.35, [-16, 0, -13], 'back'], [1.99, [-13, 0, -10]],
          [2.0, [0, 0, -3], 'step'], [4, [-4, 0, -4]]],
        RootPos: [[0, [0, 0, 0]], [1.15, [0, 0, 0]], [1.27, [0, 0.14, 0], 'out'], [1.45, [0, 0, 0], 'in']],
      },
    },
    girl: {
      model: 'girl', faces: ['girl_face_stare'],
      perf: {
        place: [[0, { pos: GIRL_POS, yaw: 0 }]],
        face: [[0, 'girl_face_stare']],
        Head: [[0, [0, 0, 0]], [3.1, [0, 0, 0]], [3.95, [3, 0, 12]]],
        ArmL: [[0, [0, 0, 2]]],
        ArmR: [[0, [0, 0, -2]]],
      },
    },
  },
};
