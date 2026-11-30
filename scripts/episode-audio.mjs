// Build an episode's soundtrack: dialogue + synthesised sound effects from the shot list (no music).
// Usage: node scripts/episode-audio.mjs [episode=in-this-town]  ->  public/episodes/<ep>/mix.wav
// Effects: scratch (record scratch), ping (phone notification), murmur / crowd (town hall),
//          door, shimmer + sparkle (Emily's entrance), cheer, whoosh (zoom punches), boom (end card)
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
const ep = process.argv[2] || 'in-this-town';
const dir = `public/episodes/${ep}`;
const T = JSON.parse(readFileSync(`${dir}/timeline.json`, 'utf8'));
const { default: direction } = await import(`../src/episodes/${ep}/direction.js`);
const { sfx } = direction(T);
const SR = 48000;
const gen = {
  scratch: () => `aevalsrc=exprs='0.9*sin(2*PI*(900*t+700*t*t*(1-t*3)))*exp(-5*t)*(0.6+0.4*sin(2*PI*35*t))':d=0.55:s=${SR},` +
    `highpass=f=300,lowpass=f=4000`,
  ping: () => `aevalsrc=exprs='0.5*sin(2*PI*1568*t)*exp(-9*t)+0.35*sin(2*PI*2093*t)*exp(-11*t)':d=0.35:s=${SR}`,
  murmur: (d) => `anoisesrc=d=${d}:c=pink:r=${SR}:a=0.5,bandpass=f=500:w=1.5,tremolo=f=2.3:d=0.5,volume=0.22,afade=t=in:d=0.8,afade=t=out:st=${d - 0.6}:d=0.6`,
  crowd: (d) => `anoisesrc=d=${d}:c=pink:r=${SR}:a=0.8,bandpass=f=700:w=1.2,tremolo=f=6:d=0.7,volume=0.4,afade=t=in:d=0.2,afade=t=out:st=${d - 0.3}:d=0.3`,
  cheer: (d) => `anoisesrc=d=${d}:c=white:r=${SR}:a=0.7,bandpass=f=1800:w=1.5,tremolo=f=9:d=0.6,volume=0.35,afade=t=in:d=0.15,afade=t=out:st=${d - 0.3}:d=0.3`,
  door: () => `anoisesrc=d=0.7:c=brown:r=${SR}:a=0.8,lowpass=f=400,afade=t=in:d=0.05,afade=t=out:st=0.2:d=0.5`,
  shimmer: (d) => `aevalsrc=exprs='0.12*(sin(2*PI*1320*t)+sin(2*PI*1760*t)+sin(2*PI*2640*t))*(0.5+0.5*sin(2*PI*3*t))':d=${d}:s=${SR},afade=t=in:d=0.6,afade=t=out:st=${d - 0.8}:d=0.8`,
  sparkle: () => `aevalsrc=exprs='0.4*sin(2*PI*(2400+1200*t)*t)*exp(-6*t)':d=0.6:s=${SR}`,
  whoosh: () => `anoisesrc=d=0.3:c=pink:r=${SR}:a=0.6,bandpass=f=1200:w=1.5,afade=t=in:d=0.2:curve=exp,afade=t=out:st=0.2:d=0.1,volume=0.6`,
  boom: () => `aevalsrc=exprs='0.9*sin(2*PI*(60-25*t)*t)*exp(-3*t)':d=1.4:s=${SR},lowpass=f=250`,
};
const inputs = ['-i', `${dir}/dialogue.wav`], parts = [], labels = ['[d]'];
parts.push(`[0:a]aresample=${SR},volume=1.0[d]`);
sfx.forEach(([t, type, d = 1], i) => {
  parts.push(`${gen[type](Math.max(0.4, d))},adelay=${Math.round(t * 1000)}:all=1[c${i}]`);
  labels.push(`[c${i}]`);
});
const graph = parts.join(';') + `;${labels.join('')}amix=inputs=${labels.length}:normalize=0,` +
  `apad=whole_dur=${T.duration},atrim=0:${T.duration},alimiter=limit=0.92[a]`;
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...inputs, '-filter_complex', graph, '-map', '[a]', `${dir}/mix.wav`], { stdio: 'inherit' });
console.log(`✓ ${dir}/mix.wav  (${sfx.length} effects)`);
