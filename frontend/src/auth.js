// Estado de la sesión: guardamos el token JWT que nos da el login.
//
// Se guarda en localStorage para que la sesión sobreviva al recargar la página.
// Limitación a comentar en la memoria: localStorage es accesible desde JavaScript,
// así que un ataque XSS podría leerlo. Una alternativa más segura sería usar
// cookies HttpOnly, pero complica el backend.
import { reactive } from 'vue'

const CLAVE_TOKEN = 'safetrip_token'

function leerToken() {
  try {
    return localStorage.getItem(CLAVE_TOKEN)
  } catch (e) {
    return null
  }
}

export const auth = reactive({ token: leerToken() })

export function guardarToken(token) {
  auth.token = token
  try {
    localStorage.setItem(CLAVE_TOKEN, token)
  } catch (e) {
    // Si el navegador no deja guardar, la sesión dura hasta que se recargue la página
  }
}

export function cerrarSesion() {
  auth.token = null
  try {
    localStorage.removeItem(CLAVE_TOKEN)
  } catch (e) {
    // nada que hacer
  }
}
