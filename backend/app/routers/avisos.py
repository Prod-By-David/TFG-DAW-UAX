"""Avisos de mantenimiento: por vehículo, intervalos propios y resumen del garaje."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from app.database import engine
from app.routers.vehiculos import SELECT_VEHICULO, armar_vehiculo, obtener_vehiculo
from app.schemas import AvisoGaraje, AvisoSalida, IntervaloEntrada
from app.seguridad import usuario_actual
from app.servicios.mantenimiento import calcular_aviso

router = APIRouter(prefix="/api", tags=["Avisos"])


def avisos_vehiculo(conexion, vehiculo) -> list[dict]:
    """Un aviso por cada tipo de mantenimiento que aplica (la ITV tiene su propia regla)."""
    tipos = conexion.execute(
        text(
            "SELECT t.id, t.codigo, t.nombre, "
            "       t.intervalo_km AS km_catalogo, t.intervalo_meses AS meses_catalogo, "
            "       iv.intervalo_km AS km_propio, iv.intervalo_meses AS meses_propio "
            "  FROM tipos_mantenimiento t "
            "  LEFT JOIN intervalos_vehiculo iv "
            "         ON iv.tipo_id = t.id AND iv.vehiculo_id = :vehiculo_id "
            " WHERE t.codigo <> 'ITV' AND t.aplica_a IN ('ambos', :tipo) "
            " ORDER BY t.id"
        ),
        {"vehiculo_id": vehiculo["id"], "tipo": vehiculo["tipo"]},
    ).mappings().all()

    avisos = []
    for tipo in tipos:
        # El intervalo puesto por el usuario tiene prioridad sobre el del catálogo
        if tipo["km_propio"] is not None or tipo["meses_propio"] is not None:
            km, meses, origen = tipo["km_propio"], tipo["meses_propio"], "vehiculo"
        elif tipo["km_catalogo"] is not None or tipo["meses_catalogo"] is not None:
            km, meses, origen = tipo["km_catalogo"], tipo["meses_catalogo"], "catalogo"
        else:
            km, meses, origen = None, None, None

        ultimo = conexion.execute(
            text(
                "SELECT fecha, km FROM mantenimientos "
                " WHERE vehiculo_id = :vehiculo_id AND tipo_id = :tipo_id "
                " ORDER BY fecha DESC, id DESC LIMIT 1"
            ),
            {"vehiculo_id": vehiculo["id"], "tipo_id": tipo["id"]},
        ).mappings().first()

        calculo = calcular_aviso(
            ultimo["fecha"] if ultimo else None, ultimo["km"] if ultimo else None,
            vehiculo["km_actuales"], km, meses, vehiculo["km_anuales"],
        )
        avisos.append({"tipo_codigo": tipo["codigo"], "tipo_nombre": tipo["nombre"],
                       "intervalo_km": km, "intervalo_meses": meses,
                       "origen_intervalo": origen, **calculo})
    return avisos


@router.get("/vehiculos/{vehiculo_id}/avisos", response_model=list[AvisoSalida])
def avisos_de_un_vehiculo(vehiculo_id: int, usuario: dict = Depends(usuario_actual)):
    with engine.connect() as conexion:
        vehiculo = obtener_vehiculo(conexion, vehiculo_id, usuario["id"])
        return avisos_vehiculo(conexion, vehiculo)


@router.put("/vehiculos/{vehiculo_id}/intervalos/{tipo_codigo}", response_model=list[AvisoSalida])
def guardar_intervalo(vehiculo_id: int, tipo_codigo: str, datos: IntervaloEntrada,
                      usuario: dict = Depends(usuario_actual)):
    """Guarda el intervalo propio. Si llegan los dos valores vacíos, se borra."""
    with engine.begin() as conexion:
        vehiculo = obtener_vehiculo(conexion, vehiculo_id, usuario["id"])
        tipo = conexion.execute(
            text("SELECT id FROM tipos_mantenimiento WHERE codigo = :codigo AND codigo <> 'ITV'"),
            {"codigo": tipo_codigo.upper()},
        ).mappings().first()
        if tipo is None:
            raise HTTPException(status_code=400, detail="Ese mantenimiento no admite intervalo propio")

        claves = {"vehiculo_id": vehiculo_id, "tipo_id": tipo["id"]}
        conexion.execute(
            text("DELETE FROM intervalos_vehiculo WHERE vehiculo_id = :vehiculo_id AND tipo_id = :tipo_id"),
            claves,
        )
        if datos.intervalo_km is not None or datos.intervalo_meses is not None:
            conexion.execute(
                text("INSERT INTO intervalos_vehiculo (vehiculo_id, tipo_id, intervalo_km, intervalo_meses) "
                     "VALUES (:vehiculo_id, :tipo_id, :intervalo_km, :intervalo_meses)"),
                {**claves, "intervalo_km": datos.intervalo_km, "intervalo_meses": datos.intervalo_meses},
            )
        return avisos_vehiculo(conexion, vehiculo)


@router.get("/avisos", response_model=list[AvisoGaraje])
def avisos_del_garaje(usuario: dict = Depends(usuario_actual)):
    """Lo que está vencido o a punto de vencer en todos los vehículos del usuario."""
    pendientes = []
    with engine.connect() as conexion:
        filas = conexion.execute(
            text(SELECT_VEHICULO + " ORDER BY v.id"), {"usuario_id": usuario["id"]}
        ).mappings().all()
        for fila in filas:
            vehiculo = armar_vehiculo(fila)
            base = {"vehiculo_id": vehiculo["id"], "alias": vehiculo["alias"]}

            itv = vehiculo["itv"]
            if itv["estado"] in ("proxima", "caducada"):
                estado = "vencido" if itv["estado"] == "caducada" else "proximo"
                pendientes.append({**base, "nombre": "ITV", "estado": estado,
                                   "fecha_limite": itv["proxima_itv"], "km_restantes": None})

            for aviso in avisos_vehiculo(conexion, vehiculo):
                if aviso["estado"] in ("proximo", "vencido"):
                    pendientes.append({**base, "nombre": aviso["tipo_nombre"], "estado": aviso["estado"],
                                       "fecha_limite": aviso["fecha_limite"],
                                       "km_restantes": aviso["km_restantes"]})
    # Primero lo vencido
    pendientes.sort(key=lambda p: p["estado"] != "vencido")
    return pendientes
