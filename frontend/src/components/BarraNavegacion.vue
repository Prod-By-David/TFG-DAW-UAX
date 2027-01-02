<template>
  <header class="barra">
    <div class="barra-interior">
      <router-link to="/" class="marca">SafeTrip</router-link>
      <nav aria-label="Principal">
        <router-link to="/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 11l9-7 9 7v9h-6v-6H9v6H3z" /></svg><span>Garaje</span></router-link>
        <router-link to="/sostenibilidad"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 19C5 9 11 5 20 4c-1 10-6 15-15 15zm0 0l8-8" /></svg><span>Sostenibilidad</span></router-link>
        <button type="button" class="enlace-boton" @click="salir"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 4H5v16h5M15 8l4 4-4 4M19 12H9" /></svg><span>Cerrar sesión</span></button>
      </nav>
    </div>
  </header>
</template>

<script>
import { cerrarSesion } from '../auth'

export default {
  name: 'BarraNavegacion',
  methods: {
    salir() {
      cerrarSesion()
      this.$router.push('/login')
    }
  }
}
</script>
