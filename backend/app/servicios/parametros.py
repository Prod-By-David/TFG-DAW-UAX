"""Lee las constantes de cálculo de la tabla parametros_calculo."""
from sqlalchemy import text


def cargar_parametros(conexion) -> dict:
    filas = conexion.execute(text("SELECT clave, valor FROM parametros_calculo")).all()
    return {clave: float(valor) for clave, valor in filas}
