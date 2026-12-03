import { defineConfig } from 'vite';
import { resolve } from 'node:path';

export default defineConfig({
  base: './',                       // relative paths so dist/ works anywhere (artifact, Netlify, file host)
  build: {
    target: 'es2022',
    outDir: 'dist',
    rollupOptions: { input: { main: resolve('index.html'), short: resolve('short.html'), lineup: resolve('lineup.html'), episode: resolve('episode.html'), portrait: resolve('portrait.html'), booktube: resolve('booktube.html') } },
  },
  server: { host: true, port: 5173 },
});
