"""Reglas del wizard de inspección (sin base de datos, para poder probarlas solas)."""


def estado_presion(recomendada_bar: float, medida_bar: float,
                   tolerancia_ok_bar: float, tolerancia_fallo_bar: float) -> str:
    """Compara la presión medida con la recomendada.

    - diferencia <= tolerancia_ok      -> "ok"
    - diferencia <= tolerancia_fallo   -> "atencion"
    - más que eso                      -> "fallo"
    Cuenta la diferencia en los dos sentidos (muy baja o muy alta).
    Las tolerancias son PROVISIONALES (tabla parametros_calculo, pendientes de
    validar con el mecánico).
    """
    # round(..., 2): las presiones tienen 2 decimales y así evitamos errores de coma flotante
    diferencia = round(abs(medida_bar - recomendada_bar), 2)
    if diferencia <= tolerancia_ok_bar:
        return "ok"
    if diferencia <= tolerancia_fallo_bar:
        return "atencion"
    return "fallo"


def estado_global(estados: list[str]) -> str:
    """El resultado de la inspección es el del peor punto. No se guarda en la base
    de datos: se deduce de los resultados."""
    if "fallo" in estados:
        return "fallo"
    if "atencion" in estados:
        return "atencion"
    return "ok"
