"""Acceso a datos de la gamificación.

Las reglas (puntos, racha, nivel, logros) están en servicios/gamificacion.py.
Aquí solo se consulta y se guarda en la base de datos.
Los puntos totales y la racha NO se guardan: se calculan a partir de las inspecciones.
"""
from datetime import date

from sqlalchemy import text

from app.servicios import gamificacion as reglas


def _meses_con_inspeccion(conexion, usuario_id: int) -> set[tuple[int, int]]:
    filas = conexion.execute(
        text(
            "SELECT DISTINCT YEAR(i.fecha), MONTH(i.fecha) "
            "  FROM inspecciones i "
            "  JOIN vehiculos v ON v.id = i.vehiculo_id "
            " WHERE v.usuario_id = :usuario_id"
        ),
        {"usuario_id": usuario_id},
    ).all()
    return {(int(anio), int(mes)) for anio, mes in filas}


def _logros_obtenidos(conexion, usuario_id: int) -> set[str]:
    filas = conexion.execute(
        text(
            "SELECT l.codigo FROM usuarios_logros ul "
            "  JOIN logros l ON l.id = ul.logro_id "
            " WHERE ul.usuario_id = :usuario_id"
        ),
        {"usuario_id": usuario_id},
    ).all()
    return {fila[0] for fila in filas}


def _contar(conexion, consulta: str, parametros: dict) -> int:
    return int(conexion.execute(text(consulta), parametros).scalar_one() or 0)


def conceder_logros(conexion, usuario_id: int, codigos: list[str]) -> list[dict]:
    """Guarda los logros nuevos del usuario y devuelve sus datos para mostrarlos."""
    nuevos = []
    for codigo in codigos:
        logro = conexion.execute(
            text("SELECT id, codigo, nombre, descripcion, puntos_bonus FROM logros WHERE codigo = :codigo"),
            {"codigo": codigo},
        ).mappings().first()
        if logro is None:
            continue
        conexion.execute(
            text("INSERT INTO usuarios_logros (usuario_id, logro_id) VALUES (:usuario_id, :logro_id)"),
            {"usuario_id": usuario_id, "logro_id": logro["id"]},
        )
        nuevos.append({"codigo": logro["codigo"], "nombre": logro["nombre"],
                       "descripcion": logro["descripcion"], "puntos_bonus": logro["puntos_bonus"]})
    return nuevos


def procesar_inspeccion(conexion, usuario_id: int, vehiculo_id: int, inspeccion_id: int,
                        respuestas: dict[int, str], total_puntos: int,
                        estados_presion: list[str]) -> dict:
    """Calcula y guarda los puntos de una inspección recién insertada y concede logros.

    Debe llamarse dentro de la misma transacción que insertó la inspección.
    respuestas: {id_del_punto: estado} de esta inspección.
    """
    # Usamos la fecha de la propia inspección (no la del servidor Python) para que todo cuadre
    fecha = conexion.execute(
        text("SELECT fecha FROM inspecciones WHERE id = :id"), {"id": inspeccion_id}
    ).scalar_one()
    dia = fecha.date()

    # ¿Este vehículo ya puntuó hoy en otra inspección?
    ya_puntuo_hoy = _contar(
        conexion,
        "SELECT COUNT(*) FROM inspecciones "
        " WHERE vehiculo_id = :vehiculo_id AND DATE(fecha) = :dia "
        "   AND puntos_ganados > 0 AND id <> :id",
        {"vehiculo_id": vehiculo_id, "dia": dia, "id": inspeccion_id},
    ) > 0

    # ¿Ya hubo otra inspección puntuable este mes (en cualquier vehículo del usuario)?
    ya_puntuo_este_mes = _contar(
        conexion,
        "SELECT COUNT(*) FROM inspecciones i "
        "  JOIN vehiculos v ON v.id = i.vehiculo_id "
        " WHERE v.usuario_id = :usuario_id AND YEAR(i.fecha) = :anio AND MONTH(i.fecha) = :mes "
        "   AND i.puntos_ganados > 0 AND i.id <> :id",
        {"usuario_id": usuario_id, "anio": dia.year, "mes": dia.month, "id": inspeccion_id},
    ) > 0

    # Resultados de la inspección anterior del mismo vehículo (para los "problemas resueltos")
    anterior_id = conexion.execute(
        text("SELECT MAX(id) FROM inspecciones WHERE vehiculo_id = :vehiculo_id AND id < :id"),
        {"vehiculo_id": vehiculo_id, "id": inspeccion_id},
    ).scalar_one()
    anteriores = {}
    if anterior_id is not None:
        filas = conexion.execute(
            text("SELECT punto_id, estado FROM resultados_inspeccion WHERE inspeccion_id = :id"),
            {"id": anterior_id},
        ).all()
        anteriores = {punto_id: estado for punto_id, estado in filas}

    resueltos = reglas.contar_resueltos(anteriores, respuestas)
    racha = reglas.calcular_racha(_meses_con_inspeccion(conexion, usuario_id), dia)["racha_meses"]

    desglose = reglas.calcular_puntos_inspeccion(
        respondidos=len(respuestas), total_puntos=total_puntos, resueltos=resueltos,
        primera_del_dia=not ya_puntuo_hoy, primera_del_mes=not ya_puntuo_este_mes,
        racha_meses=racha,
    )
    conexion.execute(
        text("UPDATE inspecciones SET puntos_ganados = :puntos WHERE id = :id"),
        {"puntos": desglose["total"], "id": inspeccion_id},
    )

    codigos = reglas.logros_a_conceder(
        ya_obtenidos=_logros_obtenidos(conexion, usuario_id),
        racha_meses=racha,
        num_inspecciones=_contar(
            conexion,
            "SELECT COUNT(*) FROM inspecciones i JOIN vehiculos v ON v.id = i.vehiculo_id "
            " WHERE v.usuario_id = :usuario_id",
            {"usuario_id": usuario_id}),
        estados_presion=estados_presion,
        num_vehiculos=_contar(conexion, "SELECT COUNT(*) FROM vehiculos WHERE usuario_id = :usuario_id",
                              {"usuario_id": usuario_id}),
    )
    return {"desglose": desglose, "logros_nuevos": conceder_logros(conexion, usuario_id, codigos)}


