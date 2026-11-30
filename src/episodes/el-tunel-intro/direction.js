/*
 * EL TÚNEL · intro animada (16:9), siguiendo el storyboard de Fahad.
 *   0:00 Salón de Primavera 1946: gente con sombreros frente a los cuadros
 *   0:03 «Pero nadie los entiende»: Castel enojado en primer plano, visitantes detrás
 *   0:05 la ventanita de «Maternidad» → María, de perfil, mirándola
 *   0:09 primer plano de Castel
 *   0:13 la sombra: Castel con el cuchillo en alto y María retrocediendo, a contraluz (solo siluetas)
 *   0:16 portada: EL TÚNEL · Ernesto Sabato · Fahad Siyab · 1MA
 * Coordinates: Three.js units. Gallery back wall (Maternidad) at z = -14.7.
 */
export default function direction(T) {
  const L = (i) => T.lines[i].start, E = (i) => T.lines[i].end;
  const W = (i, k) => T.lines[i].words[k][0];
  const face = (from, to) => (Math.atan2(to[0] - from[0], to[1] - from[1]) * 180) / Math.PI;
  const head = (at, y = 4.6) => [at[0], y, at[1]];
  const ramp = (t0, t1) => (t) => Math.min(1, Math.max(0, (t - t0) / (t1 - t0)));
  const WARM = { tint: [1.08, 1.0, 0.86], saturation: 0.95, vignette: 0.42, exposure: 1.0 };
  const SHADOW = { tint: [1.06, 0.98, 0.86], saturation: 0.8, vignette: 0.6, exposure: 1.05 };
  const MARIA = [0.6, -9.4], CASTEL = [5.5, -2.5], WINDOW = [-1.8, 8.6, -14.7];

  // the crowd at the Salón de Primavera: hats, dark suits, everyone facing a painting
  const CROWD = [
    ['visitorA', -3.5, -9.5, 180], ['visitorB', -1.2, -8.4, 185], ['visitorC', 2.6, -9.2, 175], ['visitorD', 4.6, -8.0, 170],
    ['visitorE', -6.6, -7.6, 200], ['visitorA#2', -13.5, -7.5, -90], ['visitorC#2', -14.5, -3.8, -95], ['visitorD#2', -12.8, 4.5, -90],
    ['visitorE#2', 13.8, 5.2, 90], ['visitorB#2', 9.2, -9.6, 170], ['visitorC#3', 7.5, -6.0, 160], ['visitorA#3', -9.5, -10.4, 190],
  ].map(([id, x, z, yaw], n) => ({ id, at: [x, z], yaw, pose: 'idle', expr: 'neutral', seed: n }));
  const passing = (t0) => [
    { id: 'visitorB', walk: { from: [-2, -5.6], to: [9, -5.6], t0, t1: t0 + 4.5, pace: 1.3 }, expr: 'annoyed' },
    { id: 'visitorC', walk: { from: [8, -7.4], to: [-4, -7.4], t0, t1: t0 + 4.5, pace: 1.3 }, expr: 'annoyed' },
    { id: 'visitorA', at: [-0.8, -8.8], yaw: 175, pose: 'idle', expr: 'annoyed' },
    { id: 'visitorE', at: [3.4, -10.0], yaw: 190, pose: 'idle', expr: 'annoyed', seed: 2 },
    { id: 'visitorD', at: [9.5, -4.2], yaw: 200, pose: 'idle', expr: 'annoyed', seed: 3 },
  ];

  const shots = [
    // «En esta ciudad… todos miran mis cuadros.»
    { set: 'gallery', start: 0, end: L(1), grade: WARM,
      cam: { pos: [[0, [8.5, 6.4, 7.5]], [L(1), [7, 6.2, 4.5]]], target: [[0, [-6.5, 5.6, -11]], [L(1), [-6, 5.4, -12]]], fov: 40 },
      cast: CROWD },
    // «Pero nadie los entiende.»
    { set: 'gallery', start: L(1), end: L(2), grade: WARM, dof: true,
      cam: { pos: [[L(1), [4.6, 4.9, 3.2]], [L(2), [4.9, 4.8, 2.4]]], target: [[L(1), [4.7, 4.4, -2.5]], [L(2), [4.9, 4.4, -2.5]]], fov: 34 },
      cast: [{ id: 'castel', at: CASTEL, yaw: 10, pose: 'idle', expr: 'angry' }, ...passing(L(1) - 0.8)] },
    // «Nadie…» — the little window in the painting
    { set: 'gallery', start: L(2), end: W(2, 1), grade: WARM, overlay: 'glow',
      cam: { pos: [[L(2), [-1.8, 8.6, -8.6]], [W(2, 1), [-1.8, 8.6, -10.4]]], target: WINDOW, fov: 26 },
      cast: [] },
    // «…excepto ella.» — María in profile, the painting beside her
    { set: 'gallery', start: W(2, 1), end: L(3), grade: WARM, dof: true, overlay: 'glow',
      cam: { pos: [[W(2, 1), [-7.0, 5.4, -7.2]], [L(3), [-6.2, 5.4, -7.8]]], target: [0.8, 5.3, -11.4], fov: 34 },
      cast: [{ id: 'maria', at: MARIA, yaw: face(MARIA, [-1.8, -14.7]) + 25, pose: 'idle', expr: 'neutral',
        do: (a) => a.add('Head', [-12, -20, 0]) }] },
    // «Bastará decir que soy Juan Pablo Castel,»
    { set: 'gallery', start: L(3), end: L(4), grade: WARM, dof: true,
      cam: { pos: [[L(3), [CASTEL[0] + 1.0, 4.9, CASTEL[1] + 6.2]], [L(4), [CASTEL[0] + 0.7, 4.8, CASTEL[1] + 4.9]]], target: head(CASTEL, 4.55), fov: 28 },
      cast: [{ id: 'castel', at: CASTEL, yaw: 8, pose: 'idle', expr: 'angry' },
        { id: 'visitorD', at: [9.5, -9], yaw: 190, pose: 'idle', expr: 'neutral' }, { id: 'visitorA', at: [1.5, -10], yaw: 175, pose: 'idle', expr: 'neutral' }] },
    // «…el pintor que mató a María Iribarne.» — silhouettes against the window
    { set: 'studio', start: L(4), end: T.endCard.start, grade: SHADOW, punch: [[W(4, 3), 0.1]],
      cam: { pos: [[L(4), [0.4, 3.4, 5.5]], [E(4), [0.3, 3.5, 3.5]]], target: [0, 5.4, -5.6], fov: 42, shake: 0.02 },
      cast: [
        { id: 'castel', at: [-2.0, -5.6], yaw: 90, pose: 'idle', expr: 'angry', k: ramp(W(4, 3), W(4, 3) + 0.18),
          do: (a, t, P, k) => P.stab(a, t, 0, k) },
        { id: 'maria', at: [2.0, -5.6], yaw: -90, pose: 'recoil', expr: 'shock' },
      ] },
  ];

  const sfx = [[0, 'murmur', L(3)], [L(2), 'shimmer', L(3) - L(2)], [W(2, 1), 'sparkle'],
    [W(4, 3), 'boom'], [E(4) + 0.02, 'scratch'], [T.endCard.start, 'boom']];
  return { shots, sfx, sets: ['gallery', 'studio'] };
}
