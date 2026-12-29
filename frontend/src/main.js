import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './estilos.css'

createApp(App).use(router).mount('#app')

// El service worker solo se activa en la versión compilada (en desarrollo estorba)
if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => navigator.serviceWorker.register('/sw.js'))
}
