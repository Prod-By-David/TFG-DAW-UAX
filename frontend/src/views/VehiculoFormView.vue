<template>
  <section class="tarjeta">
    <h1>{{ idEdicion ? 'Editar vehículo' : 'Añadir vehículo' }}</h1>

    <p v-if="cargando">Cargando…</p>

    <form v-else @submit.prevent="guardar">
      <div class="rejilla-formulario">
        <div class="campo">
          <label for="alias">Nombre del vehículo</label>
          <input id="alias" v-model.trim="f.alias" type="text" required minlength="2" maxlength="50" />
          <small class="ayuda">Como tú lo llamas, por ejemplo "Coche de diario".</small>
        </div>

        <div class="campo">
          <label for="tipo">Tipo</label>
          <select id="tipo" v-model="f.tipo">
            <option value="coche">Coche</option>
            <option value="moto">Moto</option>
          </select>
        </div>

        <div class="campo">
          <label for="marca">Marca</label>
          <input id="marca" v-model.trim="f.marca" type="text" required maxlength="50" />
        </div>

        <div class="campo">
          <label for="modelo">Modelo</label>
          <input id="modelo" v-model.trim="f.modelo" type="text" required maxlength="50" />
        </div>

        <div class="campo">
          <label for="matricula">Matrícula (opcional)</label>
          <input id="matricula" v-model.trim="f.matricula" type="text" maxlength="10" />
        </div>

        <div class="campo">
          <label for="fecha">Fecha de matriculación</label>
          <input id="fecha" v-model="f.fecha_matriculacion" type="date" required :max="hoy" />
          <small class="ayuda">Se usa para calcular cuándo toca la ITV.</small>
        </div>

        <div class="campo">
          <label for="combustible">Combustible</label>
          <select id="combustible" v-model="f.combustible">
            <option value="gasolina">Gasolina</option>
            <option value="diesel">Diésel</option>
          </select>
        </div>

        <div class="campo">
          <label for="km-actuales">Kilómetros actuales</label>
          <input id="km-actuales" v-model="f.km_actuales" type="number" required min="0" max="2000000" />
        </div>

        <div class="campo">
          <label for="consumo">Consumo medio en l/100 km (opcional)</label>
          <input id="consumo" v-model="f.consumo_medio_l100" type="number" min="0.1" max="30" step="0.1" />
          <small class="ayuda">Aparece en el ordenador de a bordo o en la ficha técnica. Sirve para estimar el CO₂.</small>
        </div>

        <div class="campo">
          <label for="km-anuales">Kilómetros al año, aproximados (opcional)</label>
          <input id="km-anuales" v-model="f.km_anuales" type="number" min="0" max="200000" />
        </div>

        <div class="campo">
          <label for="presion-del">Presión recomendada delantera, en bar (opcional)</label>
          <input id="presion-del" v-model="f.presion_delantera_bar" type="number" min="1" max="5" step="0.01" />
          <small class="ayuda">La indica el fabricante en el manual o en una etiqueta del vehículo. Hace falta para el chequeo.</small>
        </div>

        <div class="campo">
          <label for="presion-tras">Presión recomendada trasera, en bar (opcional)</label>
          <input id="presion-tras" v-model="f.presion_trasera_bar" type="number" min="1" max="5" step="0.01" />
        </div>
      </div>

      <p v-if="error" class="alerta-error" role="alert">{{ error }}</p>

      <div class="acciones">
        <button class="boton" type="submit" :disabled="guardando">
          {{ guardando ? 'Guardando…' : idEdicion ? 'Guardar cambios' : 'Añadir vehículo' }}
        </button>
        <router-link class="boton boton-secundario" to="/">Cancelar</router-link>
      </div>
    </form>
  </section>
</template>

<script>
import { api } from '../api'

// Los campos opcionales vacíos se envían como null
function aNumeroONulo(valor) {
  return valor === '' || valor === null ? null : Number(valor)
}

function textoONulo(valor) {
  return valor === '' || valor === null ? null : valor
}

export default {
  name: 'VehiculoFormView',
  data() {
    return {
      f: {
        alias: '',
        tipo: 'coche',
        marca: '',
        modelo: '',
        matricula: '',
        fecha_matriculacion: '',
        combustible: 'gasolina',
        consumo_medio_l100: '',
        km_anuales: '',
        km_actuales: 0,
        presion_delantera_bar: '',
        presion_trasera_bar: ''
      },
      cargando: false,
      guardando: false,
      error: '',
      hoy: new Date().toISOString().slice(0, 10)
    }
  },
  computed: {
    idEdicion() {
      return this.$route.params.id
    }
  },
  async created() {
    if (this.idEdicion) {
      await this.cargarVehiculo()
    }
  },
  methods: {
    async cargarVehiculo() {
      this.cargando = true
      try {
        const vehiculo = await api(`/vehiculos/${this.idEdicion}`)
        for (const clave of Object.keys(this.f)) {
          this.f[clave] = vehiculo[clave] === null ? '' : vehiculo[clave]
        }
      } catch (e) {
        this.error = e.message
      } finally {
        this.cargando = false
      }
    },
    async guardar() {
      this.error = ''
      this.guardando = true

      const cuerpo = {
        alias: this.f.alias,
        tipo: this.f.tipo,
        marca: this.f.marca,
        modelo: this.f.modelo,
        matricula: textoONulo(this.f.matricula),
        fecha_matriculacion: this.f.fecha_matriculacion,
        combustible: this.f.combustible,
        consumo_medio_l100: aNumeroONulo(this.f.consumo_medio_l100),
        km_anuales: aNumeroONulo(this.f.km_anuales),
        km_actuales: Number(this.f.km_actuales) || 0,
        presion_delantera_bar: aNumeroONulo(this.f.presion_delantera_bar),
        presion_trasera_bar: aNumeroONulo(this.f.presion_trasera_bar)
      }

      try {
        if (this.idEdicion) {
          await api(`/vehiculos/${this.idEdicion}`, { method: 'PUT', cuerpo })
        } else {
          await api('/vehiculos', { method: 'POST', cuerpo })
        }
        this.$router.push('/')
      } catch (e) {
        this.error = e.message
      } finally {
        this.guardando = false
      }
    }
  }
}
</script>
