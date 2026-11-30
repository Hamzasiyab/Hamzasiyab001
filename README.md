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

---

# Shorts pipeline (9:16 story clips)

Vertical 1080×1920 story shorts with full sets, a cast, camera cuts, captions and sound.

```
textures/painters.js ──(npm run textures)──▶ assets/textures/*.png   faces, clothing atlases, wood, paint…
blender/build_characters.py ──(npm run characters)──▶ public/models/boy.glb, girl.glb
blender/build_room.py ──(npm run room)──▶ public/models/room.glb       bedroom + hallway set
src/short/sample-door.js   the short itself: shots, cameras, acting, captions, sound cues
npm run build && npm run record:short   ──▶ renders/short_silent.mp4
node scripts/make-sfx.mjs renders/short_silent.mp4 renders/short.mp4   ──▶ with sound
```

Live preview with a scrubber: `npm run dev` then open http://localhost:5173/short.html

## Writing a short

A short is one JS file (see `src/short/sample-door.js`). Everything is keyframed as
`[time, value, easing?]` with easing `inOut` (default), `out`, `in`, `back` (overshoot), `linear` or `step`.

| Field | What it controls |
|---|---|
| `shots[]` | `start`/`end`, camera `pos`, `target`, `focus` (depth-of-field point), `fov`, `aperture`, `shake`, and a colour `grade` |
| `cast.<id>.perf` | `place` (position + yaw, changes at cuts), `face` (expression swaps), joint keys `Head`, `Torso`, `ArmL`, `ArmR`, `LegL`, `LegR`, `RootPos` |
| `captions` | `[time, word]`: one bold word on screen at a time |
| `door`, `hallLight` | set animation (door swing in degrees, light flicker multiplier) |
| `sfx` | sound cues: `drone`, `click`, `hit`, `whoosh`, `creak`, `buzz` |

Any frame renders on its own (`short.html?capture&t=2.5`), so `node scripts/record-short.mjs --stills 0.5,2.8`
gives quick still checks before a full render.

## Adding characters / expressions

- Clothing is painted into 4×2 atlases (front, back, sides, top, bottom) in `textures/painters.js`; copy `boyTorso` / `boyArm` / `boyLeg` for a new outfit.
- Faces are 2D decals projected onto the head. Add one to `FACES` in `painters.js` and list it in the actor's `faces`.
- Hair is built from flattened "feather" clumps placed on the scalp (`scalp()` + `feather()` in `build_characters.py`).

## Render look

ACES tone mapping, soft VSM shadows, ambient occlusion (GTAO), depth of field (Bokeh), light bloom,
then a grade pass (tint, contrast, vignette, film grain), with a handheld camera wobble.

---

# Episodes (90 s storytime videos)

`IN THIS TOWN 🌈` is the first episode. The pipeline, end to end:

| Step | Command | Output |
|---|---|---|
| Script | edit `episodes/<ep>/script.json` | lines, cast voices, silent action beats (`hold`), record scratches |
| Voices | `.venv-tts/bin/python -I tools/voice.py episodes/<ep>` | `public/episodes/<ep>/timeline.json`, `dialogue.wav` |
| Textures | `node scripts/make-textures.mjs` | clothing, faces (+ talking mouths), set textures |
| Cast | `.venv-blender/bin/python blender/build_cast.py` | `public/models/cast/*.glb` (see `lineup.html`) |
| Sets | `.venv-blender/bin/python blender/build_sets.py` | town, school, hall, home |
| Direction | edit `src/episodes/<ep>/direction.js` | shots, cameras, acting, overlays, sound cues |
| Sound | `node scripts/episode-audio.mjs <ep>` | `mix.wav` = dialogue + effects (no music) |
| Render | `npm run build && node scripts/record-short.mjs --page episode.html --workers 3 --quality "scale=0.45&ao=0&msaa=0&shadows=pcf&bloom=0" --audio public/episodes/<ep>/mix.wav --out renders/<ep>.mp4` | 1080×1920 MP4 |

Preview with sound and a scrubber: `npm run dev` → http://localhost:5173/episode.html

## Voices (offline Kokoro TTS)

Model files are downloaded into `.tts/` (not committed):
`https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/{kokoro-v1.0.onnx,voices-v1.0.bin}`.
Per character in `script.json`: `voice`, `speed`, optional `pitch_hz` (natural resample to that median pitch)
and `wpm` (pace via time-stretch). Alex = `am_adam`, ~140 Hz, 200 wpm.
Audition tools: `tools/voice_variants.py`, `tools/voice_analyze.py`, `tools/voice_timbre.py`.

## Render speed

Software rendering in the cloud runs ~1.7 s/frame at full quality. The episode preset (45 % internal
resolution upscaled to 1080×1920, no AO/MSAA/bloom, depth of field only on close-ups, 3 workers)
targets ~30 min for 90 s. On a machine with a GPU, drop the `--quality` flags for full quality in minutes.
