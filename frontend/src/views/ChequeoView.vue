<template>
  <div>
    <p v-if="error && !vehiculo" class="alerta-error" role="alert">{{ error }}</p>

    <p v-if="cargando">Cargando…</p>

    <ResultadoChequeo
      v-else-if="resultado"
      :resultado="resultado"
      :vehiculo="vehiculo"
      :total-puntos="puntos.length"
    />

    <section v-else-if="vehiculo" class="tarjeta">
      <h1>Chequeo de {{ vehiculo.alias }}</h1>
      <p class="suave">Paso {{ paso + 1 }} de {{ totalPasos }}</p>
      <progress class="barra-progreso" :value="paso + 1" :max="totalPasos" aria-label="Progreso del chequeo"></progress>

      <form @submit.prevent="avanzar">
        <h2 ref="encabezado" tabindex="-1">{{ tituloPaso }}</h2>

        <template v-if="!esUltimoPaso">
          <p class="ayuda">Si algo no aplica a tu vehículo o no lo has revisado, déjalo sin responder.</p>

          <template v-for="punto in puntosDelPaso" :key="punto.id">
            <div v-if="punto.tipo_respuesta === 'presion'" class="campo">
              <label :for="'punto-' + punto.id">{{ punto.nombre }} (bar)</label>
              <input
                :id="'punto-' + punto.id"
                v-model="respuestas[punto.id].presion"
                type="number"
                min="0"
                max="5"
                step="0.01"
                inputmode="decimal"
                :disabled="punto.presion_recomendada_bar === null"
              />
              <small v-if="punto.presion_recomendada_bar !== null" class="ayuda">
                Recomendada: {{ formatearNumero(punto.presion_recomendada_bar) }} bar. {{ punto.descripcion }}
              </small>
              <small v-else class="ayuda">
                Para medirla,
                <router-link :to="`/vehiculos/${vehiculo.id}/editar`">añade la presión recomendada</router-link>
                al vehículo.
              </small>
            </div>

            <fieldset v-else class="punto">
              <legend>{{ punto.nombre }}</legend>
              <p v-if="punto.descripcion" class="ayuda">{{ punto.descripcion }}</p>
              <div class="opciones">
                <label v-for="opcion in opciones" :key="opcion" class="opcion" :class="'opcion-' + opcion">
                  <input
                    v-model="respuestas[punto.id].estado"
                    type="radio"
                    :name="'punto-' + punto.id"
                    :value="opcion"
                  />
                  {{ textoEstado(opcion) }}
                </label>
              </div>
              <button
                v-if="respuestas[punto.id].estado"
                type="button"
                class="enlace-boton"
                @click="respuestas[punto.id].estado = ''"
              >
                Quitar respuesta
              </button>
            </fieldset>
          </template>
        </template>

        <template v-else>
          <p>Has respondido {{ resultadosParaEnviar.length }} de {{ puntos.length }} comprobaciones.</p>
          <div class="campo">
            <label for="km">Kilómetros actuales</label>
            <input id="km" v-model="km" type="number" required :min="vehiculo.km_actuales" max="2000000" />
          </div>
          <div class="campo">
            <label for="notas">Notas (opcional)</label>
            <textarea id="notas" v-model.trim="notas" rows="3" maxlength="255"></textarea>
          </div>
        </template>

        <div v-if="categorias[paso] === 'neumaticos' && estimacion && estimacion.aplica" class="en-vivo" aria-live="polite">
          <strong>+{{ formatearNumero(estimacion.extra_consumo_pct) }} % de consumo</strong>
          <span v-if="estimacion.co2_extra_kg_anuales !== null">{{ formatearNumero(estimacion.co2_extra_kg_anuales) }} kg de CO₂ más al año</span>
        </div>

        <p v-if="error" class="alerta-error" role="alert">{{ error }}</p>

        <div class="acciones">
          <button v-if="paso > 0" type="button" class="boton boton-secundario" @click="retroceder">Anterior</button>
          <button type="submit" class="boton" :disabled="guardando">
            {{ textoBoton }}
          </button>
        </div>
      </form>
    </section>
  </div>
</template>

<script>
import { api } from '../api'
import { NOMBRES_CATEGORIA, formatearNumero, textoEstado } from '../formato'
import ResultadoChequeo from '../components/ResultadoChequeo.vue'

