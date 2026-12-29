"""Estadísticas y recomendaciones de sostenibilidad (sin base de datos).

Cada recomendación lleva el código de su fuente (docs/fuentes.md) cuando la tiene.
"""

# F2: se recomienda revisar la presión al menos una vez al mes
DIAS_ENTRE_CHEQUEOS = 30

CONSEJO_CONDUCCION = {
    "texto": "Evita excesos de velocidad, acelerones y frenazos: la conducción agresiva puede "
             "subir el consumo entre un 15 y un 30 % en autopista, y entre un 10 y un 40 % en "
             "tráfico de paradas y arranques.",
    "fuente": "F4",
}


def co2_anual_kg(consumo_l100: float | None, km_anuales: int | None, kg_co2_litro: float) -> float | None:
    """CO2 al año por el combustible quemado. None si faltan datos del vehículo."""
    if consumo_l100 is None or km_anuales is None:
        return None
    return round(consumo_l100 * km_anuales / 100 * kg_co2_litro, 1)


def recomendar_vehiculo(tipo: str, dias_sin_chequeo: int | None, fallos: list[str],
                        extra_consumo_pct: float | None, filtro_vencido: bool,
                        faltan_datos: bool) -> list[dict]:
    """Recomendaciones de un vehículo, con la seguridad siempre primero."""
    lista = []
    if fallos:
        lista.append({"texto": "Revisa antes de circular: " + ", ".join(fallos) + ".", "fuente": None})

    if dias_sin_chequeo is None:
        lista.append({"texto": "Haz su primer chequeo para saber cómo está.", "fuente": None})
    elif dias_sin_chequeo > DIAS_ENTRE_CHEQUEOS:
        lista.append({"texto": f"Han pasado {dias_sin_chequeo} días desde el último chequeo. "
                               "Revisa la presión de las ruedas al menos una vez al mes.",
                      "fuente": "F2"})

    if extra_consumo_pct:  # None o 0 no generan consejo
        porcentaje = str(extra_consumo_pct).replace(".", ",")
        lista.append({"texto": "Infla las ruedas a la presión recomendada: en el último chequeo "
                               f"suponían un {porcentaje} % más de consumo.", "fuente": "F1"})

    if filtro_vencido:
        lista.append({"texto": "Toca cambiar el filtro de aire. Mejora la aceleración; "
                               "en motores de inyección no reduce el consumo.", "fuente": "F3"})

    if faltan_datos and tipo == "coche":
        lista.append({"texto": "Añade el consumo medio y los km al año para poder estimar el CO₂.",
                      "fuente": None})
    return lista
