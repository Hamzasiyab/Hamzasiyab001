// Synthesise a sound-design track for a short from its `sfx` cue list, then mux it onto the video.
// Usage: node scripts/make-sfx.mjs <video-in.mp4> <video-out.mp4>
// Cue types: drone, click, hit, whoosh, creak, buzz  — all generated with ffmpeg (no sample files needed).
import { execFileSync } from 'node:child_process';
const { default: short } = await import('../src/short/sample-door.js');
const [vin = 'renders/short_silent.mp4', vout = 'renders/short.mp4'] = process.argv.slice(2);
const SR = 48000;

// each generator returns an ffmpeg source+filter chain producing a mono stream of length d
const gen = {
  drone: (d) => `anoisesrc=d=${d}:c=brown:r=${SR}:a=0.5,lowpass=f=180,volume=0.5[n];` +
    `sine=f=55:d=${d}:r=${SR},volume=0.25,tremolo=f=0.3:d=0.4[s];[n][s]amix=inputs=2,afade=t=in:d=0.4,afade=t=out:st=${d - 0.3}:d=0.3`,
  click: () => `anoisesrc=d=0.05:c=white:r=${SR}:a=0.9,highpass=f=1800,lowpass=f=6000,afade=t=out:d=0.05`,
  hit: () => `aevalsrc=exprs='0.9*sin(2*PI*(70-30*t)*t)*exp(-4*t)':d=1.2:s=${SR},lowpass=f=300`,
  whoosh: () => `anoisesrc=d=0.4:c=pink:r=${SR}:a=0.6,bandpass=f=900:w=1.2,afade=t=in:d=0.3:curve=exp,afade=t=out:st=0.3:d=0.1`,
  creak: (d) => `aevalsrc=exprs='0.8*lt(mod(t*(38+22*sin(2*PI*1.7*t)+8*sin(2*PI*5.3*t)),1),0.12)':d=${d}:s=${SR},` +
    `bandpass=f=700:w=1.5,equalizer=f=1400:t=q:w=2:g=6,afade=t=in:d=0.08,afade=t=out:st=${d - 0.25}:d=0.25`,
  buzz: (d) => `aevalsrc=exprs='0.3*sin(2*PI*120*t)*lt(random(0),0.6)':d=${d}:s=${SR},lowpass=f=900`,
};

const parts = [], labels = [];
short.sfx.forEach(([t, type, d = 1], i) => {
  parts.push(`${gen[type](d)},adelay=${Math.round(t * 1000)}:all=1[c${i}]`);
  labels.push(`[c${i}]`);
});
const graph = parts.join(';') + `;${labels.join('')}amix=inputs=${labels.length}:normalize=0,` +
  `apad=whole_dur=${short.duration},atrim=0:${short.duration},alimiter=limit=0.9[a]`;
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', vin, '-filter_complex', graph,
  '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', vout], { stdio: 'inherit' });
console.log(`✓ ${vout}`);
