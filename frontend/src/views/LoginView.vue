<template>
  <section class="tarjeta formulario-centrado">
    <h1>Inicia sesión</h1>

    <form @submit.prevent="entrar">
      <div class="campo">
        <label for="email">Email</label>
        <input id="email" v-model.trim="email" type="email" required autocomplete="email" />
      </div>

      <div class="campo">
        <label for="password">Contraseña</label>
        <input id="password" v-model="password" type="password" required autocomplete="current-password" />
      </div>

      <p v-if="error" class="alerta-error" role="alert">{{ error }}</p>

      <button class="boton" type="submit" :disabled="cargando">
        {{ cargando ? 'Entrando…' : 'Entrar' }}
      </button>
    </form>

    <p class="pie-formulario">¿No tienes cuenta? <router-link to="/registro">Crea una</router-link></p>
  </section>
</template>

<script>
import { api } from '../api'
import { guardarToken } from '../auth'

export default {
  name: 'LoginView',
  data() {
    return { email: '', password: '', error: '', cargando: false }
  },
  methods: {
    async entrar() {
      this.error = ''
      this.cargando = true
      try {
        const datos = await api('/auth/login', {
          method: 'POST',
          cuerpo: { email: this.email, password: this.password }
        })
        guardarToken(datos.access_token)
        this.$router.push('/')
      } catch (e) {
        this.error = e.message
      } finally {
        this.cargando = false
      }
    }
  }
}
</script>
