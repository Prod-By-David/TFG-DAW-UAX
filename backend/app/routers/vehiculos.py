"""Garaje: CRUD de vehículos y registro de mantenimientos.

Todos los endpoints exigen estar logueado (Depends(usuario_actual)) y
filtran SIEMPRE por el id del usuario del token, para que nadie pueda ver
ni tocar los vehículos de otro usuario.
Si un vehículo no es tuyo, respondemos 404 (como si no existiera) y no 403,
así no revelamos que ese id existe.
"""
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import text

from app.database import engine
from app.schemas import (MantenimientoCrear, MantenimientoSalida,
                         VehiculoCrear, VehiculoSalida)
from app.seguridad import usuario_actual
from app.servicios.gamificacion_db import evaluar_garaje
from app.servicios.itv import calcular_itv

router = APIRouter(prefix="/api/vehiculos", tags=["Garaje"])

# Vehículo + fecha de su última ITV registrada (subconsulta)
SELECT_VEHICULO = """
    SELECT v.*,
           (SELECT MAX(m.fecha)
              FROM mantenimientos m
              JOIN tipos_mantenimiento t ON t.id = m.tipo_id
             WHERE m.vehiculo_id = v.id AND t.codigo = 'ITV') AS ultima_itv
      FROM vehiculos v
     WHERE v.usuario_id = :usuario_id
"""


def armar_vehiculo(fila) -> dict:
    """Convierte una fila de la base de datos en el diccionario que devuelve la API."""
    datos = dict(fila)
    ultima_itv = datos.pop("ultima_itv")
    datos.pop("usuario_id")
    # MySQL devuelve los DECIMAL como Decimal de Python; los pasamos a float para el JSON
    for campo in ("consumo_medio_l100", "presion_delantera_bar", "presion_trasera_bar"):
        if datos[campo] is not None:
            datos[campo] = float(datos[campo])
    datos["itv"] = calcular_itv(datos["tipo"], datos["fecha_matriculacion"], ultima_itv)
    return datos


def obtener_vehiculo(conexion, vehiculo_id: int, usuario_id: int):
    fila = conexion.execute(
        text(SELECT_VEHICULO + " AND v.id = :id"),
        {"usuario_id": usuario_id, "id": vehiculo_id},
    ).mappings().first()
    if fila is None:
        raise HTTPException(status_code=404, detail="Vehículo no encontrado")
    return fila


# ---------------------------------------------------------------- Vehículos
@router.get("", response_model=list[VehiculoSalida])
def listar_vehiculos(usuario: dict = Depends(usuario_actual)):
    with engine.connect() as conexion:
        filas = conexion.execute(
            text(SELECT_VEHICULO + " ORDER BY v.id"),
            {"usuario_id": usuario["id"]},
        ).mappings().all()
    return [armar_vehiculo(fila) for fila in filas]


@router.post("", response_model=VehiculoSalida, status_code=201)
def crear_vehiculo(datos: VehiculoCrear, usuario: dict = Depends(usuario_actual)):
    with engine.begin() as conexion:
        resultado = conexion.execute(
            text(
                "INSERT INTO vehiculos (usuario_id, alias, tipo, marca, modelo, matricula, "
                "fecha_matriculacion, combustible, consumo_medio_l100, km_anuales, km_actuales, "
                "presion_delantera_bar, presion_trasera_bar) "
                "VALUES (:usuario_id, :alias, :tipo, :marca, :modelo, :matricula, "
                ":fecha_matriculacion, :combustible, :consumo_medio_l100, :km_anuales, :km_actuales, "
                ":presion_delantera_bar, :presion_trasera_bar)"
            ),
            {**datos.model_dump(), "usuario_id": usuario["id"]},
        )
        fila = obtener_vehiculo(conexion, resultado.lastrowid, usuario["id"])
        logros_nuevos = evaluar_garaje(conexion, usuario["id"])
    datos_vehiculo = armar_vehiculo(fila)
    datos_vehiculo["logros_nuevos"] = logros_nuevos
    return datos_vehiculo


@router.get("/{vehiculo_id}", response_model=VehiculoSalida)
def ver_vehiculo(vehiculo_id: int, usuario: dict = Depends(usuario_actual)):
    with engine.connect() as conexion:
        fila = obtener_vehiculo(conexion, vehiculo_id, usuario["id"])
    return armar_vehiculo(fila)


@router.put("/{vehiculo_id}", response_model=VehiculoSalida)
def actualizar_vehiculo(vehiculo_id: int, datos: VehiculoCrear,
                        usuario: dict = Depends(usuario_actual)):
    with engine.begin() as conexion:
        obtener_vehiculo(conexion, vehiculo_id, usuario["id"])  # comprueba que es suyo
        conexion.execute(
            text(
                "UPDATE vehiculos SET alias = :alias, tipo = :tipo, marca = :marca, "
                "modelo = :modelo, matricula = :matricula, "
                "fecha_matriculacion = :fecha_matriculacion, combustible = :combustible, "
                "consumo_medio_l100 = :consumo_medio_l100, km_anuales = :km_anuales, "
                "km_actuales = :km_actuales, presion_delantera_bar = :presion_delantera_bar, "
                "presion_trasera_bar = :presion_trasera_bar "
                "WHERE id = :id AND usuario_id = :usuario_id"
            ),
            {**datos.model_dump(), "id": vehiculo_id, "usuario_id": usuario["id"]},
        )
        fila = obtener_vehiculo(conexion, vehiculo_id, usuario["id"])
    return armar_vehiculo(fila)


