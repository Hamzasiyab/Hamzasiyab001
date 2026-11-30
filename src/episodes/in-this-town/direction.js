/*
 * "IN THIS TOWN" — shot list. Pure data + small functions; timings come from the voice
 * timeline (public/episodes/in-this-town/timeline.json) so shots stay in sync with the dialogue.
 *
 * Coordinates: Three.js world units (Y up). Sets share the origin; only the shot's set is shown.
 * Actor entry: { id, at:[x,z] | walk:{from,to,t0,t1,pace}, yaw (deg, 0 = facing +z / camera side),
 *                expr, pose, y (height offset), seed, k:(t)=>0..1 for progressive poses }
 * Camera: pos/target are [x,y,z] or keyframes [[t,[x,y,z]],...]; fov likewise; dof: true on close-ups.
 */
export default function direction(T) {
  const L = (i) => T.lines[i].start, E = (i) => T.lines[i].end;
  const W = (i, k) => T.lines[i].words[k][0];
  const scratch = (i) => E(i) + 0.6;                  // end of the record-scratch freeze after line i
  const ramp = (t0, t1) => (t) => Math.min(1, Math.max(0, (t - t0) / (t1 - t0)));
  const face = (from, to) => (Math.atan2(to[0] - from[0], to[1] - from[1]) * 180) / Math.PI;
  const head = (at, y = 4.6) => [at[0], y, at[1]];
  /** camera in front of a subject: yaw = subject facing, ang = orbit offset (deg), d = distance */
  const front = (at, yaw, d, ang = 0, y = 4.8) => {
    const a = ((yaw + ang) * Math.PI) / 180;
    return [at[0] + Math.sin(a) * d, y, at[1] + Math.cos(a) * d];
  };

  // ---------------------------------------------------------------- recurring blocking
  const PLAZA_CROWD = [
    ['extra1', 104, -22], ['extra2', 108, -21], ['extra3', 112, -22], ['extra4', 116, -21], ['student', 100, -20],
    ['extra5', 106, -26], ['extra6', 110, -25.5], ['student1', 114, -26], ['student2', 118, -25], ['neighbour', 102, -25],
  ];
  const SEATS = [ // hall audience (row z, seat x)
    ['extra1', -5.5, -6], ['extra2', 3.5, -6], ['student', 6.5, -6], ['neighbour', -8.5, -6], ['mum', -5.5, -2], ['dad', -8.5, -2],
    ['extra3', 3.5, -2], ['student1', 9.5, -2], ['extra4', -11.5, 2], ['student2', 6.5, 2], ['extra5', 3.5, 2], ['extra6', -5.5, 2],
    ['extra1#2', 12.5, -6], ['extra3#2', -14.5, -2],
  ];
  const seated = (pose = 'sit', expr = 'neutral') => SEATS.map(([id, x, z], n) => ({ id, at: [x, z], yaw: 180, pose, expr, seed: n, lift: 0.35 }));
  const crowdFacingAlex = (pose, expr) => SEATS.map(([id, x, z], n) => ({ id, at: [x, z], yaw: face([x, z], ALEX_HALL), pose, expr, seed: n, lift: 0.35, sitting: true }));
  const MAYOR = { id: 'mayor', at: [0, -25.6], yaw: 0, y: 2.2 };
  const ALEX_HALL = [0, -16];   // open floor between the front row and the stage

  const shots = [
    // ============================================================ 1 · introduction (town)
    { set: 'town', start: 0, end: L(1),
      cam: { pos: [[0, [-112, 19, -13]], [L(1), [-88, 14, -14]]], target: [[0, [-60, 2, -26]], [L(1), [-52, 3, -27]]], fov: 50 },
      cast: [
        { id: 'extra1', walk: { from: [-86, -24], to: [-64, -24], t0: 0, t1: 3 }, expr: 'happy' },
        { id: 'extra5', walk: { from: [-86, -25.6], to: [-64, -25.6], t0: 0, t1: 3 }, expr: 'happy', seed: 0.4 },
        { id: 'extra3', walk: { from: [-20, -5], to: [-42, -5], t0: 0, t1: 3 }, expr: 'happy' },
        { id: 'extra4', walk: { from: [-20, -3.4], to: [-42, -3.4], t0: 0, t1: 3 }, expr: 'happy', seed: 0.5 },
        { id: 'extra2', at: [-38, -29], yaw: 10, pose: 'wave', expr: 'happy' },
        { id: 'extra6', at: [-58, -29], yaw: -10, pose: 'wave', expr: 'happy', seed: 2 },
      ] },
    { set: 'town', start: L(1), end: W(1, 4), dof: true,
      cam: { pos: [[L(1), [-11.2, 5.0, -20.5]], [W(1, 4), [-11.4, 4.9, -22]]], target: head([-12, -29], 4.3), fov: 34 },
      cast: [{ id: 'dad', at: [-12, -29], yaw: 5, pose: 'wave', expr: 'happy' },
        { id: 'extra2', at: [-9.2, -30], yaw: -20, pose: 'idle', expr: 'happy' }] },
    { set: 'town', start: W(1, 4), end: W(1, 8), dof: true,
      cam: { pos: [[W(1, 4), [-15.2, 5.0, -21]], [W(1, 8), [-15.0, 4.9, -22.5]]], target: head([-16, -29.5], 4.3), fov: 34 },
      cast: [{ id: 'mum', at: [-16, -29.5], yaw: -5, pose: 'wave', expr: 'happy' },
        { id: 'extra3', at: [-18.8, -30.5], yaw: 25, pose: 'idle', expr: 'happy' }] },
    { set: 'school', start: W(1, 8), end: W(1, 12), dof: true,
      cam: { pos: [[W(1, 8), [0, 5.2, 0]], [W(1, 12), [0, 5.0, -2.5]]], target: [0, 4.0, -12], fov: 40 },
      cast: [{ id: 'extra5', at: [-2.4, -11], yaw: 10, pose: 'wave', expr: 'happy' },
        { id: 'extra4', at: [2.4, -11.5], yaw: -10, pose: 'present', expr: 'happy', seed: 1 }] },
    { set: 'town', start: W(1, 12), end: L(2), dof: true,
      cam: { pos: [[W(1, 12), [115.5, 8.2, -25]], [L(2), [114.8, 8.0, -27]]], target: [111.4, 6.6, -35.6], fov: 32 },
      cast: [{ ...MAYOR, at: [111.4, -35.6], y: 1.6, pose: 'wave', expr: 'happy' }] },
    { set: 'town', start: L(2), end: L(3), punch: [[W(2, 1), 0.12]],
      cam: { pos: [110, 8.5, -33], target: [110, 3.5, -20], fov: 52, shake: 0.06 },
      cast: [...PLAZA_CROWD.map(([id, x, z], n) => ({ id, at: [x, z], yaw: 180 + face([x, z], [110, -33]) - 180, pose: 'cheer', expr: 'happy', seed: n })),
        { ...MAYOR, at: [110, -35.6], y: 1.6, pose: 'cheer', expr: 'happy' }] },
    { set: 'town', start: L(3), end: T.scenes[1].start, dof: true, punch: [[W(3, 7), 0.1]],
      cam: { pos: [[L(3), [0.5, 4.6, -9.5]], [T.scenes[1].start, [0.2, 4.7, -15.5]]], target: head([0, -23]), fov: 36 },
      cast: [{ id: 'alex', at: [0, -23], yaw: 0, pose: 'idle', expr: 'annoyed',
        do: (a, t, P) => { if (t > W(3, 7)) P.shrug(a, t, 0, ramp(W(3, 7), W(3, 7) + 0.25)(t)); } },
      { id: 'extra3', walk: { from: [-14, -25.6], to: [12, -25.6], t0: L(3), t1: L(3) + 6 }, expr: 'happy' },
      { id: 'extra4', walk: { from: [-15.8, -25.6], to: [10.2, -25.6], t0: L(3), t1: L(3) + 6 }, expr: 'happy', seed: 0.5 }] },

    // ============================================================ 2 · arrival
    { set: 'town', start: T.scenes[1].start, end: W(5, 2),
      cam: { pos: [[T.scenes[1].start, [-3, 5.5, -9]], [W(5, 2), [-6, 5.3, -12]]], target: [[T.scenes[1].start, [-13, 4, -29]], [W(5, 2), [-12, 4, -29]]], fov: 38 },
      cast: [{ id: 'alex', at: [-12, -26], yaw: 0, pose: 'idle', expr: 'neutral',
        do: (a, t) => a.add('Head', [0, 35 * Math.sin((t - 13) * 0.9), 0]) },
      { id: 'mum', at: [-15.5, -30], yaw: 20, pose: 'handsHips', expr: 'happy' },
      { id: 'dad', at: [-8.8, -30], yaw: -15, pose: 'idle', expr: 'happy' }] },
    { set: 'home', start: W(5, 2), end: L(6),
      cam: { pos: [[W(5, 2), [-1.2, 6.2, 12.5]], [L(6), [-1.3, 5.8, 10]]], target: [-1.3, 3.8, -4], fov: 46 },
      cast: [{ id: 'mum', at: [0.6, -3.6], yaw: -62, pose: 'present', expr: 'happy' },   // cheated toward camera
        { id: 'alex', at: [-3.2, -4.4], yaw: 45, pose: 'idle', expr: 'neutral' },
        { id: 'dad', at: [2.8, 2.5], yaw: 90, pose: 'sit', expr: 'happy', lift: 0.75 }] },
    { set: 'home', start: L(6), end: E(6) + 0.1, dof: true,
      cam: { pos: front([0.5, -3], face([0.5, -3], [-5, -5]), 6.5, 25), target: head([0.5, -3]), fov: 32 },
      cast: [{ id: 'mum', at: [0.5, -3], yaw: face([0.5, -3], [-5, -5]), pose: 'point', expr: 'happy' },
        { id: 'alex', at: [-5, -5], yaw: face([-5, -5], [0.5, -3]), pose: 'idle', expr: 'neutral' }] },
    { set: 'town', start: E(6) + 0.1, end: T.scenes[2].start, dof: true,
      cam: { pos: (t) => [-14 + (t - E(6)) * 2.6 + 5, 5.0, -18], target: (t) => [-14 + (t - E(6)) * 2.6, 4.3, -24.8], fov: 36 },
      cast: [{ id: 'alex', walk: { from: [-14, -24.8], to: [-14 + 2.6 * 2.6, -24.8], t0: E(6), t1: E(6) + 2.6, pace: 1.5 }, expr: 'neutral' },
        { id: 'extra2', walk: { from: [4, -26.5], to: [-10, -26.5], t0: E(6), t1: E(6) + 3 }, expr: 'happy' },
        { id: 'extra6', walk: { from: [4, -28], to: [-10, -28], t0: E(6), t1: E(6) + 3 }, expr: 'happy', seed: 0.5 }] },

    // ============================================================ 3 · discovery (school)
    { set: 'school', start: T.scenes[2].start, end: L(9),
      cam: { pos: [[T.scenes[2].start, [0, 5.2, -24]], [L(9), [0, 5.1, -21]]], target: (t) => [0, 4.2, -50 + (t - T.scenes[2].start) * 3.1], fov: 42 },
      cast: [{ id: 'alex', walk: { from: [0, -52], to: [0, -38], t0: T.scenes[2].start, t1: L(9), pace: 1.5 }, expr: 'neutral' },
        { id: 'student1', at: [-5.6, -42], yaw: 90, pose: 'gossip', expr: 'smug' },
        { id: 'extra6', at: [-5.6, -39], yaw: 110, pose: 'idle', expr: 'neutral', seed: 1 },
        { id: 'student2', at: [5.6, -45], yaw: -90, pose: 'idle', expr: 'neutral' },
        { id: 'student', at: [5.2, -36], yaw: -120, pose: 'idle', expr: 'happy' }] },
    { set: 'school', start: L(9), end: L(10), dof: true,
      cam: { pos: [-4.6, 5.0, -32.4], target: head([1.6, -36]), fov: 32 },
      cast: [{ id: 'student', at: [1.6, -36], yaw: -90, pose: 'idle', expr: 'happy' }, { id: 'alex', at: [-1.6, -36], yaw: 90, pose: 'idle', expr: 'neutral' }] },
    { set: 'school', start: L(10), end: L(11), dof: true,
      cam: { pos: [4.6, 5.0, -32.4], target: head([-1.6, -36]), fov: 32 },
      cast: [{ id: 'alex', at: [-1.6, -36], yaw: 90, pose: 'idle', expr: 'neutral' }, { id: 'student', at: [1.6, -36], yaw: -90, pose: 'idle', expr: 'happy' }] },
    { set: 'school', start: L(11), end: scratch(11), dof: true, punch: [[L(11) + 0.15, 0.18]],
      cam: { pos: [-4.0, 5.0, -33.4], target: head([1.6, -36]), fov: 30, shake: 0.06 },
      cast: [{ id: 'student', at: [1.6, -36], yaw: -90, pose: 'flinch', expr: 'shock' }, { id: 'alex', at: [-1.6, -36], yaw: 90, pose: 'idle', expr: 'neutral' }] },
    { set: 'school', start: scratch(11), end: T.scenes[3].start, dof: true,
      cam: { pos: [[scratch(11), [3.6, 4.9, -33.2]], [T.scenes[3].start, [2.6, 4.8, -34.2]]], target: head([-1.6, -36]), fov: 28 },
      cast: [{ id: 'alex', at: [-1.6, -36], yaw: 90, pose: 'flinch', expr: 'shock' }, { id: 'student', at: [1.6, -36], yaw: -90, pose: 'flinch', expr: 'shock' }] },

    // ============================================================ 4 · everyone finds out
    { set: 'school', start: T.scenes[3].start, end: W(12, 4),
      cam: { pos: [[T.scenes[3].start, [0, 8, -20]], [W(12, 4), [0, 7, -24]]], target: [0, 3.5, -36], fov: 46 },
      cast: [{ id: 'alex', at: [0, -36], yaw: 0, pose: 'idle', expr: 'annoyed' },
        { id: 'student', at: [3.4, -32], yaw: face([3.4, -32], [0, -36]), pose: 'phone', expr: 'smug' },
        { id: 'student1', at: [-3.6, -32.5], yaw: face([-3.6, -32.5], [0, -36]), pose: 'phone', expr: 'shock', seed: 1 },
        { id: 'extra1', at: [4.6, -39.5], yaw: face([4.6, -39.5], [0, -36]), pose: 'phone', expr: 'happy', seed: 2 },
        { id: 'extra6', at: [-4.8, -40], yaw: face([-4.8, -40], [0, -36]), pose: 'phone', expr: 'shock', seed: 3 },
        { id: 'student2', at: [5.5, -44], yaw: -100, pose: 'gossip', expr: 'smug' },
        { id: 'extra3', at: [-5.5, -45], yaw: 100, pose: 'gossip', expr: 'shock', seed: 2 }] },
    { set: 'school', start: W(12, 4), end: L(13), overlay: 'rec',
      cam: { pos: [3.2, 5.2, -31.6], target: head([0, -36], 4.2), fov: 38, shake: 0.05 },
      cast: [{ id: 'alex', at: [0, -36], yaw: 30, pose: 'idle', expr: 'annoyed' }, { id: 'extra6', at: [-4.8, -40], yaw: 50, pose: 'phone', expr: 'shock', seed: 3 }] },
    { set: 'school', start: L(13), end: L(14), dof: true,
      cam: { pos: [[L(13), [-3.0, 4.5, -25.5]], [L(14), [-3.2, 4.6, -27]]], target: head([-3.6, -32.5]), fov: 34, shake: 0.05 },
      cast: [{ id: 'student1', at: [-3.6, -32.5], yaw: 5, pose: 'present', expr: 'shock' },
        { id: 'alex', at: [0, -36], yaw: 0, pose: 'idle', expr: 'annoyed' }] },
    { set: 'school', start: L(14), end: E(14) + 0.1, dof: true,
      cam: { pos: front([5.5, -44], -60, 6.5, 0, 4.9), target: head([5.5, -44]), fov: 32, shake: 0.05 },
      cast: [{ id: 'student2', at: [5.5, -44], yaw: -60, pose: 'call', expr: 'shock' }] },
    { set: 'school', start: E(14) + 0.1, end: T.scenes[4].start, dof: true, overlay: 'notifications',
      cam: { pos: [[E(14) + 0.1, [0.4, 5.0, -30.5]], [T.scenes[4].start, [0.3, 4.9, -31.5]]], target: head([0, -36], 4.3), fov: 32 },
      cast: [{ id: 'alex', at: [0, -36], yaw: 0, pose: 'phone', expr: 'shock' },
        { id: 'student', at: [3.4, -38.5], yaw: -40, pose: 'phone', expr: 'smug' }, { id: 'student1', at: [-3.6, -39], yaw: 40, pose: 'phone', expr: 'shock', seed: 1 }] },

    // ============================================================ 5 · neighbours (street)
    { set: 'town', start: T.scenes[4].start, end: L(16),
      cam: { pos: (t) => [22 + (t - T.scenes[4].start) * 2.4, 5.4, -13], target: (t) => [24 + (t - T.scenes[4].start) * 2.4, 3.8, -25], fov: 42 },
      cast: [{ id: 'alex', walk: { from: [20, -24.5], to: [29, -24.5], t0: T.scenes[4].start, t1: L(16) }, expr: 'annoyed' },
        { id: 'neighbour', at: [30, -29.5], yaw: face([30, -29.5], [26, -24.5]), pose: 'handsHips', expr: 'smug' },
        { id: 'extra4', at: [40, -30], yaw: -40, pose: 'phone', expr: 'shock' },
        { id: 'extra5', at: [16, -30.5], yaw: 30, pose: 'idle', expr: 'smug', seed: 2 }] },
    { set: 'town', start: L(16), end: L(17), dof: true,
      cam: { pos: [33.2, 5.4, -22.2], target: head([30, -29.5], 4.4), fov: 30 },
      cast: [{ id: 'neighbour', at: [30, -29.5], yaw: face([30, -29.5], [29, -24.5]), pose: 'idle', expr: 'smug' },
        { id: 'alex', at: [29, -24.5], yaw: face([29, -24.5], [30, -29.5]), pose: 'idle', expr: 'annoyed' }] },
    { set: 'town', start: L(17), end: E(17) + 0.3, dof: true, punch: [[L(17) + 0.2, 0.15]],
      cam: { pos: [[L(17), [30.2, 3.0, -29]], [E(17), [29.7, 3.4, -28]]], target: head([29, -24.5], 4.9), fov: 34, shake: 0.06 },
      cast: [{ id: 'alex', at: [29, -24.5], yaw: face([29, -24.5], [30, -29.5]), pose: 'shout', expr: 'angry' }] },
    { set: 'town', start: E(17) + 0.3, end: T.scenes[5].start,
      cam: { pos: [23, 5.2, -16], target: [31, 3.4, -25], fov: 40 },
      cast: [{ id: 'alex', walk: { from: [29, -24.5], to: [36, -24.5], t0: E(17) + 0.3, t1: T.scenes[5].start + 0.5, pace: 2 }, expr: 'angry' },
        { id: 'neighbour', at: [30, -29.5], yaw: 30, pose: 'idle', expr: 'shock' },
        { id: 'extra4', at: [40, -30], yaw: -60, pose: 'phone', expr: 'shock' }] },

    // ============================================================ 6 · parents (living room)
    { set: 'home', start: T.scenes[5].start, end: L(19),
      cam: { pos: [[T.scenes[5].start, [11, 8.5, 13]], [L(19), [9, 7.5, 10.5]]], target: [0, 3, -3], fov: 42 },
      cast: [{ id: 'dad', at: [2.8, 2.5], yaw: 90, pose: 'sit', expr: 'happy', lift: 0.75 },
        { id: 'mum', at: [6.5, -4.5], yaw: face([6.5, -4.5], [-3, -5]), pose: 'idle', expr: 'happy' },
        { id: 'alex', walk: { from: [-7, -9.5], to: [-3, -5], t0: T.scenes[5].start, t1: L(19) - 0.4, pace: 1.6 }, expr: 'annoyed' }] },
    { set: 'home', start: L(19), end: L(20), dof: true,
      cam: { pos: front([-3, -5], face([-3, -5], [6.5, -4.5]), 6, -15, 4.6), target: head([-3, -5]), fov: 32, shake: 0.05 },
      cast: [{ id: 'alex', at: [-3, -5], yaw: face([-3, -5], [6.5, -4.5]), pose: 'shout', expr: 'angry' }] },
    { set: 'home', start: L(20), end: L(21), dof: true,
      cam: { pos: front([6.5, -4.5], face([6.5, -4.5], [-3, -5]), 6.5, 18), target: head([6.5, -4.5]), fov: 32 },
      cast: [{ id: 'mum', at: [6.5, -4.5], yaw: face([6.5, -4.5], [-3, -5]), pose: 'shrug', expr: 'happy' },
        { id: 'dad', at: [2.8, 2.5], yaw: 90, pose: 'sit', expr: 'happy', lift: 0.75 }] },
    { set: 'home', start: L(21), end: scratch(21), dof: true, punch: [[L(21) + 0.3, 0.18]],
      cam: { pos: front([-3, -5], face([-3, -5], [6.5, -4.5]), 5, 10, 4.5), target: head([-3, -5]), fov: 30, shake: 0.07 },
      cast: [{ id: 'alex', at: [-3, -5], yaw: face([-3, -5], [6.5, -4.5]), pose: 'shout', expr: 'angry' }] },
    { set: 'home', start: scratch(21), end: T.scenes[6].start,
      cam: { pos: [8.5, 5.2, 7], target: [4.6, 3.6, -1], fov: 38 },
      cast: [{ id: 'dad', at: [2.8, 2.5], yaw: 90, pose: 'sit', expr: 'neutral', lift: 0.75,
        do: (a, t) => a.add('Head', [0, t < scratch(21) + 0.45 ? 55 : 0, 0]) },
      { id: 'mum', at: [6.5, -4.5], yaw: face([6.5, -4.5], [-3, -5]), pose: 'idle', expr: 'neutral',
        do: (a, t) => a.add('Head', [0, t < scratch(21) + 0.45 ? -60 : 0, 0]) }] },

    // ============================================================ 7 · emergency meeting (town hall)
    { set: 'hall', start: T.scenes[6].start, end: L(23),
      cam: { pos: [[T.scenes[6].start, [9, 13, 28]], [L(23), [6, 10.5, 18]]], target: [0, 3.5, -18], fov: 44 },
      cast: [...seated(), { id: 'alex', at: ALEX_HALL, yaw: 180, pose: 'idle', expr: 'annoyed' },
        { ...MAYOR, walk: { from: [-9, -25.6], to: [0, -25.6], t0: T.scenes[6].start, t1: T.scenes[6].start + 2.6 }, expr: 'neutral' }] },
    { set: 'hall', start: L(23), end: scratch(23), dof: true, punch: [[W(23, 3), 0.15]],
      cam: { pos: [1.4, 5.2, -18.5], target: [0, 6.5, -25.6], fov: 32, shake: 0.05 },
      cast: [{ ...MAYOR, pose: 'point', expr: 'shock' }] },
    { set: 'hall', start: scratch(23), end: L(24),
      cam: { pos: [0, 8, -21], target: [0, 3.2, -4], fov: 50 },
      cast: [...crowdFacingAlex('flinch', 'shock'), { id: 'alex', at: ALEX_HALL, yaw: 180, pose: 'flinch', expr: 'shock' }] },
    { set: 'hall', start: L(24), end: E(24) + 0.2, dof: true, punch: [[L(24) + 0.2, 0.12]],
      cam: { pos: [[L(24), [0.6, 5.0, -21.6]], [E(24), [0.4, 4.9, -20.8]]], target: head(ALEX_HALL, 4.7), fov: 32, shake: 0.05 },
      cast: [{ id: 'alex', at: ALEX_HALL, yaw: 180, pose: 'shrug', expr: 'angry' }, ...crowdFacingAlex('sit', 'shock')] },
    { set: 'hall', start: E(24) + 0.2, end: T.scenes[7].start,
      cam: { pos: [-1, 9, -22], target: [0, 3, -2], fov: 50, shake: 0.04 },
      cast: [...SEATS.map(([id, x, z], n) => ({ id, at: [x, z], yaw: 180 + (n % 2 ? 60 : -60), pose: 'argue', expr: n % 3 ? 'angry' : 'shock', seed: n, lift: 0.35, sitting: true })),
        { ...MAYOR, pose: 'argue', expr: 'angry' }, { id: 'alex', at: ALEX_HALL, yaw: 180, pose: 'idle', expr: 'annoyed' }] },

    // ============================================================ 8 · Emily (slow motion entrance)
    { set: 'hall', start: T.scenes[7].start, end: W(25, 4), overlay: 'glow', doors: [[T.scenes[7].start + 0.2, 0], [T.scenes[7].start + 0.9, 95]],
      cam: { pos: [[T.scenes[7].start, [0.8, 2.4, 17]], [W(25, 4), [0.6, 2.6, 20]]], target: [0, 4.8, 31], fov: 38 },
      cast: [{ id: 'emily', walk: { from: [0, 37], to: [0, 33], t0: T.scenes[7].start, t1: W(25, 4), pace: 0.55, amp: 24 }, yaw: 180, expr: 'happy' }, ...seated('sit', 'shock')] },
    { set: 'hall', start: W(25, 4), end: E(25) + 0.5, dof: true, overlay: 'sparkle',
      cam: { pos: [[W(25, 4), [0.3, 4.9, -9.5]], [E(25) + 0.5, [0.2, 4.8, -11]]], target: head(ALEX_HALL, 4.5), fov: 30 },
      cast: [{ id: 'alex', at: ALEX_HALL, yaw: 0, pose: 'idle', expr: 'happy' }] },
    { set: 'hall', start: E(25) + 0.5, end: L(26), overlay: 'glow', doors: [[0, 95]],
      cam: { pos: (t) => [1.2, 4.9, 33 - 4 - (t - W(25, 4)) * 1.2 - 6], target: (t) => [0, 4.4, 33 - (t - W(25, 4)) * 1.2], fov: 32, dof: true },
      dof: true,
      cast: [{ id: 'emily', walk: { from: [0, 33], to: [0, 33 - 1.2 * 3.2], t0: W(25, 4), t1: W(25, 4) + 3.2, pace: 0.55, amp: 24 }, yaw: 180, expr: 'happy' }] },
    { set: 'hall', start: L(26), end: L(27), dof: true,
      cam: { pos: [18, 5.6, -13.9], target: [0, 4.0, -13.9], fov: 40 },
      cast: [{ id: 'alex', at: [0, -16.6], yaw: 0, pose: 'present', expr: 'happy' }, { id: 'emily', at: [0, -11.2], yaw: 180, pose: 'idle', expr: 'neutral' }] },
    { set: 'hall', start: L(27), end: L(28), dof: true,
      cam: { pos: [[L(27), [1.5, 5.0, -19.3]], [L(28), [1.3, 5.0, -18.6]]], target: head([0, -11.2], 4.4), fov: 30 },
      cast: [{ id: 'emily', at: [0, -11.2], yaw: 180, pose: 'idle', expr: 'happy' }, { id: 'alex', at: [0, -16.6], yaw: 0, pose: 'idle', expr: 'neutral' }] },
    { set: 'hall', start: L(28), end: scratch(28), dof: true,
      cam: { pos: front([0, -16.6], 0, 5.5, 0, 4.7), target: head([0, -16.6], 4.6), fov: [[L(28), 32], [E(28), 18]], shake: 0.06 },
      cast: [{ id: 'alex', at: [0, -16.6], yaw: 0, pose: 'flinch', expr: 'shock' }] },
    { set: 'hall', start: scratch(28), end: E(29) + 0.1, dof: true,
      cam: { pos: [-1.4, 5.0, -19.0], target: head([0, -11.2], 4.4), fov: 30 },
      cast: [{ id: 'emily', at: [0, -11.2], yaw: 180, pose: 'handsHips', expr: 'smug' }, { id: 'alex', at: [0, -16.6], yaw: 0, pose: 'idle', expr: 'shock' }] },
    { set: 'hall', start: E(29) + 0.1, end: T.scenes[8].start, dof: true,
      cam: { pos: [[E(29) + 0.1, [0.8, 5.0, -8.6]], [T.scenes[8].start, [0.5, 4.8, -9.6]]], target: head([0, -16.6], 3.8), fov: 40 },
      cast: [{ id: 'alex', at: [0, -16.6], yaw: 0, pose: 'idle', expr: 'annoyed', k: ramp(E(29) + 0.15, E(29) + 0.5),
        do: (a, t, P, k) => P.facepalm(a, t, 0, k) }] },

    // ============================================================ 9 · ending
    { set: 'hall', start: T.scenes[8].start, end: W(30, 3), dof: true,
      cam: { pos: [[T.scenes[8].start, [1.4, 5.0, -18.2]], [W(30, 3), [1.2, 5.1, -19.2]]], target: [0, 6.5, -25.6], fov: 32 },
      cast: [{ ...MAYOR, pose: 'cheer', expr: 'happy' }] },
    { set: 'hall', start: W(30, 3), end: L(31), punch: [[W(30, 3) + 0.1, 0.1]],
      cam: { pos: [0, 8, -21], target: [0, 3.2, -4], fov: 50, shake: 0.05 },
      cast: [...SEATS.map(([id, x, z], n) => ({ id, at: [x, z], yaw: 180, pose: 'cheer', expr: 'happy', seed: n })),
        { id: 'alex', at: ALEX_HALL, yaw: 180, pose: 'flinch', expr: 'shock' }] },
    { set: 'hall', start: L(31), end: E(31) + 0.15, dof: true, punch: [[L(31) + 0.15, 0.15]],
      cam: { pos: [0.3, 4.6, -21.6], target: head(ALEX_HALL, 4.8), fov: 30, shake: 0.07 },
      cast: [{ id: 'alex', at: ALEX_HALL, yaw: 180, pose: 'shout', expr: 'angry' }] },
    { set: 'hall', start: E(31) + 0.15, end: T.endCard.start,
      cam: { pos: [6, 9, 24], target: (t) => [0, 3, -12 + (t - E(31)) * 14], fov: 44 },
      cast: [...seated('sit', 'shock'), { id: 'alex', walk: { from: ALEX_HALL, to: [0, 20], t0: E(31) + 0.15, t1: T.endCard.start + 0.4, pace: 2.6, amp: 45 }, expr: 'angry' }],
      doors: [[0, 95]] },
  ];

  // sound cues (synthesised in scripts/episode-audio.mjs — no music)
  const sfx = [];
  for (const l of T.lines) if (l.scratch) sfx.push([l.end + 0.02, 'scratch']);
  [0, 0.28, 0.56, 0.84, 1.12].forEach((d) => sfx.push([E(14) + 0.15 + d, 'ping']));
  sfx.push([T.scenes[6].start, 'murmur', T.scenes[7].start - T.scenes[6].start], [E(24) + 0.2, 'crowd', T.scenes[7].start - E(24) - 0.2]);
  sfx.push([T.scenes[7].start + 0.15, 'door'], [T.scenes[7].start + 0.2, 'shimmer', 2.5], [W(25, 4), 'sparkle']);
  sfx.push([W(30, 3), 'cheer', L(31) - W(30, 3)], [T.endCard.start, 'boom']);
  for (const s of shots) if (s.punch) for (const [t] of s.punch) sfx.push([t - 0.05, 'whoosh']);

  return { shots, sfx };
}
