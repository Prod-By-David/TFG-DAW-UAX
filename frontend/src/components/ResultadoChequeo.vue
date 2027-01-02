<template>
  <section class="tarjeta">
    <h1 ref="titulo" tabindex="-1">Resultado del chequeo</h1>
    <p class="banda" :class="'banda-' + resultado.resultado_global" role="status">{{ textoGlobal }}</p>
    <p class="suave">Has respondido {{ resultado.resultados.length }} de {{ totalPuntos }} comprobaciones.</p>

    <template v-if="incidencias.length">
      <h2>Qué revisar</h2>
      <ul>
        <li v-for="r in incidencias" :key="r.punto_id">
          <strong>{{ r.nombre }}</strong>: {{ textoEstado(r.estado) }}
          <span v-if="r.presion_bar !== null">
            ({{ formatearNumero(r.presion_bar) }} bar, recomendada {{ formatearNumero(r.presion_recomendada_bar) }} bar)
          </span>
        </li>
      </ul>
    </template>

    <h2>Impacto en consumo y CO₂</h2>
    <p v-if="!resultado.impacto.aplica">{{ resultado.impacto.motivo }}</p>
    <p v-else-if="resultado.impacto.extra_consumo_pct === 0">
      Con las presiones medidas no hay consumo extra por ruedas bajas.
    </p>
    <template v-else>
      <p>
        Las ruedas bajas suponen alrededor de un
        {{ formatearNumero(resultado.impacto.extra_consumo_pct) }} % más de consumo.
      </p>
      <p v-if="resultado.impacto.co2_extra_kg_anuales !== null">
        Si siguieran así todo el año, serían unos
        {{ formatearNumero(resultado.impacto.extra_litros_anuales) }} litros y
        {{ formatearNumero(resultado.impacto.co2_extra_kg_anuales) }} kg de CO₂ de más.
      </p>
      <p v-else>Añade el consumo medio y los kilómetros al año del vehículo para ver los litros y el CO₂.</p>
    </template>
    <p v-if="resultado.impacto.aplica" class="ayuda">
      Es una estimación basada en datos de fueleconomy.gov (EE. UU.) y del MITECO.
    </p>

    <h2>Puntos</h2>
    <p v-if="resultado.desglose_puntos.motivo">{{ resultado.desglose_puntos.motivo }}</p>
    <table v-else class="tabla-puntos">
      <tbody>
        <tr><th scope="row">Por hacer el chequeo</th><td>{{ resultado.desglose_puntos.base }}</td></tr>
        <tr><th scope="row">Por completarlo</th><td>{{ resultado.desglose_puntos.completitud }}</td></tr>
        <tr><th scope="row">Problemas resueltos</th><td>{{ resultado.desglose_puntos.resueltos }}</td></tr>
        <tr><th scope="row">Racha</th><td>{{ resultado.desglose_puntos.racha }}</td></tr>
        <tr class="total"><th scope="row">Total</th><td>{{ resultado.desglose_puntos.total }}</td></tr>
      </tbody>
    </table>

    <template v-if="resultado.logros_nuevos.length">
      <h2>Logros nuevos</h2>
      <ul>
        <li v-for="logro in resultado.logros_nuevos" :key="logro.codigo">
          <strong>{{ logro.nombre }}</strong> (+{{ logro.puntos_bonus }} puntos). {{ logro.descripcion }}
        </li>
      </ul>
    </template>

    <div class="acciones">
      <router-link class="boton" to="/">Volver al garaje</router-link>
      <router-link class="boton boton-secundario" :to="`/vehiculos/${vehiculo.id}`">Ver el vehículo</router-link>
    </div>
  </section>
</template>

<script>
import { formatearNumero, textoEstado } from '../formato'

// El texto habla solo de "lo que has revisado": un chequeo incompleto no garantiza nada
const TEXTOS_GLOBALES = {
  ok: 'Sin incidencias en lo que has revisado.',
  atencion: 'Hay cosas que conviene revisar.',
  fallo: 'Hay fallos. Revísalos antes de salir a la carretera.'
}

export default {
  name: 'ResultadoChequeo',
  props: {
    resultado: { type: Object, required: true },
    vehiculo: { type: Object, required: true },
    totalPuntos: { type: Number, required: true }
  },
  computed: {
    textoGlobal() {
      return TEXTOS_GLOBALES[this.resultado.resultado_global]
    },
    incidencias() {
      return this.resultado.resultados.filter((r) => r.estado !== 'ok')
    }
  },
  mounted() {
    this.$refs.titulo.focus()
  },
  methods: { formatearNumero, textoEstado }
}
</script>
