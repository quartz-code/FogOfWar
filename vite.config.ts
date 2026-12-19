import { defineConfig } from 'vite'
export default defineConfig({
  optimizeDeps: { exclude: ['maplibre-gl'] },
  server: {
    port: 5173,
    proxy: { '/api': { target: 'http://127.0.0.1:8100', ws: true, changeOrigin: false } },
  },
})
