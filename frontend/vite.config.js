import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// En desarrollo, las peticiones que empiezan por /api se reenvían al backend.
// Así el navegador cree que todo es del mismo sitio y no hay problemas de CORS.
export default defineConfig({
  plugins: [vue()],
  server: {
    host: true,
    port: 5173,
    // Dentro de Docker (sobre todo en Windows y Mac) hace falta "polling"
    // para que Vite detecte los cambios en los archivos
    watch: { usePolling: true },
    proxy: {
      '/api': {
        target: process.env.VITE_API_TARGET || 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
