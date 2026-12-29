// Todas las llamadas al backend pasan por esta función.
// Se encarga de: añadir el token, convertir los errores de FastAPI en texto
// legible y cerrar la sesión si el token ha caducado.
import { auth, cerrarSesion } from './auth'

// FastAPI devuelve {detail: "texto"} en los errores normales
// y {detail: [{loc, msg}, ...]} cuando falla la validación de los datos.
function mensajeDeError(datos, estado) {
  if (datos && typeof datos.detail === 'string') {
    return datos.detail
  }
  if (datos && Array.isArray(datos.detail)) {
    return datos.detail.map((e) => `${e.loc[e.loc.length - 1]}: ${e.msg}`).join('. ')
  }
  return `Error inesperado (${estado})`
}

export async function api(ruta, opciones = {}) {
  const { method = 'GET', cuerpo = null } = opciones

  const cabeceras = {}
  if (cuerpo) {
    cabeceras['Content-Type'] = 'application/json'
  }
  if (auth.token) {
    cabeceras['Authorization'] = `Bearer ${auth.token}`
  }

  let respuesta
  try {
    respuesta = await fetch('/api' + ruta, {
      method,
      headers: cabeceras,
      body: cuerpo ? JSON.stringify(cuerpo) : undefined
    })
  } catch (e) {
    throw new Error('No se puede conectar con el servidor. Comprueba tu conexión.')
  }

  if (respuesta.status === 204) {
    return null
  }

  let datos = null
  try {
    datos = await respuesta.json()
  } catch (e) {
    // la respuesta no tenía cuerpo JSON
  }

  if (!respuesta.ok) {
    // Token caducado o inválido en una pantalla privada: se cierra la sesión
    if (respuesta.status === 401 && auth.token) {
      cerrarSesion()
      window.location.href = '/login'
    }
    throw new Error(mensajeDeError(datos, respuesta.status))
  }
  return datos
}