export default {
  name: 'ChequeoView',
  components: { ResultadoChequeo },
  data() {
    return {
      vehiculo: null,
      puntos: [],
      respuestas: {}, // { idDelPunto: { estado, presion } }
      opciones: ['ok', 'atencion', 'fallo'],
      paso: 0,
      km: '',
      notas: '',
      resultado: null,
      estimacion: null,
      temporizador: null,
      cargando: true,
      guardando: false,
      error: ''
    }
  },
  watch: {
    // Espera 400 ms sin teclear antes de pedir la estimación
    presiones() {
      clearTimeout(this.temporizador)
      this.temporizador = setTimeout(this.estimar, 400)
    }
  },
  computed: {
    presiones() {
      const lista = { delanteras: [], traseras: [] }
      for (const p of this.puntos) {
        const valor = this.respuestas[p.id].presion
        if (p.tipo_respuesta === 'presion' && valor !== '') {
          lista[p.eje === 'delantero' ? 'delanteras' : 'traseras'].push(Number(valor))
        }
      }
      return lista
    },
    // Una pantalla por categoría (en el orden de la base de datos) y una final con los km
    categorias() {
      return [...new Set(this.puntos.map((p) => p.categoria))]
    },
    totalPasos() {
      return this.categorias.length + 1
    },
    esUltimoPaso() {
      return this.paso === this.categorias.length
    },
    tituloPaso() {
      return this.esUltimoPaso ? 'Para terminar' : NOMBRES_CATEGORIA[this.categorias[this.paso]]
    },
    puntosDelPaso() {
      return this.puntos.filter((p) => p.categoria === this.categorias[this.paso])
    },
    textoBoton() {
      if (!this.esUltimoPaso) return 'Siguiente'
      return this.guardando ? 'Guardando…' : 'Guardar chequeo'
    },
    // Solo se envían los puntos que el usuario ha respondido
    resultadosParaEnviar() {
      const lista = []
      for (const punto of this.puntos) {
        const respuesta = this.respuestas[punto.id]
        if (punto.tipo_respuesta === 'presion') {
          if (respuesta.presion !== '') {
            lista.push({ punto_id: punto.id, presion_bar: Number(respuesta.presion) })
          }
        } else if (respuesta.estado) {
          lista.push({ punto_id: punto.id, estado: respuesta.estado })
        }
      }
      return lista
    }
  },
  async created() {
    const id = this.$route.params.id
    try {
      const [vehiculo, puntos] = await Promise.all([
        api(`/vehiculos/${id}`),
        api(`/vehiculos/${id}/wizard`)
      ])
      this.respuestas = Object.fromEntries(puntos.map((p) => [p.id, { estado: '', presion: '' }]))
      this.puntos = puntos
      this.km = vehiculo.km_actuales
      this.vehiculo = vehiculo
    } catch (e) {
      this.error = e.message
    } finally {
      this.cargando = false
    }
  },
  // Avisa antes de salir si se van a perder respuestas
  beforeRouteLeave() {
    if (!this.resultado && this.resultadosParaEnviar.length > 0) {
      return confirm('Si sales ahora se perderán las respuestas. ¿Quieres salir?')
    }
  },
  methods: {
    formatearNumero,
    textoEstado,
    // Al cambiar de paso llevamos el foco al título (ayuda a lectores de pantalla y teclado)
    enfocarTitulo() {
      this.$nextTick(() => this.$refs.encabezado && this.$refs.encabezado.focus())
    },
    avanzar() {
      this.error = ''
      if (this.esUltimoPaso) {
        this.guardar()
      } else {
        this.paso++
        this.enfocarTitulo()
      }
    },
    retroceder() {
      this.error = ''
      this.paso--
      this.enfocarTitulo()
    },
    async estimar() {
      if (!this.presiones.delanteras.length && !this.presiones.traseras.length) {
        this.estimacion = null
        return
      }
      try {
        this.estimacion = await api(`/vehiculos/${this.vehiculo.id}/estimacion`, { method: 'POST', cuerpo: this.presiones })
      } catch (e) {
        this.estimacion = null
      }
    },
    async guardar() {
      if (this.resultadosParaEnviar.length === 0) {
        this.error = 'Responde al menos una comprobación antes de guardar.'
        return
      }
      this.guardando = true
      try {
        this.resultado = await api(`/vehiculos/${this.vehiculo.id}/inspecciones`, {
          method: 'POST',
          cuerpo: {
            km: Number(this.km),
            notas: this.notas || null,
            resultados: this.resultadosParaEnviar
          }
        })
      } catch (e) {
        this.error = e.message
      } finally {
        this.guardando = false
      }
    }
  }
}
</script>
