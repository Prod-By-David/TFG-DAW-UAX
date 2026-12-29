"""Regla de la ITV.

Fuente: Real Decreto 920/2017 (resumen en docs/fuentes.md, F6).
  - Primera ITV: a los 4 años de la matriculación (coches y motos).
  - Coches: después cada 2 años, y cada año a partir de los 10 años de antigüedad.
  - Motos: después cada 2 años.

SIMPLIFICACIONES (hay que contarlas en la memoria):
  1. La próxima ITV se calcula desde la fecha de la última ITV registrada
     (en la realidad cuenta la fecha de caducidad anterior si se pasa a tiempo).
  2. La periodicidad se decide con la antigüedad del vehículo EN LA FECHA de esa última ITV.
  3. Si el vehículo ya tiene 4 años o más y el usuario no ha registrado ninguna ITV,
     no inventamos nada: devolvemos "sin_datos" y se le pide que registre la última.
"""
from datetime import date

PRIMERA_ITV_ANIOS = 4

# Decisión de diseño (no viene de ninguna norma): avisar cuando falten 30 días o menos
AVISO_ITV_DIAS = 30


def sumar_anios(fecha: date, anios: int) -> date:
    """Suma años a una fecha. Si era 29 de febrero y el año nuevo no es bisiesto, pasa al 28."""
    try:
        return fecha.replace(year=fecha.year + anios)
    except ValueError:
        return fecha.replace(year=fecha.year + anios, day=28)


def anios_cumplidos(desde: date, hasta: date) -> int:
    """Años completos entre dos fechas (como la edad de una persona)."""
    anios = hasta.year - desde.year
    if (hasta.month, hasta.day) < (desde.month, desde.day):
        anios -= 1
    return anios


def periodicidad_anios(tipo: str, antiguedad: int) -> int:
    if tipo == "coche" and antiguedad >= 10:
        return 1
    return 2


def calcular_itv(tipo: str, fecha_matriculacion: date,
                 ultima_itv: date | None = None, hoy: date | None = None) -> dict:
    """Devuelve cuándo toca la próxima ITV y en qué estado está.

    Estados: "sin_datos", "al_dia", "proxima" (quedan AVISO_ITV_DIAS o menos) y "caducada".
    """
    hoy = hoy or date.today()
    primera_itv = sumar_anios(fecha_matriculacion, PRIMERA_ITV_ANIOS)

    if ultima_itv is None:
        if hoy > primera_itv:
            return {"estado": "sin_datos", "ultima_itv": None,
                    "proxima_itv": None, "dias_restantes": None}
        proxima = primera_itv
    else:
        antiguedad = anios_cumplidos(fecha_matriculacion, ultima_itv)
        proxima = sumar_anios(ultima_itv, periodicidad_anios(tipo, antiguedad))
        # Nunca antes de la primera ITV obligatoria
        proxima = max(proxima, primera_itv)

    dias = (proxima - hoy).days
    if dias < 0:
        estado = "caducada"
    elif dias <= AVISO_ITV_DIAS:
        estado = "proxima"
    else:
        estado = "al_dia"

    return {"estado": estado, "ultima_itv": ultima_itv,
            "proxima_itv": proxima, "dias_restantes": dias}
