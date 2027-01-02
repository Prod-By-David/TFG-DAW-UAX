"""Esquemas (Pydantic): definen qué datos entran y salen de la API.
FastAPI los usa para validar automáticamente lo que manda el cliente.
Los nombres de los campos coinciden con las columnas de la base de datos.
"""
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator


# ---------------------------------------------------------------- Usuarios
class UsuarioRegistro(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=50)


class UsuarioLogin(BaseModel):
    email: EmailStr
    password: str


class UsuarioSalida(BaseModel):
    # Fíjate en que aquí NO aparece la contraseña ni su hash
    id: int
    nombre: str
    email: EmailStr


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------------------------------------------------------------- Gamificación (parte 1)
class LogroNuevo(BaseModel):
    codigo: str
    nombre: str
    descripcion: str
    puntos_bonus: int


class DesglosePuntos(BaseModel):
    base: int
    completitud: int
    resueltos: int
    racha: int
    total: int
    motivo: str | None  # explica por qué no hay puntos, si es el caso


# ---------------------------------------------------------------- Vehículos
class VehiculoCrear(BaseModel):
    # Los límites numéricos son validaciones de "cordura" (evitar errores al teclear),
    # no datos científicos.
    alias: str = Field(min_length=2, max_length=50)
    tipo: Literal["coche", "moto"]
    marca: str = Field(min_length=1, max_length=50)
    modelo: str = Field(min_length=1, max_length=50)
    matricula: str | None = Field(default=None, max_length=10)
    fecha_matriculacion: date
    combustible: Literal["gasolina", "diesel"]
    consumo_medio_l100: float | None = Field(default=None, gt=0, le=30)
    km_anuales: int | None = Field(default=None, ge=0, le=200000)
    km_actuales: int = Field(default=0, ge=0, le=2000000)
    presion_delantera_bar: float | None = Field(default=None, ge=1, le=5)
    presion_trasera_bar: float | None = Field(default=None, ge=1, le=5)

    @field_validator("fecha_matriculacion")
    @classmethod
    def fecha_razonable(cls, valor: date) -> date:
        if valor > date.today():
            raise ValueError("La fecha de matriculación no puede ser futura")
        if valor.year < 1900:
            raise ValueError("La fecha de matriculación no es válida")
        return valor


class ItvSalida(BaseModel):
    estado: Literal["sin_datos", "al_dia", "proxima", "caducada"]
    ultima_itv: date | None
    proxima_itv: date | None
    dias_restantes: int | None


class VehiculoSalida(BaseModel):
    id: int
    alias: str
    tipo: Literal["coche", "moto"]
    marca: str
    modelo: str
    matricula: str | None
    fecha_matriculacion: date
    combustible: Literal["gasolina", "diesel"]
    consumo_medio_l100: float | None
    km_anuales: int | None
    km_actuales: int
    presion_delantera_bar: float | None
    presion_trasera_bar: float | None
    itv: ItvSalida
    logros_nuevos: list[LogroNuevo] = []  # solo se rellena al crear el vehículo


# ---------------------------------------------------------------- Mantenimientos
class MantenimientoCrear(BaseModel):
    tipo_codigo: str = Field(min_length=1, max_length=30)  # ITV, ACEITE, FILTRO_AIRE, PASTILLAS
    fecha: date
    km: int = Field(ge=0, le=2000000)
    coste: float | None = Field(default=None, ge=0, le=100000)
    notas: str | None = Field(default=None, max_length=255)

    @field_validator("fecha")
    @classmethod
    def fecha_no_futura(cls, valor: date) -> date:
        if valor > date.today():
            raise ValueError("La fecha no puede ser futura")
        return valor


class MantenimientoSalida(BaseModel):
    id: int
    tipo_codigo: str
    tipo_nombre: str
    fecha: date
    km: int
    coste: float | None
    notas: str | None


# ---------------------------------------------------------------- Inspecciones
class PuntoWizard(BaseModel):
    id: int
    categoria: Literal["neumaticos", "liquidos", "frenos", "luces", "arrastre", "seguridad"]
    nombre: str
    descripcion: str | None
    tipo_respuesta: Literal["estado", "presion"]
    eje: Literal["delantero", "trasero"] | None
    orden: int
    presion_recomendada_bar: float | None  # solo en los puntos de presión


