"""SafeTrip API - punto de entrada.

Endpoints actuales:
  - /api/health      -> comprueba que la API llega a la base de datos
  - /api/parametros  -> lista las constantes de cálculo con su fuente
  - /api/auth/...    -> registro, login y datos del usuario (routers/auth.py)
  - /api/vehiculos/... -> garaje y mantenimientos (routers/vehiculos.py)
  - /api/vehiculos/{id}/wizard e /inspecciones (routers/inspecciones.py)
  - /api/gamificacion/resumen -> puntos, nivel, racha y logros (routers/gamificacion.py)
"""
from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from app.database import engine
from app.routers import auth, avisos, estadisticas, gamificacion, inspecciones, vehiculos

app = FastAPI(title="SafeTrip API", version="0.8.0")
app.include_router(auth.router)
app.include_router(vehiculos.router)
app.include_router(inspecciones.router)
app.include_router(gamificacion.router)
app.include_router(avisos.router)
app.include_router(estadisticas.router)


@app.get("/api/health")
def health():
    try:
        with engine.connect() as conexion:
            conexion.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="No se puede conectar con la base de datos")
    return {"estado": "ok", "base_de_datos": "conectada"}


@app.get("/api/parametros")
def listar_parametros():
    consulta = text(
        "SELECT clave, valor, unidad, fuente FROM parametros_calculo ORDER BY clave"
    )
    with engine.connect() as conexion:
        filas = conexion.execute(consulta).mappings().all()
    return [dict(fila) for fila in filas]


@app.get("/api/tipos-mantenimiento")
def listar_tipos_mantenimiento():
    consulta = text("SELECT codigo, nombre, aplica_a FROM tipos_mantenimiento ORDER BY id")
    with engine.connect() as conexion:
        filas = conexion.execute(consulta).mappings().all()
    return [dict(fila) for fila in filas]
