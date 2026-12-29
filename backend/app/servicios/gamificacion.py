"""Reglas de la gamificación (sin base de datos, para poder probarlas solas).

Diseño completo y justificación en docs/gamificacion.md.
Fuentes: F8 (definición de gamificación), F9 (eficacia y condiciones) y F2
(recomendación de revisar la presión una vez al mes, base de la racha mensual).

OJO: los valores numéricos de abajo son DECISIONES DE DISEÑO propias, no salen
de ninguna fuente. Están todos aquí arriba para poder ajustarlos en un solo sitio.
"""
from datetime import date

PUNTOS_BASE = 10                # por completar una inspección
PUNTOS_COMPLETITUD_MAX = 10     # según el porcentaje de puntos respondidos
PUNTOS_POR_RESUELTO = 5         # por cada problema que estaba mal y ahora está ok
MAX_RESUELTOS = 3               # tope de problemas resueltos que puntúan
PUNTOS_POR_MES_DE_RACHA = 5     # bonus de racha = 5 x meses de racha...
MAX_MESES_RACHA_BONUS = 6       # ...con un tope de 6 meses (30 puntos)
PUNTOS_POR_NIVEL = 100

RACHA_LOGRO_MESES = 3           # meses seguidos para el logro RACHA_3_MESES
RUEDAS_MIN_PRESION_PERFECTA = 2  # ruedas medidas para el logro PRESION_PERFECTA


# ------------------------------------------------------------------ Racha
def mes_anterior(anio: int, mes: int) -> tuple[int, int]:
    return (anio - 1, 12) if mes == 1 else (anio, mes - 1)


def calcular_racha(meses_con_inspeccion: set[tuple[int, int]], hoy: date) -> dict:
    """Meses naturales consecutivos con al menos una inspección.

    La racha sigue viva si este mes todavía no hay inspección pero el anterior sí
    (en ese caso "en_riesgo" es True: hay que inspeccionar antes de que acabe el mes).
    """
    actual = (hoy.year, hoy.month)
    if actual in meses_con_inspeccion:
        cursor, en_riesgo = actual, False
    else:
        anterior = mes_anterior(*actual)
        if anterior not in meses_con_inspeccion:
            return {"racha_meses": 0, "en_riesgo": False}
        cursor, en_riesgo = anterior, True

    racha = 0
    while cursor in meses_con_inspeccion:
        racha += 1
        cursor = mes_anterior(*cursor)
    return {"racha_meses": racha, "en_riesgo": en_riesgo}


# ------------------------------------------------------------------ Puntos
def contar_resueltos(anteriores: dict[int, str], actuales: dict[int, str]) -> int:
    """Puntos que en la inspección anterior estaban en atención o fallo y ahora están ok.
    Los diccionarios son {id_del_punto: estado}."""
    return sum(
        1 for punto, estado in actuales.items()
        if estado == "ok" and anteriores.get(punto) in ("atencion", "fallo")
    )


def calcular_puntos_inspeccion(respondidos: int, total_puntos: int, resueltos: int,
                               primera_del_dia: bool, primera_del_mes: bool,
                               racha_meses: int) -> dict:
    """Desglose de puntos de una inspección.

    - Solo puntúa la primera inspección de cada vehículo por día (anti-abuso).
    - El bonus de racha solo se da en la primera inspección puntuable de cada mes.
    - Se premia el acto de comprobar, NUNCA que el resultado sea "ok".
    """
    if not primera_del_dia:
        return {"base": 0, "completitud": 0, "resueltos": 0, "racha": 0, "total": 0,
                "motivo": "Este vehículo ya puntuó hoy: la inspección se guarda pero no suma puntos."}

    base = PUNTOS_BASE
    if total_puntos > 0:
        # Redondeo "hacia arriba en el .5" con enteros (round() de Python redondea al par)
        completitud = (2 * PUNTOS_COMPLETITUD_MAX * respondidos + total_puntos) // (2 * total_puntos)
        completitud = min(completitud, PUNTOS_COMPLETITUD_MAX)
    else:
        completitud = 0
    puntos_resueltos = min(resueltos, MAX_RESUELTOS) * PUNTOS_POR_RESUELTO
    puntos_racha = (PUNTOS_POR_MES_DE_RACHA * min(racha_meses, MAX_MESES_RACHA_BONUS)
                    if primera_del_mes else 0)

    return {"base": base, "completitud": completitud, "resueltos": puntos_resueltos,
            "racha": puntos_racha,
            "total": base + completitud + puntos_resueltos + puntos_racha,
            "motivo": None}


# ------------------------------------------------------------------ Nivel
def calcular_nivel(puntos_totales: int) -> dict:
    return {"nivel": 1 + puntos_totales // PUNTOS_POR_NIVEL,
            "puntos_para_siguiente": PUNTOS_POR_NIVEL - puntos_totales % PUNTOS_POR_NIVEL}


# ------------------------------------------------------------------ Logros
def logros_a_conceder(ya_obtenidos: set[str], racha_meses: int, num_inspecciones: int,
                      estados_presion: list[str], num_vehiculos: int) -> list[str]:
    """Códigos de los logros que se cumplen y que el usuario todavía no tiene.

    Las condiciones son idempotentes (si ya se cumplieron, ya estarán en ya_obtenidos),
    así que se puede llamar tanto al guardar una inspección como al crear un vehículo.
    """
    candidatos = []
    if num_inspecciones >= 1:
        candidatos.append("PRIMER_CHEQUEO")
    if racha_meses >= RACHA_LOGRO_MESES:
        candidatos.append("RACHA_3_MESES")
    if len(estados_presion) >= RUEDAS_MIN_PRESION_PERFECTA and all(e == "ok" for e in estados_presion):
        candidatos.append("PRESION_PERFECTA")
    if num_vehiculos >= 2:
        candidatos.append("GARAJE_DOBLE")
    return [codigo for codigo in candidatos if codigo not in ya_obtenidos]
