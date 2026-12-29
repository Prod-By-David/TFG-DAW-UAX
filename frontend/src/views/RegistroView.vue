<template>
  <section class="tarjeta formulario-centrado">
    <h1>Crea tu cuenta</h1>

    <form @submit.prevent="registrar">
      <div class="campo">
        <label for="nombre">Nombre</label>
        <input id="nombre" v-model.trim="nombre" type="text" required minlength="2" maxlength="80" autocomplete="name" />
      </div>

      <div class="campo">
        <label for="email">Email</label>
        <input id="email" v-model.trim="email" type="email" required autocomplete="email" />
      </div>

      <div class="campo">
        <label for="password">Contraseña</label>
        <input
          id="password"
          v-model="password"
          type="password"
          required
          minlength="8"
          maxlength="50"
          autocomplete="new-password"
          aria-describedby="ayuda-password"
        />
        <small id="ayuda-password" class="ayuda">Entre 8 y 50 caracteres.</small>
      </div>

      <p v-if="error" class="alerta-error" role="alert">{{ error }}</p>

      <button class="boton" type="submit" :disabled="cargando">
        {{ cargando ? 'Creando cuenta…' : 'Crear cuenta' }}
      </button>
    </form>

    <p class="pie-formulario">¿Ya tienes cuenta? <router-link to="/login">Inicia sesión</router-link></p>
  </section>
</template>

<script>
import { api } from '../api'
import { guardarToken } from '../auth'

export default {
  name: 'RegistroView',
  data() {
    return { nombre: '', email: '', password: '', error: '', cargando: false }
  },
  methods: {
    async registrar() {
      this.error = ''
      this.cargando = true
      try {
        await api('/auth/registro', {
          method: 'POST',
          cuerpo: { nombre: this.nombre, email: this.email, password: this.password }
        })
        // Tras registrarse, iniciamos sesión directamente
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
