import { createRouter, createWebHistory } from 'vue-router'
import { auth } from './auth'
import LoginView from './views/LoginView.vue'
import RegistroView from './views/RegistroView.vue'
import GarajeView from './views/GarajeView.vue'
import VehiculoFormView from './views/VehiculoFormView.vue'
import VehiculoView from './views/VehiculoView.vue'
import ChequeoView from './views/ChequeoView.vue'
import SostenibilidadView from './views/SostenibilidadView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'garaje', component: GarajeView, meta: { privada: true } },
    { path: '/vehiculos/nuevo', name: 'vehiculo-nuevo', component: VehiculoFormView, meta: { privada: true } },
    { path: '/vehiculos/:id/editar', name: 'vehiculo-editar', component: VehiculoFormView, meta: { privada: true } },
    { path: '/vehiculos/:id', name: 'vehiculo', component: VehiculoView, meta: { privada: true } },
    { path: '/vehiculos/:id/chequeo', name: 'chequeo', component: ChequeoView, meta: { privada: true } },
    { path: '/sostenibilidad', name: 'sostenibilidad', component: SostenibilidadView, meta: { privada: true } },
    { path: '/login', name: 'login', component: LoginView },
    { path: '/registro', name: 'registro', component: RegistroView },
    { path: '/:pathMatch(.*)*', redirect: '/' }
  ]
})

// Guardia de navegación: las pantallas privadas exigen sesión
// y, si ya has iniciado sesión, no tiene sentido ver login ni registro.
router.beforeEach((to) => {
  if (to.meta.privada && !auth.token) {
    return { name: 'login' }
  }
  if ((to.name === 'login' || to.name === 'registro') && auth.token) {
    return { name: 'garaje' }
  }
})

export default router
