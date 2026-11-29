# Blocky Character Animator

A Blender → Three.js pipeline for blocky, R6-style 3D character animation.

```
blender/build_character.py ──(Blender/bpy)──▶ public/models/character.glb
src/animations.js (keyframes) ──(Three.js AnimationMixer)──▶ live viewer
scripts/record.mjs ──(headless Chromium + ffmpeg)──▶ renders/*.mp4, *.gif
```

## Setup

```bash
./scripts/setup.sh
```

Installs Three.js + Vite (npm) and Blender 5.3 as a Python module (`bpy`) in `.venv-blender/`.
The full Blender desktop app works too: `blender -b -P blender/build_character.py -- public/models/character.glb`.

## Workflow

| Step | Command | What it does |
|---|---|---|
| 1. Model | `npm run model` | Runs the Blender script, exports `public/models/character.glb` |
| 2. Animate | edit `src/animations.js` | Keyframes per joint, in degrees |
| 3. Preview | `npm run dev` | Live viewer at http://localhost:5173 with one button per animation |
| 4. Share | `npm run build` | Static site in `dist/` (relative paths, host anywhere) |
| 5. Video | `npm run record -- Walk 4` or `npm run record -- all` | MP4 + GIF in `renders/` |

## The rig

Every body part is a separate mesh under a named pivot (an Empty) placed at its joint,
so Three.js animates the pivots directly. No skinning needed.

| Pivot | Joint | Moves |
|---|---|---|
| `Root` | feet | whole body (rotation and `pos` offset) |
| `Torso` | body centre | lean, twist |
| `Head` | neck | nod, turn |
| `ArmL` / `ArmR` | shoulders | X = swing forward/back, Z = raise sideways |
| `LegL` / `LegR` | hips | X = swing forward/back |

The character faces +Z in Three.js. Rotations are `[x, y, z]` in degrees.

## Adding an animation

```js
// src/animations.js
Salute: {
  loop: true,
  keys: [
    { t: 0,   ArmR: [0, 0, 0] },
    { t: 0.4, ArmR: [-150, 0, -30], Head: [-5, 0, 0] },
    { t: 1.5, ArmR: [-150, 0, -30], Head: [-5, 0, 0] },
    { t: 2,   ArmR: [0, 0, 0] },
  ],
},
```

It shows up as a button automatically. Joints you leave out of a keyframe go back to rest pose.

## Included animations

Idle, Walk, Run, Jump, Wave, Dance. Open `?anim=Dance` to start on a specific one.
