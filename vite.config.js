import { defineConfig } from 'vite';

export default defineConfig({
  base: './',                       // relative paths so dist/ works anywhere (artifact, Netlify, file host)
  build: { target: 'es2022', outDir: 'dist' },
  server: { host: true, port: 5173 },
});