def evaluar_garaje(conexion, usuario_id: int) -> list[dict]:
    """Se llama al crear un vehículo: puede conceder el logro Garaje doble."""
    codigos = reglas.logros_a_conceder(
        ya_obtenidos=_logros_obtenidos(conexion, usuario_id),
        racha_meses=0, num_inspecciones=0, estados_presion=[],
        num_vehiculos=_contar(conexion, "SELECT COUNT(*) FROM vehiculos WHERE usuario_id = :usuario_id",
                              {"usuario_id": usuario_id}),
    )
    return conceder_logros(conexion, usuario_id, codigos)


def resumen_usuario(conexion, usuario_id: int, hoy: date) -> dict:
    puntos_inspecciones = _contar(
        conexion,
        "SELECT COALESCE(SUM(i.puntos_ganados), 0) FROM inspecciones i "
        "  JOIN vehiculos v ON v.id = i.vehiculo_id WHERE v.usuario_id = :usuario_id",
        {"usuario_id": usuario_id})
    puntos_logros = _contar(
        conexion,
        "SELECT COALESCE(SUM(l.puntos_bonus), 0) FROM usuarios_logros ul "
        "  JOIN logros l ON l.id = ul.logro_id WHERE ul.usuario_id = :usuario_id",
        {"usuario_id": usuario_id})
    total = puntos_inspecciones + puntos_logros

    racha = reglas.calcular_racha(_meses_con_inspeccion(conexion, usuario_id), hoy)
    nivel = reglas.calcular_nivel(total)

    logros = conexion.execute(
        text(
            "SELECT l.codigo, l.nombre, l.descripcion, l.puntos_bonus, ul.fecha_obtenido "
            "  FROM logros l "
            "  LEFT JOIN usuarios_logros ul ON ul.logro_id = l.id AND ul.usuario_id = :usuario_id "
            " ORDER BY l.id"
        ),
        {"usuario_id": usuario_id},
    ).mappings().all()

    return {
        "puntos_totales": total,
        "puntos_inspecciones": puntos_inspecciones,
        "puntos_logros": puntos_logros,
        "nivel": nivel["nivel"],
        "puntos_para_siguiente_nivel": nivel["puntos_para_siguiente"],
        "racha_meses": racha["racha_meses"],
        "racha_en_riesgo": racha["en_riesgo"],
        "logros": [{**dict(logro), "obtenido": logro["fecha_obtenido"] is not None}
                   for logro in logros],
    }
