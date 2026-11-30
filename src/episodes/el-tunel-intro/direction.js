/*
 * EL TÚNEL · intro animada (16:9). Castel narra en primera persona, como en la novela.
 *   1 galería: todos miran sus cuadros  2 nadie los entiende  3 la ventanita de «Maternidad»
 *   4 María, la única que la mira       5 primer plano de Castel 6 el túnel: «el pintor que mató…»
 * Coordinates: Three.js units. Gallery back wall (Maternidad) at z = -14.7; tunnel runs toward -z.
 */
export default function direction(T) {
  const L = (i) => T.lines[i].start, E = (i) => T.lines[i].end;
  const W = (i, k) => T.lines[i].words[k][0];
  const face = (from, to) => (Math.atan2(to[0] - from[0], to[1] - from[1]) * 180) / Math.PI;
  const head = (at, y = 4.6) => [at[0], y, at[1]];
  const SEPIA = { tint: [1.07, 1.0, 0.88], saturation: 0.8, vignette: 0.45 };
  const DARK = { tint: [0.95, 0.97, 1.05], saturation: 0.7, vignette: 0.7, exposure: 0.9 };
  const MARIA = [0.6, -9.4], CASTEL = [9, -3.5], WINDOW = [-1.8, 8.6, -14.7];
  const visitors = [
    { id: 'visitorA', at: [-15.5, -6], yaw: -90, pose: 'idle', expr: 'neutral' },
    { id: 'visitorB', at: [15.5, 5.5], yaw: 90, pose: 'idle', expr: 'neutral', seed: 1 },
    { id: 'extra4', at: [-11, -9], yaw: 180, pose: 'idle', expr: 'neutral', seed: 2 },
    { id: 'extra5', at: [-15, 5], yaw: -100, pose: 'idle', expr: 'neutral', seed: 3 },
    { id: 'castel', at: CASTEL, yaw: face(CASTEL, [0, -14]), pose: 'idle', expr: 'annoyed' },
  ];

  const shots = [
    { set: 'gallery', start: 0, end: L(1), grade: SEPIA,
      cam: { pos: [[0, [0, 8.5, 13.5]], [L(1), [0, 7.6, 10]]], target: [0, 4.6, -7], fov: 42 },
      cast: visitors },
    { set: 'gallery', start: L(1), end: L(2), grade: SEPIA, dof: true,
      cam: { pos: [[L(1), [4, 4.6, -1]], [L(2), [3.2, 4.6, -2]]], target: [0, 5.2, -11], fov: 34 },
      cast: [
        { id: 'visitorA', walk: { from: [-11, -8.2], to: [9, -8.2], t0: L(1) - 0.3, t1: L(2) + 1 }, expr: 'neutral' },
        { id: 'visitorB', walk: { from: [10, -6.6], to: [-10, -6.6], t0: L(1) - 0.3, t1: L(2) + 1 }, expr: 'neutral' },
        { id: 'extra4', walk: { from: [-6, -10], to: [8, -10], t0: L(1) - 1, t1: L(2) + 1.5 }, expr: 'neutral' },
      ] },
    // «Nadie…» — the tiny window in the painting
    { set: 'gallery', start: L(2), end: W(2, 1), grade: SEPIA, overlay: 'glow',
      cam: { pos: [[L(2), [-1.8, 8.6, -8.5]], [W(2, 1), [-1.8, 8.6, -10.5]]], target: WINDOW, fov: 26 },
      cast: [] },
    // «…excepto ella» — María, the only one who stops to look
    { set: 'gallery', start: W(2, 1), end: L(3), grade: SEPIA, dof: true,
      cam: { pos: [[W(2, 1), [5.2, 6.6, 0.5]], [L(3), [4.4, 6.5, -1.5]]], target: [-0.6, 6.2, -13], fov: 34 },
      cast: [{ id: 'maria', at: MARIA, yaw: face(MARIA, [-1.8, -14.7]), pose: 'idle', expr: 'neutral',
        do: (a) => a.add('Head', [-14, 0, 0]) },
      { id: 'castel', at: [12, 1], yaw: face([12, 1], MARIA), pose: 'idle', expr: 'annoyed' }] },
    // «Bastará decir que soy Juan Pablo Castel,»
    { set: 'gallery', start: L(3), end: L(4), grade: SEPIA, dof: true,
      cam: { pos: [[L(3), [6.2, 5.0, 1.6]], [L(4), [6.9, 4.9, 0.4]]], target: head(CASTEL, 4.5), fov: 28 },
      cast: [{ id: 'castel', at: CASTEL, yaw: face(CASTEL, [4, 4]), pose: 'idle', expr: 'annoyed' },
        { id: 'maria', at: MARIA, yaw: face(MARIA, [-1.8, -14.7]), pose: 'idle', expr: 'neutral' }] },
    // «…el pintor que mató a María Iribarne.» — alone in the tunnel
    { set: 'tunnel', start: L(4), end: T.endCard.start, grade: DARK, punch: [[W(4, 3), 0.12]],
      cam: { pos: [[L(4), [1.2, 3.2, 9]], [E(4), [0.8, 3.6, 4]]], target: (t) => [0, 3.6, -6 - (t - L(4)) * 1.6], fov: 38, shake: 0.02 },
      cast: [{ id: 'castel', walk: { from: [0, 0], to: [0, -9], t0: L(4), t1: E(4) + 0.6, pace: 1.1, amp: 26 }, yaw: 180, expr: 'annoyed' }] },
  ];

  const sfx = [[0, 'murmur', L(3)], [L(2), 'shimmer', W(2, 1) - L(2) + 1.2], [W(4, 3), 'boom'], [E(4) + 0.02, 'scratch'], [T.endCard.start, 'boom']];
  return { shots, sfx, sets: ['gallery', 'tunnel'] };
}