class ResultadoEntrada(BaseModel):
    punto_id: int
    # En los puntos de tipo "estado" el cliente manda el estado.
    # En los de tipo "presion" manda la presión y el estado lo calcula el servidor.
    estado: Literal["ok", "atencion", "fallo"] | None = None
    presion_bar: float | None = Field(default=None, ge=0, le=5)
    nota: str | None = Field(default=None, max_length=255)


class InspeccionCrear(BaseModel):
    km: int = Field(ge=0, le=2000000)
    notas: str | None = Field(default=None, max_length=255)
    resultados: list[ResultadoEntrada] = Field(min_length=1)


class ResultadoSalida(BaseModel):
    punto_id: int
    categoria: str
    nombre: str
    estado: Literal["ok", "atencion", "fallo"]
    presion_bar: float | None
    presion_recomendada_bar: float | None
    nota: str | None


class ImpactoSalida(BaseModel):
    aplica: bool
    motivo: str | None
    deficit_medio_psi: float | None
    extra_consumo_pct: float | None
    extra_litros_100km: float | None
    extra_litros_anuales: float | None
    co2_extra_kg_anuales: float | None
    datos_faltantes: list[str]
    fuentes: list[str]


class InspeccionResumen(BaseModel):
    id: int
    fecha: datetime
    km: int
    puntos_ganados: int
    resultado_global: Literal["ok", "atencion", "fallo"]
    num_ok: int
    num_atencion: int
    num_fallo: int


class InspeccionDetalle(BaseModel):
    id: int
    vehiculo_id: int
    fecha: datetime
    km: int
    notas: str | None
    puntos_ganados: int
    resultado_global: Literal["ok", "atencion", "fallo"]
    resultados: list[ResultadoSalida]
    impacto: ImpactoSalida
    # Solo se rellenan al guardar la inspección (no al consultarla después)
    desglose_puntos: DesglosePuntos | None = None
    logros_nuevos: list[LogroNuevo] = []


# ---------------------------------------------------------------- Gamificación (parte 2)
class LogroEstado(BaseModel):
    codigo: str
    nombre: str
    descripcion: str
    puntos_bonus: int
    obtenido: bool
    fecha_obtenido: datetime | None


class ResumenGamificacion(BaseModel):
    puntos_totales: int
    puntos_inspecciones: int
    puntos_logros: int
    nivel: int
    puntos_para_siguiente_nivel: int
    racha_meses: int
    racha_en_riesgo: bool
    logros: list[LogroEstado]


# ---------------------------------------------------------------- Avisos de mantenimiento
class IntervaloEntrada(BaseModel):
    # Límites de cordura para evitar errores al teclear
    intervalo_km: int | None = Field(default=None, ge=500, le=200000)
    intervalo_meses: int | None = Field(default=None, ge=1, le=120)


class AvisoSalida(BaseModel):
    tipo_codigo: str
    tipo_nombre: str
    estado: Literal["sin_intervalo", "sin_datos", "al_dia", "proximo", "vencido"]
    desgaste_pct: int | None
    km_restantes: int | None
    fecha_limite: date | None
    fecha_estimada_km: date | None
    intervalo_km: int | None
    intervalo_meses: int | None
    origen_intervalo: Literal["vehiculo", "catalogo"] | None


class AvisoGaraje(BaseModel):
    vehiculo_id: int
    alias: str
    nombre: str
    estado: Literal["proximo", "vencido"]
    fecha_limite: date | None
    km_restantes: int | None


# ---------------------------------------------------------------- Estadísticas
class PuntoEvolucion(BaseModel):
    fecha: datetime
    extra_consumo_pct: float
    co2_extra_kg_anuales: float | None


class VehiculoSostenibilidad(BaseModel):
    vehiculo_id: int
    alias: str
    tipo: Literal["coche", "moto"]
    co2_anual_kg: float | None
    co2_extra_anual_kg: float | None
    evolucion: list[PuntoEvolucion]


class Recomendacion(BaseModel):
    vehiculo_id: int | None
    alias: str | None
    texto: str
    fuente: str | None


class Estadisticas(BaseModel):
    total_co2_extra_anual_kg: float
    vehiculos: list[VehiculoSostenibilidad]
    recomendaciones: list[Recomendacion]


class PresionesEntrada(BaseModel):
    delanteras: list[float] = []
    traseras: list[float] = []
