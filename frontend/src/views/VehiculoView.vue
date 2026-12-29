<template>
  <div>
    <p v-if="error" class="alerta-error" role="alert">{{ error }}</p>
    <p v-if="cargando">Cargando…</p>

    <template v-else-if="vehiculo">
      <div class="cabecera-pagina">
        <h1>{{ vehiculo.alias }}</h1>
        <router-link class="boton" :to="`/vehiculos/${vehiculo.id}/chequeo`">Hacer chequeo</router-link>
      </div>

      <section class="tarjeta">
        <p class="suave">{{ vehiculo.marca }} {{ vehiculo.modelo }}, {{ vehiculo.tipo }} de {{ nombreCombustible(vehiculo.combustible) }}</p>
        <p>{{ formatearNumero(vehiculo.km_actuales) }} km</p>
        <p class="estado-itv" :class="'itv-' + vehiculo.itv.estado">{{ textoItv(vehiculo.itv) }}</p>
        <router-link :to="`/vehiculos/${vehiculo.id}/editar`">Editar los datos</router-link>
      </section>

      <!-- La key hace que se recarguen los avisos al registrar o borrar un mantenimiento -->
      <AvisosMantenimiento :key="recarga" :vehiculo-id="vehiculo.id" />

      <section class="tarjeta" aria-labelledby="titulo-mantenimientos">
        <h2 id="titulo-mantenimientos">Mantenimientos</h2>
        <p v-if="mantenimientos.length === 0">Todavía no has registrado ninguno. Empieza por tu última ITV.</p>
        <ul class="lista-simple">
          <li v-for="m in mantenimientos" :key="m.id">
            <span>
              <strong>{{ m.tipo_nombre }}</strong>, {{ formatearFecha(m.fecha) }}, {{ formatearNumero(m.km) }} km<template v-if="m.coste !== null">, {{ formatearNumero(m.coste) }} €</template>
              <span v-if="m.notas" class="ayuda">{{ m.notas }}</span>
            </span>
            <button type="button" class="enlace-boton" @click="borrarMantenimiento(m)">Eliminar</button>
          </li>
        </ul>

        <h3>Registrar un mantenimiento</h3>
        <form @submit.prevent="registrar">
          <div class="rejilla-formulario">
            <div class="campo">
              <label for="tipo">Tipo</label>
              <select id="tipo" v-model="nuevo.tipo_codigo">
                <option v-for="t in tiposAplicables" :key="t.codigo" :value="t.codigo">{{ t.nombre }}</option>
              </select>
            </div>
            <div class="campo">
              <label for="fecha">Fecha</label>
              <input id="fecha" v-model="nuevo.fecha" type="date" required :min="vehiculo.fecha_matriculacion" :max="hoy" />
            </div>
            <div class="campo">
              <label for="km">Kilómetros en ese momento</label>
              <input id="km" v-model="nuevo.km" type="number" required min="0" max="2000000" />
            </div>
            <div class="campo">
              <label for="coste">Coste en euros (opcional)</label>
              <input id="coste" v-model="nuevo.coste" type="number" min="0" max="100000" step="0.01" />
            </div>
          </div>
          <div class="campo">
            <label for="notas">Notas (opcional)</label>
            <input id="notas" v-model.trim="nuevo.notas" type="text" maxlength="255" />
          </div>
          <p v-if="errorFormulario" class="alerta-error" role="alert">{{ errorFormulario }}</p>
          <button class="boton" type="submit" :disabled="guardando">
            {{ guardando ? 'Guardando…' : 'Registrar mantenimiento' }}
          </button>
        </form>
      </section>

      <section class="tarjeta" aria-labelledby="titulo-historial">
        <h2 id="titulo-historial">Historial de chequeos</h2>
        <p v-if="inspecciones.length === 0">Aún no has hecho ningún chequeo.</p>
        <ul class="lista-simple">
          <li v-for="i in inspecciones" :key="i.id">
            <span>
              <span class="etiqueta" :class="'banda-' + i.resultado_global">{{ textoEstado(i.resultado_global) }}</span>
              {{ formatearFecha(i.fecha) }}, {{ formatearNumero(i.km) }} km
              <span class="ayuda">
                {{ i.num_ok }} correctas, {{ i.num_atencion }} en atención, {{ i.num_fallo }} con fallo.
                {{ i.puntos_ganados }} puntos.
              </span>
            </span>
          </li>
        </ul>
      </section>
    </template>
  </div>
</template>

<script>
import { api } from '../api'
import AvisosMantenimiento from '../components/AvisosMantenimiento.vue'
import {
  formatearFecha, formatearNumero, nombreCombustible, textoEstado, textoItv
} from '../formato'

function formularioVacio() {
  return { tipo_codigo: 'ITV', fecha: '', km: '', coste: '', notas: '' }
}

export default {
  name: 'VehiculoView',
  components: { AvisosMantenimiento },
  data() {
    return {
      vehiculo: null,
      mantenimientos: [],
      inspecciones: [],
      tipos: [],
      recarga: 0,
      nuevo: formularioVacio(),
      hoy: new Date().toISOString().slice(0, 10),
      cargando: true,
      guardando: false,
      error: '',
      errorFormulario: ''
    }
  },
  computed: {
    tiposAplicables() {
      return this.tipos.filter((t) => t.aplica_a === 'ambos' || t.aplica_a === this.vehiculo.tipo)
    }
  },
  async created() {
    await this.cargar()
  },
  methods: {
    formatearFecha,
    formatearNumero,
    nombreCombustible,
    textoEstado,
    textoItv,
    async cargar() {
      const id = this.$route.params.id
      this.error = ''
      try {
        const [vehiculo, mantenimientos, inspecciones, tipos] = await Promise.all([
          api(`/vehiculos/${id}`),
          api(`/vehiculos/${id}/mantenimientos`),
          api(`/vehiculos/${id}/inspecciones`),
          api('/tipos-mantenimiento')
        ])
        this.mantenimientos = mantenimientos
        this.inspecciones = inspecciones
        this.tipos = tipos
        this.vehiculo = vehiculo
        if (this.nuevo.km === '') {
          this.nuevo.km = vehiculo.km_actuales
        }
      } catch (e) {
        this.error = e.message
      } finally {
        this.cargando = false
      }
    },
    async registrar() {
      this.errorFormulario = ''
      this.guardando = true
      try {
        await api(`/vehiculos/${this.vehiculo.id}/mantenimientos`, {
          method: 'POST',
          cuerpo: {
            tipo_codigo: this.nuevo.tipo_codigo,
            fecha: this.nuevo.fecha,
            km: Number(this.nuevo.km),
            coste: this.nuevo.coste === '' ? null : Number(this.nuevo.coste),
            notas: this.nuevo.notas || null
          }
        })
        this.nuevo = formularioVacio()
        await this.cargar() // la ITV y los km pueden haber cambiado
        this.recarga++
      } catch (e) {
        this.errorFormulario = e.message
      } finally {
        this.guardando = false
      }
    },
    async borrarMantenimiento(m) {
      if (!confirm(`¿Eliminar "${m.tipo_nombre}" del ${this.formatearFecha(m.fecha)}?`)) {
        return
      }
      try {
        await api(`/vehiculos/${this.vehiculo.id}/mantenimientos/${m.id}`, { method: 'DELETE' })
        await this.cargar()
        this.recarga++
      } catch (e) {
        this.error = e.message
      }
    }
  }
}
</script>
