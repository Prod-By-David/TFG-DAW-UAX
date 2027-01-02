"""Wizard de inspección pre-viaje: preguntas, guardado de resultados e historial.

Flujo:
  1. GET  /api/vehiculos/{id}/wizard       -> qué hay que preguntar a este vehículo
  2. POST /api/vehiculos/{id}/inspecciones -> guarda el chequeo y devuelve el resultado
                                              y el impacto en consumo y CO2
  3. GET  /api/vehiculos/{id}/inspecciones -> historial
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from app.database import engine
from app.routers.vehiculos import obtener_vehiculo
from app.schemas import (ImpactoSalida, InspeccionCrear, InspeccionDetalle, InspeccionResumen,
                         PresionesEntrada, PuntoWizard)
from app.seguridad import usuario_actual
from app.servicios.consumo import calcular_impacto
from app.servicios.gamificacion_db import procesar_inspeccion
from app.servicios.inspeccion import estado_global, estado_presion
from app.servicios.parametros import cargar_parametros

router = APIRouter(prefix="/api/vehiculos", tags=["Inspecciones"])


def _presion_recomendada(vehiculo, eje: str | None) -> float | None:
    """Presión recomendada del vehículo para el eje delantero o trasero."""
    if eje == "delantero":
        valor = vehiculo["presion_delantera_bar"]
    elif eje == "trasero":
        valor = vehiculo["presion_trasera_bar"]
    else:
        valor = None
    return float(valor) if valor is not None else None


def _puntos_aplicables(conexion, tipo_vehiculo: str):
    return conexion.execute(
        text(
            "SELECT id, categoria, nombre, descripcion, tipo_respuesta, eje, orden "
            "  FROM puntos_inspeccion "
            " WHERE aplica_a IN ('ambos', :tipo) "
            " ORDER BY orden"
        ),
        {"tipo": tipo_vehiculo},
    ).mappings().all()


def _armar_detalle(conexion, vehiculo, inspeccion_id: int, params: dict) -> dict:
    """Lee una inspección con sus resultados y calcula el resultado global y el impacto."""
    inspeccion = conexion.execute(
        text(
            "SELECT id, vehiculo_id, fecha, km, notas, puntos_ganados "
            "  FROM inspecciones WHERE id = :id AND vehiculo_id = :vehiculo_id"
        ),
        {"id": inspeccion_id, "vehiculo_id": vehiculo["id"]},
    ).mappings().first()
    if inspeccion is None:
        raise HTTPException(status_code=404, detail="Inspección no encontrada")

    filas = conexion.execute(
        text(
            "SELECT r.punto_id, p.categoria, p.nombre, p.eje, r.estado, r.presion_bar, r.nota "
            "  FROM resultados_inspeccion r "
            "  JOIN puntos_inspeccion p ON p.id = r.punto_id "
            " WHERE r.inspeccion_id = :id "
            " ORDER BY p.orden"
        ),
        {"id": inspeccion_id},
    ).mappings().all()

    resultados = []
    presiones = []  # (recomendada, medida) de cada rueda medida, para el cálculo de consumo
    for fila in filas:
        medida = float(fila["presion_bar"]) if fila["presion_bar"] is not None else None
        recomendada = _presion_recomendada(vehiculo, fila["eje"]) if medida is not None else None
        if medida is not None and recomendada is not None:
            presiones.append((recomendada, medida))
        resultados.append({
            "punto_id": fila["punto_id"], "categoria": fila["categoria"],
            "nombre": fila["nombre"], "estado": fila["estado"],
            "presion_bar": medida, "presion_recomendada_bar": recomendada,
            "nota": fila["nota"],
        })

    consumo = vehiculo["consumo_medio_l100"]
    impacto = calcular_impacto(
        vehiculo["tipo"], vehiculo["combustible"],
        float(consumo) if consumo is not None else None,
        vehiculo["km_anuales"], presiones, params,
    )
    return {
        **dict(inspeccion),
        "resultado_global": estado_global([r["estado"] for r in resultados]),
        "resultados": resultados,
        "impacto": impacto,
    }


# ---------------------------------------------------------------- 1. Wizard
@router.get("/{vehiculo_id}/wizard", response_model=list[PuntoWizard])
def obtener_wizard(vehiculo_id: int, usuario: dict = Depends(usuario_actual)):
    with engine.connect() as conexion:
        vehiculo = obtener_vehiculo(conexion, vehiculo_id, usuario["id"])
        puntos = _puntos_aplicables(conexion, vehiculo["tipo"])
    return [
        {**dict(punto), "presion_recomendada_bar": _presion_recomendada(vehiculo, punto["eje"])}
        for punto in puntos
    ]


# ---------------------------------------------------------------- 2. Guardar inspección
@router.post("/{vehiculo_id}/inspecciones", response_model=InspeccionDetalle, status_code=201)
def crear_inspeccion(vehiculo_id: int, datos: InspeccionCrear,
                     usuario: dict = Depends(usuario_actual)):
    # engine.begin(): si algo falla (HTTPException incluida) se deshace TODO lo insertado
    with engine.begin() as conexion:
        vehiculo = obtener_vehiculo(conexion, vehiculo_id, usuario["id"])

        if datos.km < vehiculo["km_actuales"]:
            raise HTTPException(
                status_code=400,
                detail=f"Los km no pueden ser menores que los actuales del vehículo ({vehiculo['km_actuales']})",
            )

        params = cargar_parametros(conexion)
        puntos = {punto["id"]: punto for punto in _puntos_aplicables(conexion, vehiculo["tipo"])}

        ids = [resultado.punto_id for resultado in datos.resultados]
        if len(ids) != len(set(ids)):
            raise HTTPException(status_code=400, detail="Hay puntos repetidos en la inspección")

        # No se obliga a responder todos los puntos: algunos pueden no aplicar a un vehículo
        # concreto (por ejemplo, el refrigerante en una moto refrigerada por aire).
        filas = []
        estados_presion = []  # para el logro Presión perfecta
        for resultado in datos.resultados:
            punto = puntos.get(resultado.punto_id)
            if punto is None:
                raise HTTPException(
                    status_code=400,
                    detail=f"El punto {resultado.punto_id} no existe o no aplica a este vehículo",
                )

            if punto["tipo_respuesta"] == "presion":
                recomendada = _presion_recomendada(vehiculo, punto["eje"])
                if resultado.presion_bar is None:
                    raise HTTPException(status_code=400, detail=f"Falta la presión de '{punto['nombre']}'")
                if recomendada is None:
                    raise HTTPException(
                        status_code=400,
                        detail="Falta la presión recomendada del vehículo: edítalo en el garaje y añádela",
                    )
                # El estado de una presión lo decide el servidor, no el cliente
                estado = estado_presion(recomendada, resultado.presion_bar,
                                        params["presion_tolerancia_ok_bar"],
                                        params["presion_tolerancia_fallo_bar"])
                presion = resultado.presion_bar
                estados_presion.append(estado)
            else:
                if resultado.estado is None:
                    raise HTTPException(status_code=400, detail=f"Falta el estado de '{punto['nombre']}'")
                estado = resultado.estado
                presion = None

            filas.append({"punto_id": resultado.punto_id, "estado": estado,
                          "presion_bar": presion, "nota": resultado.nota})

        # puntos_ganados empieza en 0; la gamificación lo calcula y actualiza más abajo
        nueva = conexion.execute(
            text("INSERT INTO inspecciones (vehiculo_id, km, puntos_ganados, notas) "
                 "VALUES (:vehiculo_id, :km, 0, :notas)"),
            {"vehiculo_id": vehiculo_id, "km": datos.km, "notas": datos.notas},
        )
        inspeccion_id = nueva.lastrowid

        conexion.execute(
            text("INSERT INTO resultados_inspeccion (inspeccion_id, punto_id, estado, presion_bar, nota) "
                 "VALUES (:inspeccion_id, :punto_id, :estado, :presion_bar, :nota)"),
            [{**fila, "inspeccion_id": inspeccion_id} for fila in filas],
        )
        conexion.execute(
            text("UPDATE vehiculos SET km_actuales = GREATEST(km_actuales, :km) WHERE id = :id"),
            {"km": datos.km, "id": vehiculo_id},
        )

        # Gamificación: calcula y guarda los puntos de esta inspección y concede logros
        gamificacion = procesar_inspeccion(
            conexion, usuario["id"], vehiculo_id, inspeccion_id,
            respuestas={fila["punto_id"]: fila["estado"] for fila in filas},
            total_puntos=len(puntos), estados_presion=estados_presion,
        )

        detalle = _armar_detalle(conexion, vehiculo, inspeccion_id, params)
        detalle["desglose_puntos"] = gamificacion["desglose"]
        detalle["logros_nuevos"] = gamificacion["logros_nuevos"]
        return detalle


# ---------------------------------------------------------------- 3. Historial
@router.get("/{vehiculo_id}/inspecciones", response_model=list[InspeccionResumen])
def listar_inspecciones(vehiculo_id: int, usuario: dict = Depends(usuario_actual)):
    with engine.connect() as conexion:
        obtener_vehiculo(conexion, vehiculo_id, usuario["id"])
        filas = conexion.execute(
            text(
                "SELECT i.id, i.fecha, i.km, i.puntos_ganados, "
                "       SUM(r.estado = 'ok') AS num_ok, "
                "       SUM(r.estado = 'atencion') AS num_atencion, "
                "       SUM(r.estado = 'fallo') AS num_fallo "
                "  FROM inspecciones i "
                "  LEFT JOIN resultados_inspeccion r ON r.inspeccion_id = i.id "
                " WHERE i.vehiculo_id = :vehiculo_id "
                " GROUP BY i.id "
                " ORDER BY i.fecha DESC, i.id DESC"
            ),
            {"vehiculo_id": vehiculo_id},
        ).mappings().all()

    resumenes = []
    for fila in filas:
        num_ok = int(fila["num_ok"] or 0)
        num_atencion = int(fila["num_atencion"] or 0)
        num_fallo = int(fila["num_fallo"] or 0)
        if num_fallo > 0:
            global_ = "fallo"
        elif num_atencion > 0:
            global_ = "atencion"
        else:
            global_ = "ok"
        resumenes.append({
            "id": fila["id"], "fecha": fila["fecha"], "km": fila["km"],
            "puntos_ganados": fila["puntos_ganados"], "resultado_global": global_,
            "num_ok": num_ok, "num_atencion": num_atencion, "num_fallo": num_fallo,
        })
    return resumenes


@router.get("/{vehiculo_id}/inspecciones/{inspeccion_id}", response_model=InspeccionDetalle)
def ver_inspeccion(vehiculo_id: int, inspeccion_id: int, usuario: dict = Depends(usuario_actual)):
    with engine.connect() as conexion:
        vehiculo = obtener_vehiculo(conexion, vehiculo_id, usuario["id"])
        params = cargar_parametros(conexion)
        return _armar_detalle(conexion, vehiculo, inspeccion_id, params)


@router.post("/{vehiculo_id}/estimacion", response_model=ImpactoSalida)
def estimar(vehiculo_id: int, datos: PresionesEntrada, usuario: dict = Depends(usuario_actual)):
    """Calcula el impacto mientras el usuario escribe las presiones. No guarda nada."""
    with engine.connect() as conexion:
        vehiculo = obtener_vehiculo(conexion, vehiculo_id, usuario["id"])
        params = cargar_parametros(conexion)
    presiones = []
    for eje, medidas in (("delantero", datos.delanteras), ("trasero", datos.traseras)):
        recomendada = _presion_recomendada(vehiculo, eje)
        if recomendada is not None:
            presiones += [(recomendada, m) for m in medidas if 0 <= m <= 5]
    consumo = vehiculo["consumo_medio_l100"]
    return calcular_impacto(vehiculo["tipo"], vehiculo["combustible"],
                            float(consumo) if consumo is not None else None,
                            vehiculo["km_anuales"], presiones, params)
