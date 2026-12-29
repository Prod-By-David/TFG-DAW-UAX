"""Cálculo del consumo extra y del CO2 por presión baja de los neumáticos.

Fuentes (docs/fuentes.md):
  F1  fueleconomy.gov: +0,2 % de consumo por cada psi que baja la presión media.
  F5  MITECO: kg de CO2 por litro de combustible.

Fórmula:
  deficit_medio_psi    = media de (recomendada - medida) de cada rueda, en psi
  extra_consumo_pct    = deficit_medio_psi * 0,2
  extra_litros_anuales = (consumo_l100 * km_anuales / 100) * extra_consumo_pct / 100
  co2_extra_kg         = extra_litros_anuales * kg_co2_por_litro

SIMPLIFICACIONES (hay que contarlas en la memoria):
  1. Una rueda con la presión por encima de la recomendada no compensa a otra que está baja.
  2. Se hace la media de las ruedas que se han medido en la inspección.
  3. El dato F1 es de EE. UU. y lo aplicamos a España.
  4. Solo coches: no hay fuente fiable para motos.
  5. Se supone que la presión baja se mantiene todo el año (es una estimación).
"""

FUENTES = ["F1", "F5"]


def _sin_calculo(motivo: str) -> dict:
    return {"aplica": False, "motivo": motivo, "deficit_medio_psi": None,
            "extra_consumo_pct": None, "extra_litros_100km": None,
            "extra_litros_anuales": None, "co2_extra_kg_anuales": None,
            "datos_faltantes": [], "fuentes": FUENTES}


def calcular_impacto(tipo: str, combustible: str, consumo_l100: float | None,
                     km_anuales: int | None, presiones: list[tuple[float, float]],
                     params: dict) -> dict:
    """presiones: lista de (recomendada_bar, medida_bar), una por cada rueda medida.
    params: diccionario con las constantes de la tabla parametros_calculo."""
    if tipo != "coche":
        return _sin_calculo("El cálculo de consumo solo se aplica a coches: "
                            "no hay una fuente fiable para motos.")
    if not presiones:
        return _sin_calculo("En esta inspección no se ha medido la presión de ninguna rueda.")

    psi_por_bar = params["psi_por_bar"]
    deficits_psi = [max(recomendada - medida, 0) * psi_por_bar
                    for recomendada, medida in presiones]
    deficit_medio = sum(deficits_psi) / len(deficits_psi)
    extra_pct = deficit_medio * params["extra_consumo_pct_por_psi"]

    resultado = {"aplica": True, "motivo": None,
                 "deficit_medio_psi": round(deficit_medio, 2),
                 "extra_consumo_pct": round(extra_pct, 2),
                 "extra_litros_100km": None, "extra_litros_anuales": None,
                 "co2_extra_kg_anuales": None, "datos_faltantes": [],
                 "fuentes": FUENTES}

    if consumo_l100 is None:
        resultado["datos_faltantes"].append("consumo_medio_l100")
    else:
        resultado["extra_litros_100km"] = round(consumo_l100 * extra_pct / 100, 3)
    if km_anuales is None:
        resultado["datos_faltantes"].append("km_anuales")

    if not resultado["datos_faltantes"]:
        litros_anuales = consumo_l100 * km_anuales / 100
        litros_extra = litros_anuales * extra_pct / 100
        factor_co2 = params[f"co2_kg_litro_{combustible}"]
        resultado["extra_litros_anuales"] = round(litros_extra, 2)
        resultado["co2_extra_kg_anuales"] = round(litros_extra * factor_co2, 2)

    return resultado
