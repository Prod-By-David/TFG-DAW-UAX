"""Avisos de mantenimiento (aceite, filtro, pastillas) por kilómetros y por tiempo.

Regla: toca lo que llegue antes, los km o los meses. Los intervalos los pone el
usuario según el manual de su vehículo (o vienen del catálogo, cuando estén validados).

SIMPLIFICACIONES (para la memoria):
  - No se mide el desgaste real de las piezas: se calcula qué parte del intervalo se ha consumido.
  - Se usan los últimos km registrados; la app no sabe cuántos se han hecho desde entonces.
  - La fecha estimada supone que se circula siempre al mismo ritmo (km al año).
"""
import calendar
from datetime import date, timedelta

# Decisiones de diseño: con cuánta antelación se avisa
AVISO_KM = 1000
AVISO_DIAS = 30


def sumar_meses(fecha: date, meses: int) -> date:
    """Suma meses; si el día no existe en el mes destino, usa el último (31 ene + 1 = 28 feb)."""
    total = fecha.month - 1 + meses
    anio, mes = fecha.year + total // 12, total % 12 + 1
    return date(anio, mes, min(fecha.day, calendar.monthrange(anio, mes)[1]))


def calcular_aviso(ultima_fecha: date | None, ultimo_km: int | None, km_actuales: int,
                   intervalo_km: int | None, intervalo_meses: int | None,
                   km_anuales: int | None = None, hoy: date | None = None) -> dict:
    """Estados: "sin_intervalo", "sin_datos", "al_dia", "proximo" y "vencido"."""
    hoy = hoy or date.today()
    aviso = {"estado": "al_dia", "desgaste_pct": None, "km_restantes": None,
             "fecha_limite": None, "fecha_estimada_km": None}

    if intervalo_km is None and intervalo_meses is None:
        aviso["estado"] = "sin_intervalo"
        return aviso
    if ultima_fecha is None:
        aviso["estado"] = "sin_datos"
        return aviso

    consumido = []  # parte del intervalo ya gastada, por km y por tiempo
    vencido = proximo = False

    if intervalo_km is not None:
        restantes = ultimo_km + intervalo_km - km_actuales
        aviso["km_restantes"] = restantes
        consumido.append((km_actuales - ultimo_km) / intervalo_km)
        vencido = vencido or restantes < 0
        proximo = proximo or restantes <= AVISO_KM
        if km_anuales and restantes > 0:
            aviso["fecha_estimada_km"] = hoy + timedelta(days=round(restantes * 365 / km_anuales))

    if intervalo_meses is not None:
        limite = sumar_meses(ultima_fecha, intervalo_meses)
        aviso["fecha_limite"] = limite
        consumido.append((hoy - ultima_fecha).days / (limite - ultima_fecha).days)
        vencido = vencido or limite < hoy
        proximo = proximo or (limite - hoy).days <= AVISO_DIAS

    aviso["desgaste_pct"] = max(0, round(max(consumido) * 100))
    if vencido:
        aviso["estado"] = "vencido"
    elif proximo:
        aviso["estado"] = "proximo"
    return aviso
