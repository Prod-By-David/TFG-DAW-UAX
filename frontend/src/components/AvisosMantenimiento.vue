<template>
  <section class="tarjeta" aria-labelledby="titulo-avisos">
    <h2 id="titulo-avisos">Próximos mantenimientos</h2>
    <p class="ayuda">
      Pon cada cuánto toca según el manual de tu vehículo. Cuenta lo que llegue antes, los kilómetros o los meses.
    </p>
    <p v-if="error" class="alerta-error" role="alert">{{ error }}</p>

    <ul class="lista-avisos">
      <li v-for="a in avisos" :key="a.tipo_codigo">
        <h3>{{ a.tipo_nombre }}</h3>
        <p class="estado-itv" :class="clase(a.estado)">{{ texto(a) }}</p>

        <template v-if="a.desgaste_pct !== null">
          <progress
            class="barra-progreso"
            :value="Math.min(a.desgaste_pct, 100)"
            max="100"
            :aria-label="`Intervalo consumido: ${a.tipo_nombre}`"
          ></progress>
          <p class="suave">{{ a.desgaste_pct }} % del intervalo consumido.</p>
        </template>

        <details>
          <summary>{{ a.intervalo_km || a.intervalo_meses ? 'Cambiar intervalo' : 'Definir intervalo' }}</summary>
          <form @submit.prevent="guardar(a.tipo_codigo)">
            <div class="rejilla-formulario">
              <div class="campo">
                <label :for="'intervalo-km-' + a.tipo_codigo">Cada cuántos km</label>
                <input
                  :id="'intervalo-km-' + a.tipo_codigo"
                  v-model="formularios[a.tipo_codigo].km"
                  type="number"
                  min="500"
                  max="200000"
                />
              </div>
              <div class="campo">
                <label :for="'intervalo-meses-' + a.tipo_codigo">Cada cuántos meses</label>
                <input
                  :id="'intervalo-meses-' + a.tipo_codigo"
                  v-model="formularios[a.tipo_codigo].meses"
                  type="number"
                  min="1"
                  max="120"
                />
              </div>
            </div>
            <p class="ayuda">Deja los dos vacíos para quitar tu intervalo.</p>
            <button type="submit" class="boton boton-secundario">Guardar intervalo</button>
          </form>
        </details>
      </li>
    </ul>
  </section>
</template>

<script>
import { api } from '../api'
import { formatearFecha, formatearNumero } from '../formato'

const CLASES = { al_dia: 'itv-al_dia', proximo: 'itv-proxima', vencido: 'itv-caducada' }

export default {
  name: 'AvisosMantenimiento',
  props: {
    vehiculoId: { type: Number, required: true }
  },
  data() {
    return { avisos: [], formularios: {}, error: '' }
  },
  async created() {
    try {
      this.aplicar(await api(`/vehiculos/${this.vehiculoId}/avisos`))
    } catch (e) {
      this.error = e.message
    }
  },
  methods: {
    aplicar(lista) {
      this.formularios = Object.fromEntries(
        lista.map((a) => [a.tipo_codigo, { km: a.intervalo_km ?? '', meses: a.intervalo_meses ?? '' }])
      )
      this.avisos = lista
    },
    clase(estado) {
      return CLASES[estado] || 'itv-sin_datos'
    },
    texto(a) {
      if (a.estado === 'sin_intervalo') {
        return 'Sin intervalo definido.'
      }
      if (a.estado === 'sin_datos') {
        return 'Registra la última vez que lo hiciste para calcular el siguiente.'
      }

      const titulos = { al_dia: 'Al día.', proximo: 'Toca pronto.', vencido: 'Vencido: toca hacerlo ya.' }
      const partes = [titulos[a.estado]]
      if (a.km_restantes !== null) {
        partes.push(
          a.km_restantes >= 0
            ? `Quedan ${formatearNumero(a.km_restantes)} km.`
            : `Te has pasado ${formatearNumero(-a.km_restantes)} km.`
        )
      }
      if (a.fecha_limite) {
        partes.push(`Fecha límite: ${formatearFecha(a.fecha_limite)}.`)
      }
      if (a.fecha_estimada_km) {
        partes.push(`A tu ritmo, llegarás a esos km hacia el ${formatearFecha(a.fecha_estimada_km)}.`)
      }
      return partes.join(' ')
    },
    async guardar(codigo) {
      this.error = ''
      const { km, meses } = this.formularios[codigo]
      try {
        const lista = await api(`/vehiculos/${this.vehiculoId}/intervalos/${codigo}`, {
          method: 'PUT',
          cuerpo: {
            intervalo_km: km === '' ? null : Number(km),
            intervalo_meses: meses === '' ? null : Number(meses)
          }
        })
        this.aplicar(lista)
      } catch (e) {
        this.error = e.message
      }
    }
  }
}
</script>
