"""Gamificación: resumen de puntos, nivel, racha y logros del usuario."""
from datetime import date

from fastapi import APIRouter, Depends

from app.database import engine
from app.schemas import ResumenGamificacion
from app.seguridad import usuario_actual
from app.servicios.gamificacion_db import resumen_usuario

router = APIRouter(prefix="/api/gamificacion", tags=["Gamificación"])


@router.get("/resumen", response_model=ResumenGamificacion)
def resumen(usuario: dict = Depends(usuario_actual)):
    with engine.connect() as conexion:
        return resumen_usuario(conexion, usuario["id"], date.today())
