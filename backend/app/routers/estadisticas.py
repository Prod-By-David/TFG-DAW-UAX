"""Panel de sostenibilidad: CO2 estimado, evolución y recomendaciones."""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import text

from app.database import engine
from app.routers.avisos import avisos_vehiculo
from app.routers.vehiculos import SELECT_VEHICULO, armar_vehiculo
from app.schemas import Estadisticas
from app.seguridad import usuario_actual
from app.servicios.consumo import calcular_impacto
from app.servicios.estadisticas import CONSEJO_CONDUCCION, co2_anual_kg, recomendar_vehiculo
from app.servicios.parametros import cargar_parametros

router = APIRouter(prefix="/api", tags=["Estadísticas"])


def _evolucion(conexion, vehiculo: dict, params: dict) -> list[dict]:
    """Consumo extra estimado en cada chequeo que midió presiones, del más antiguo al más nuevo."""
    filas = conexion.execute(
        text(
            "SELECT i.id, i.fecha, p.eje, r.presion_bar "
            "  FROM inspecciones i "
            "  JOIN resultados_inspeccion r ON r.inspeccion_id = i.id "
            "  JOIN puntos_inspeccion p ON p.id = r.punto_id "
            " WHERE i.vehiculo_id = :vehiculo_id AND r.presion_bar IS NOT NULL "
            " ORDER BY i.fecha, i.id"
        ),
        {"vehiculo_id": vehiculo["id"]},
    ).mappings().all()

    chequeos = {}  # id del chequeo -> {fecha, presiones}
    for fila in filas:
        chequeo = chequeos.setdefault(fila["id"], {"fecha": fila["fecha"], "presiones": []})
        eje = "delantera" if fila["eje"] == "delantero" else "trasera"
        recomendada = vehiculo[f"presion_{eje}_bar"]
        if recomendada is not None:
            chequeo["presiones"].append((recomendada, float(fila["presion_bar"])))

    puntos = []
    for chequeo in chequeos.values():
        impacto = calcular_impacto(vehiculo["tipo"], vehiculo["combustible"],
                                   vehiculo["consumo_medio_l100"], vehiculo["km_anuales"],
                                   chequeo["presiones"], params)
        if impacto["aplica"]:
            puntos.append({"fecha": chequeo["fecha"],
                           "extra_consumo_pct": impacto["extra_consumo_pct"],
                           "co2_extra_kg_anuales": impacto["co2_extra_kg_anuales"]})
    return puntos


@router.get("/estadisticas", response_model=Estadisticas)
def estadisticas(usuario: dict = Depends(usuario_actual)):
    vehiculos, recomendaciones = [], []
    with engine.connect() as conexion:
        params = cargar_parametros(conexion)
        filas = conexion.execute(
            text(SELECT_VEHICULO + " ORDER BY v.id"), {"usuario_id": usuario["id"]}
        ).mappings().all()

        for fila in filas:
            vehiculo = armar_vehiculo(fila)
            evolucion = _evolucion(conexion, vehiculo, params)
            ultimo = evolucion[-1] if evolucion else None

            fecha_ultimo = conexion.execute(
                text("SELECT MAX(fecha) FROM inspecciones WHERE vehiculo_id = :id"),
                {"id": vehiculo["id"]},
            ).scalar_one()
            fallos = conexion.execute(
                text(
                    "SELECT p.nombre FROM resultados_inspeccion r "
                    "  JOIN puntos_inspeccion p ON p.id = r.punto_id "
                    " WHERE r.estado = 'fallo' AND r.inspeccion_id = "
                    "       (SELECT MAX(id) FROM inspecciones WHERE vehiculo_id = :id) "
                    " ORDER BY p.orden"
                ),
                {"id": vehiculo["id"]},
            ).all()
            filtro_vencido = any(
                a["tipo_codigo"] == "FILTRO_AIRE" and a["estado"] == "vencido"
                for a in avisos_vehiculo(conexion, vehiculo)
            )

            co2_anual = co2_anual_kg(vehiculo["consumo_medio_l100"], vehiculo["km_anuales"],
                                     params[f"co2_kg_litro_{vehiculo['combustible']}"])
            vehiculos.append({
                "vehiculo_id": vehiculo["id"], "alias": vehiculo["alias"], "tipo": vehiculo["tipo"],
                "co2_anual_kg": co2_anual,
                "co2_extra_anual_kg": ultimo["co2_extra_kg_anuales"] if ultimo else None,
                "evolucion": evolucion,
            })
            for r in recomendar_vehiculo(
                tipo=vehiculo["tipo"],
                dias_sin_chequeo=(date.today() - fecha_ultimo.date()).days if fecha_ultimo else None,
                fallos=[f[0] for f in fallos],
                extra_consumo_pct=ultimo["extra_consumo_pct"] if ultimo else None,
                filtro_vencido=filtro_vencido,
                faltan_datos=co2_anual is None,
            ):
                recomendaciones.append({"vehiculo_id": vehiculo["id"], "alias": vehiculo["alias"], **r})

    recomendaciones.append({"vehiculo_id": None, "alias": None, **CONSEJO_CONDUCCION})
    total = sum(v["co2_extra_anual_kg"] or 0 for v in vehiculos)
    return {"total_co2_extra_anual_kg": round(total, 2), "vehiculos": vehiculos,
            "recomendaciones": recomendaciones}
