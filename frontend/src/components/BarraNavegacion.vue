<template>
  <header class="barra">
    <div class="barra-interior">
      <router-link to="/" class="marca">SafeTrip</router-link>
      <nav aria-label="Principal">
        <router-link to="/">Garaje</router-link>
        <router-link to="/sostenibilidad">Sostenibilidad</router-link>
        <button type="button" class="enlace-boton" @click="salir">Cerrar sesión</button>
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
