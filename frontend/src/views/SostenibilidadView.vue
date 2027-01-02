<template>
  <div>
    <h1>Sostenibilidad</h1>
    <p v-if="error" class="alerta-error" role="alert">{{ error }}</p>
    <p v-if="cargando">Cargando…</p>

    <template v-else-if="datos">
      <section class="tarjeta" aria-labelledby="titulo-total">
        <h2 id="titulo-total">CO₂ de más por ruedas bajas</h2>
        <template v-if="hayDatos">
          <p class="cifra">{{ formatearNumero(datos.total_co2_extra_anual_kg) }} kg al año</p>
          <p class="ayuda">
            Estimación con las presiones del último chequeo de cada coche, suponiendo que siguieran así todo el año.
          </p>
        </template>
        <p v-else>Aún no hay datos. Haz un chequeo con las presiones de un coche que tenga consumo y km al año.</p>
      </section>

      <section class="tarjeta" aria-labelledby="titulo-recomendaciones">
        <h2 id="titulo-recomendaciones">Recomendaciones</h2>
        <ul class="lista-simple">
          <li v-for="(r, indice) in datos.recomendaciones" :key="indice">
            <span>
              <strong v-if="r.alias">{{ r.alias }}: </strong>{{ r.texto }}
              <span v-if="r.fuente" class="ayuda">Fuente: {{ fuentes[r.fuente] }}.</span>
            </span>
          </li>
        </ul>
      </section>

      <section v-for="v in datos.vehiculos" :key="v.vehiculo_id" class="tarjeta">
        <h2>{{ v.alias }}</h2>
        <p v-if="v.co2_anual_kg !== null">
          Por el combustible emite unos {{ formatearNumero(v.co2_anual_kg) }} kg de CO₂ al año.
        </p>
        <p v-else>Añade el consumo medio y los km al año para estimar sus emisiones.</p>

        <p v-if="v.tipo === 'moto'" class="ayuda">
          El consumo extra por presión solo se calcula en coches: no hay una fuente fiable para motos.
        </p>

        <table v-else-if="v.evolucion.length" class="tabla-evolucion">
          <caption>Consumo extra estimado en los últimos chequeos</caption>
          <thead>
            <tr>
              <th scope="col">Fecha</th>
              <th scope="col">Extra</th>
              <th scope="col" aria-hidden="true"></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(punto, indice) in ultimos(v.evolucion)" :key="indice">
              <td>{{ formatearFechaCorta(punto.fecha) }}</td>
              <td>{{ formatearNumero(punto.extra_consumo_pct) }} %</td>
              <td class="celda-barra" aria-hidden="true">
                <div class="barra-valor" :style="{ width: ancho(punto, v.evolucion) }"></div>
              </td>
            </tr>
          </tbody>
        </table>
        <p v-else>Todavía no has medido las presiones en ningún chequeo.</p>
      </section>
    </template>
  </div>
</template>

<script>
import { api } from '../api'
import { formatearFechaCorta, formatearNumero } from '../formato'

const FUENTES = {
  F1: 'fueleconomy.gov (DOE/EPA, EE. UU.)',
  F2: 'Oak Ridge National Laboratory (DOE)',
  F3: 'Oak Ridge National Laboratory (DOE)',
  F4: 'fueleconomy.gov (DOE/EPA, EE. UU.)'
}

export default {
  name: 'SostenibilidadView',
  data() {
    return { datos: null, cargando: true, error: '', fuentes: FUENTES }
  },
  computed: {
    // Para no enseñar un "0 kg" cuando en realidad no hay datos
    hayDatos() {
      return this.datos.vehiculos.some((v) => v.co2_extra_anual_kg !== null)
    }
  },
  async created() {
    try {
      this.datos = await api('/estadisticas')
    } catch (e) {
      this.error = e.message
    } finally {
      this.cargando = false
    }
  },
  methods: {
    formatearFechaCorta,
    formatearNumero,
    ultimos(evolucion) {
      return evolucion.slice(-6)
    },
    // Anchura de la barra en proporción al valor más alto que se muestra
    ancho(punto, evolucion) {
      const maximo = Math.max(...this.ultimos(evolucion).map((p) => p.extra_consumo_pct), 1)
      return `${(punto.extra_consumo_pct / maximo) * 100}%`
    }
  }
}
</script>