@router.delete("/{vehiculo_id}", status_code=204)
def borrar_vehiculo(vehiculo_id: int, usuario: dict = Depends(usuario_actual)):
    with engine.begin() as conexion:
        obtener_vehiculo(conexion, vehiculo_id, usuario["id"])
        # Las inspecciones y mantenimientos del vehículo se borran solos (ON DELETE CASCADE)
        conexion.execute(
            text("DELETE FROM vehiculos WHERE id = :id AND usuario_id = :usuario_id"),
            {"id": vehiculo_id, "usuario_id": usuario["id"]},
        )
    return Response(status_code=204)


# ---------------------------------------------------------------- Mantenimientos
@router.get("/{vehiculo_id}/mantenimientos", response_model=list[MantenimientoSalida])
def listar_mantenimientos(vehiculo_id: int, usuario: dict = Depends(usuario_actual)):
    with engine.connect() as conexion:
        obtener_vehiculo(conexion, vehiculo_id, usuario["id"])
        filas = conexion.execute(
            text(
                "SELECT m.id, t.codigo AS tipo_codigo, t.nombre AS tipo_nombre, "
                "       m.fecha, m.km, m.coste, m.notas "
                "  FROM mantenimientos m "
                "  JOIN tipos_mantenimiento t ON t.id = m.tipo_id "
                " WHERE m.vehiculo_id = :vehiculo_id "
                " ORDER BY m.fecha DESC, m.id DESC"
            ),
            {"vehiculo_id": vehiculo_id},
        ).mappings().all()
    resultado = []
    for fila in filas:
        datos = dict(fila)
        if datos["coste"] is not None:
            datos["coste"] = float(datos["coste"])
        resultado.append(datos)
    return resultado


@router.post("/{vehiculo_id}/mantenimientos", response_model=MantenimientoSalida, status_code=201)
def registrar_mantenimiento(vehiculo_id: int, datos: MantenimientoCrear,
                            usuario: dict = Depends(usuario_actual)):
    with engine.begin() as conexion:
        vehiculo = obtener_vehiculo(conexion, vehiculo_id, usuario["id"])

        tipo = conexion.execute(
            text("SELECT id, codigo, nombre, aplica_a FROM tipos_mantenimiento WHERE codigo = :codigo"),
            {"codigo": datos.tipo_codigo.upper()},
        ).mappings().first()
        if tipo is None:
            raise HTTPException(status_code=400, detail="Tipo de mantenimiento desconocido")
        if tipo["aplica_a"] not in ("ambos", vehiculo["tipo"]):
            raise HTTPException(status_code=400,
                                detail=f"Ese mantenimiento no aplica a un/a {vehiculo['tipo']}")
        if datos.fecha < vehiculo["fecha_matriculacion"]:
            raise HTTPException(status_code=400,
                                detail="La fecha no puede ser anterior a la matriculación")

        resultado = conexion.execute(
            text(
                "INSERT INTO mantenimientos (vehiculo_id, tipo_id, fecha, km, coste, notas) "
                "VALUES (:vehiculo_id, :tipo_id, :fecha, :km, :coste, :notas)"
            ),
            {"vehiculo_id": vehiculo_id, "tipo_id": tipo["id"], "fecha": datos.fecha,
             "km": datos.km, "coste": datos.coste, "notas": datos.notas},
        )
        # Si el mantenimiento tiene más km que los que teníamos, actualizamos el cuentakilómetros
        conexion.execute(
            text("UPDATE vehiculos SET km_actuales = GREATEST(km_actuales, :km) WHERE id = :id"),
            {"km": datos.km, "id": vehiculo_id},
        )

    return {"id": resultado.lastrowid, "tipo_codigo": tipo["codigo"], "tipo_nombre": tipo["nombre"],
            "fecha": datos.fecha, "km": datos.km, "coste": datos.coste, "notas": datos.notas}


@router.delete("/{vehiculo_id}/mantenimientos/{mantenimiento_id}", status_code=204)
def borrar_mantenimiento(vehiculo_id: int, mantenimiento_id: int,
                         usuario: dict = Depends(usuario_actual)):
    with engine.begin() as conexion:
        obtener_vehiculo(conexion, vehiculo_id, usuario["id"])
        resultado = conexion.execute(
            text("DELETE FROM mantenimientos WHERE id = :id AND vehiculo_id = :vehiculo_id"),
            {"id": mantenimiento_id, "vehiculo_id": vehiculo_id},
        )
        if resultado.rowcount == 0:
            raise HTTPException(status_code=404, detail="Mantenimiento no encontrado")
    return Response(status_code=204)
