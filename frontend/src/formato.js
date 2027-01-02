// Textos y formatos que se repiten en varias pantallas

export const NOMBRES_CATEGORIA = {
  neumaticos: 'Neumáticos',
  liquidos: 'Líquidos',
  frenos: 'Frenos',
  luces: 'Luces',
  arrastre: 'Kit de arrastre',
  seguridad: 'Seguridad'
}

const NOMBRES_ESTADO = { ok: 'Correcto', atencion: 'Atención', fallo: 'Fallo' }

export function textoEstado(estado) {
  return NOMBRES_ESTADO[estado]
}

export function nombreCombustible(combustible) {
  return combustible === 'diesel' ? 'diésel' : combustible
}

export function formatearNumero(numero) {
  return numero.toLocaleString('es-ES', { maximumFractionDigits: 2 })
}

// Recibe "2027-05-10" o "2027-05-10T12:00:00" y devuelve "10 de mayo de 2027"
export function formatearFecha(iso) {
  return new Date(iso.slice(0, 10) + 'T00:00:00').toLocaleDateString('es-ES', {
    day: 'numeric',
    month: 'long',
    year: 'numeric'
  })
}

// Formato corto para tablas estrechas: "24 nov 26"
export function formatearFechaCorta(iso) {
  return new Date(iso.slice(0, 10) + 'T00:00:00').toLocaleDateString('es-ES', {
    day: 'numeric',
    month: 'short',
    year: '2-digit'
  })
}

// El estado siempre va escrito con palabras, no solo con color
export function textoItv(itv) {
  if (itv.estado === 'sin_datos') {
    return 'Sin datos de ITV: registra la última en la ficha del vehículo.'
  }
  const fecha = formatearFecha(itv.proxima_itv)
  if (itv.estado === 'caducada') {
    return `ITV caducada. Tocaba el ${fecha}.`
  }
  if (itv.estado === 'proxima') {
    const cuando = itv.dias_restantes === 0 ? 'hoy' : `en ${itv.dias_restantes} días`
    return `ITV próxima: ${fecha} (${cuando}).`
  }
  return `ITV al día. Próxima: ${fecha}.`
}
