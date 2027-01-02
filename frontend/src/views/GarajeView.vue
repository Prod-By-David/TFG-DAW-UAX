<template>
  <div>
    <div class="cabecera-pagina">
      <h1>Tu garaje</h1>
      <router-link class="boton" to="/vehiculos/nuevo">Añadir vehículo</router-link>
    </div>

    <p v-if="error" class="alerta-error" role="alert">{{ error }}</p>
    <p v-if="cargando">Cargando…</p>

    <template v-else>
      <section v-if="resumen" class="tarjeta resumen" aria-labelledby="titulo-resumen">
        <h2 id="titulo-resumen">Nivel {{ resumen.nivel }}</h2>
        <p>
          {{ resumen.puntos_totales }} puntos. Te faltan {{ resumen.puntos_para_siguiente_nivel }}
          para el nivel {{ resumen.nivel + 1 }}.
        </p>
        <progress
          :value="100 - resumen.puntos_para_siguiente_nivel"
          max="100"
          :aria-label="`Progreso hacia el nivel ${resumen.nivel + 1}`"
        ></progress>
        <p>{{ textoRacha }}</p>
      </section>

      <section v-if="avisos.length" class="tarjeta" aria-labelledby="titulo-pendiente">
        <h2 id="titulo-pendiente">Pendiente</h2>
        <ul class="lista-simple">
          <li v-for="(a, indice) in avisos" :key="indice">
            <span>
              <span class="etiqueta" :class="a.estado === 'vencido' ? 'banda-fallo' : 'banda-atencion'">
                {{ a.estado === 'vencido' ? 'Vencido' : 'Pronto' }}
              </span>
              {{ a.nombre }}:
              <router-link :to="`/vehiculos/${a.vehiculo_id}`">{{ a.alias }}</router-link>
            </span>
          </li>
        </ul>
      </section>

      <p v-if="vehiculos.length === 0">
        Todavía no tienes vehículos. Añade tu primer coche o moto para empezar.
      </p>

      <ul class="lista-vehiculos">
        <li v-for="v in vehiculos" :key="v.id" class="tarjeta vehiculo">
          <h2><router-link :to="`/vehiculos/${v.id}`">{{ v.alias }}</router-link></h2>
          <p class="etiqueta" :class="estadoViaje(v).clase">{{ estadoViaje(v).texto }}</p>
          <p class="suave">{{ v.marca }} {{ v.modelo }}, {{ v.tipo }} de {{ nombreCombustible(v.combustible) }}</p>
          <p>{{ formatearNumero(v.km_actuales) }} km</p>
          <p class="estado-itv" :class="'itv-' + v.itv.estado">{{ textoItv(v.itv) }}</p>
          <div class="acciones">
            <router-link class="boton" :to="`/vehiculos/${v.id}/chequeo`">Hacer chequeo</router-link>
            <router-link class="boton boton-secundario" :to="`/vehiculos/${v.id}/editar`">Editar</router-link>
            <button type="button" class="boton boton-peligro" @click="borrar(v)">Eliminar</button>
          </div>
        </li>
      </ul>
    </template>
  </div>
</template>

<script>
import { api } from '../api'
import { formatearNumero, nombreCombustible, textoItv } from '../formato'

export default {
  name: 'GarajeView',
  data() {
    return { vehiculos: [], resumen: null, avisos: [], cargando: true, error: '' }
  },
  computed: {
    textoRacha() {
      const r = this.resumen
      if (r.racha_meses === 0) {
        return 'Todavía no tienes racha. Haz un chequeo este mes para empezarla.'
      }
      const meses = r.racha_meses === 1 ? '1 mes' : `${r.racha_meses} meses`
      let texto = `Racha de ${meses} haciendo chequeos.`
      if (r.racha_en_riesgo) {
        texto += ' Haz uno antes de que acabe el mes para mantenerla.'
      }
      return texto
    }
  },
  async created() {
    await this.cargar()
  },
  methods: {
    formatearNumero,
    nombreCombustible,
    textoItv,
    async cargar() {
      this.error = ''
      try {
        const [vehiculos, resumen, avisos] = await Promise.all([
          api('/vehiculos'),
          api('/gamificacion/resumen'),
          api('/avisos')
        ])
        this.vehiculos = vehiculos
        this.resumen = resumen
        this.avisos = avisos
      } catch (e) {
        this.error = e.message
      } finally {
        this.cargando = false
      }
    },
    // Semáforo según los avisos pendientes (ITV y mantenimientos)
    estadoViaje(v) {
      const mios = this.avisos.filter((a) => a.vehiculo_id === v.id)
      if (mios.some((a) => a.estado === 'vencido')) return { clase: 'banda-fallo', texto: 'Revisar antes de salir' }
      if (mios.length) return { clase: 'banda-atencion', texto: 'Algo pendiente pronto' }
      return { clase: 'banda-ok', texto: 'Sin avisos' }
    },
    async borrar(vehiculo) {
      const mensaje = `¿Eliminar "${vehiculo.alias}"? Se borrarán también sus chequeos, mantenimientos y los puntos que te dieron.`
      if (!confirm(mensaje)) {
        return
      }
      try {
        await api(`/vehiculos/${vehiculo.id}`, { method: 'DELETE' })
        await this.cargar()
      } catch (e) {
        this.error = e.message
      }
    }
  }
}
</script>
