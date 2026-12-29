<template>
  <a class="saltar" href="#contenido">Saltar al contenido</a>
  <BarraNavegacion v-if="auth.token" />
  <main id="contenido" class="contenedor">
    <!-- La key fuerza a crear la vista de nuevo al cambiar de ruta -->
    <router-view :key="$route.fullPath" />
  </main>
</template>

<script>
import { auth } from './auth'
import BarraNavegacion from './components/BarraNavegacion.vue'

export default {
  name: 'App',
  components: { BarraNavegacion },
  data() {
    return { auth }
  }
}
</script>
