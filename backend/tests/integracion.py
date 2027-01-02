"""Prueba de integración: recorre la API completa contra un servidor en marcha.

Uso, desde la carpeta backend y con Docker levantado:
    python -m tests.integracion                          (usa http://localhost:8000)
    python -m tests.integracion http://localhost:8080    (stack de producción)

Solo usa la librería estándar. En cada ejecución crea usuarios de prueba nuevos.
"""
import json
import sys
import time
import urllib.error
import urllib.request

BASE = "http://localhost:8000"


def peticion(metodo, ruta, cuerpo=None, token=None):
    """Devuelve (codigo_http, datos)."""
    cabeceras = {"Content-Type": "application/json"}
    if token:
        cabeceras["Authorization"] = f"Bearer {token}"
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    solicitud = urllib.request.Request(BASE + ruta, data=datos, headers=cabeceras, method=metodo)
    try:
        with urllib.request.urlopen(solicitud, timeout=90) as respuesta:
            contenido = respuesta.read()
            return respuesta.status, json.loads(contenido) if contenido else None
    except urllib.error.HTTPError as error:
        contenido = error.read()
        try:
            return error.code, json.loads(contenido)
        except ValueError:
            return error.code, None


def comprobar(nombre, condicion, detalle=None):
    if not condicion:
        print("FALLO", nombre, "->", detalle)
        sys.exit(1)
    print("OK   ", nombre)


def crear_usuario(email):
    codigo, datos = peticion("POST", "/api/auth/registro",
                             {"nombre": "Prueba", "email": email, "password": "clave-segura-1"})
    comprobar("Registro de usuario", codigo == 201, datos)
    codigo, datos = peticion("POST", "/api/auth/login", {"email": email, "password": "clave-segura-1"})
    comprobar("Login", codigo == 200, datos)
    return datos["access_token"]


def respuestas_wizard(puntos, presion=None):
    """Responde todo "ok"; en las ruedas usa la presión indicada (o la recomendada)."""
    lista = []
    for p in puntos:
        if p["tipo_respuesta"] == "presion":
            lista.append({"punto_id": p["id"], "presion_bar": presion or p["presion_recomendada_bar"]})
        else:
            lista.append({"punto_id": p["id"], "estado": "ok"})
    return lista


def main():
    marca = int(time.time() * 1000)
    email = f"prueba{marca}@example.com"

    # ---------------- básico y autenticación
    codigo, datos = peticion("GET", "/api/health")
    comprobar("La API conecta con la base de datos", codigo == 200, datos)
    codigo, datos = peticion("GET", "/api/parametros")
    comprobar("Los 6 parámetros de cálculo están cargados", codigo == 200 and len(datos) == 6, datos)

    token = crear_usuario(email)
    codigo, datos = peticion("POST", "/api/auth/registro",
                             {"nombre": "Prueba", "email": email, "password": "clave-segura-1"})
    comprobar("No se puede repetir el email", codigo == 409, datos)
    codigo, datos = peticion("POST", "/api/auth/login", {"email": email, "password": "otra-distinta-9"})
    comprobar("Contraseña incorrecta: 401", codigo == 401, datos)
    codigo, datos = peticion("GET", "/api/auth/yo", token=token)
    comprobar("El token identifica al usuario", codigo == 200 and datos["email"] == email, datos)
    codigo, datos = peticion("GET", "/api/vehiculos")
    comprobar("Sin token no hay garaje: 401", codigo == 401, datos)

    # ---------------- garaje e ITV
    coche = {"alias": "Coche de prueba", "tipo": "coche", "marca": "Marca", "modelo": "Modelo",
             "matricula": None, "fecha_matriculacion": "2015-06-15", "combustible": "gasolina",
             "consumo_medio_l100": 6.0, "km_anuales": 10000, "km_actuales": 90000,
             "presion_delantera_bar": 2.2, "presion_trasera_bar": 2.2}
    codigo, datos = peticion("POST", "/api/vehiculos", coche, token)
    comprobar("Crear coche", codigo == 201 and datos["itv"]["estado"] == "sin_datos", datos)
    ruta_coche = f"/api/vehiculos/{datos['id']}"

    codigo, datos = peticion("GET", "/api/tipos-mantenimiento")
    comprobar("Catálogo de mantenimientos", codigo == 200 and len(datos) == 5, datos)
    codigo, itv = peticion("POST", ruta_coche + "/mantenimientos",
                           {"tipo_codigo": "ITV", "fecha": "2025-06-20", "km": 85000,
                            "coste": 45.5, "notas": None}, token)
    comprobar("Registrar ITV", codigo == 201, itv)
    codigo, datos = peticion("GET", ruta_coche, token=token)
    comprobar("Con más de 10 años la ITV es anual y está caducada",
              datos["itv"]["estado"] == "caducada" and datos["itv"]["proxima_itv"] == "2026-06-20", datos)
    codigo, datos = peticion("GET", ruta_coche + "/mantenimientos", token=token)
    comprobar("Listar mantenimientos", codigo == 200 and datos[0]["coste"] == 45.5, datos)

    # ---------------- avisos de mantenimiento (intervalos de prueba, no recomendaciones)
    codigo, datos = peticion("GET", ruta_coche + "/avisos", token=token)
    comprobar("Sin intervalos definidos no se inventa ningún aviso",
              codigo == 200 and [a["estado"] for a in datos] == ["sin_intervalo"] * 3, datos)
    intervalo = {"intervalo_km": 15000, "intervalo_meses": 12}
    codigo, datos = peticion("PUT", ruta_coche + "/intervalos/ACEITE", intervalo, token)
    comprobar("Guardar intervalo propio", codigo == 200 and datos[0]["estado"] == "sin_datos", datos)
    codigo, datos = peticion("POST", ruta_coche + "/mantenimientos",
                             {"tipo_codigo": "ACEITE", "fecha": "2020-01-01", "km": 80000,
                              "coste": None, "notas": None}, token)
    comprobar("Registrar cambio de aceite", codigo == 201, datos)
    codigo, datos = peticion("GET", ruta_coche + "/avisos", token=token)
    comprobar("Aceite vencido por tiempo",
              datos[0]["estado"] == "vencido" and datos[0]["km_restantes"] == 5000, datos)
    codigo, datos = peticion("GET", "/api/avisos", token=token)
    comprobar("El garaje avisa de ITV y aceite vencidos",
              codigo == 200 and [(a["nombre"], a["estado"]) for a in datos][:2]
              == [("ITV", "vencido"), ("Cambio de aceite y filtro de aceite", "vencido")], datos)

    # ---------------- chequeo, consumo y puntos
    codigo, puntos = peticion("GET", ruta_coche + "/wizard", token=token)
    comprobar("El wizard de coche tiene 18 puntos", codigo == 200 and len(puntos) == 18, puntos)
    comprobar("Las tildes llegan bien desde la base de datos",
              puntos[0]["nombre"] == "Presión neumático delantero izquierdo", puntos[0]["nombre"])

    codigo, datos = peticion("POST", ruta_coche + "/estimacion", {"delanteras": [1.8, 1.8], "traseras": [1.8, 1.8]}, token)
    comprobar("Estimación en vivo", codigo == 200 and datos["extra_consumo_pct"] == 1.16, datos)
    chequeo = {"km": 90100, "notas": None, "resultados": respuestas_wizard(puntos, presion=1.8)}
    codigo, datos = peticion("POST", ruta_coche + "/inspecciones", chequeo, token)
    comprobar("Guardar chequeo", codigo == 201 and datos["resultado_global"] == "atencion", datos)
    impacto = datos["impacto"]
    comprobar("Impacto: 1,16 %, 6,96 litros y 16,5 kg de CO2",
              (impacto["extra_consumo_pct"], impacto["extra_litros_anuales"],
               impacto["co2_extra_kg_anuales"]) == (1.16, 6.96, 16.5), impacto)
    comprobar("Primer chequeo: 25 puntos y su logro",
              datos["desglose_puntos"]["total"] == 25
              and [x["codigo"] for x in datos["logros_nuevos"]] == ["PRIMER_CHEQUEO"], datos)
    primera_id = datos["id"]

    codigo, datos = peticion("POST", ruta_coche + "/inspecciones", chequeo, token)
    comprobar("El segundo chequeo del día no puntúa",
              codigo == 201 and datos["desglose_puntos"]["total"] == 0, datos)
    codigo, datos = peticion("POST", ruta_coche + "/inspecciones", {**chequeo, "km": 100}, token)
    comprobar("Los km no pueden bajar: 400", codigo == 400, datos)
    repetido = {**chequeo, "resultados": chequeo["resultados"][:1] * 2}
    codigo, datos = peticion("POST", ruta_coche + "/inspecciones", repetido, token)
    comprobar("Puntos repetidos: 400", codigo == 400, datos)
    codigo, datos = peticion("GET", ruta_coche + "/inspecciones", token=token)
    comprobar("Historial con los 2 chequeos guardados", codigo == 200 and len(datos) == 2, datos)
    codigo, datos = peticion("GET", f"{ruta_coche}/inspecciones/{primera_id}", token=token)
    comprobar("Detalle de un chequeo", codigo == 200 and datos["puntos_ganados"] == 25, datos)

    # ---------------- moto y logros
    moto = {**coche, "alias": "Moto de prueba", "tipo": "moto", "fecha_matriculacion": "2024-01-01",
            "consumo_medio_l100": 4.0, "km_anuales": 5000, "km_actuales": 1000,
            "presion_delantera_bar": 2.0}
    codigo, datos = peticion("POST", "/api/vehiculos", moto, token)
    comprobar("Segundo vehículo: logro Garaje doble",
              codigo == 201 and [x["codigo"] for x in datos["logros_nuevos"]] == ["GARAJE_DOBLE"], datos)
    ruta_moto = f"/api/vehiculos/{datos['id']}"
    codigo, puntos_moto = peticion("GET", ruta_moto + "/wizard", token=token)
    comprobar("El wizard de moto tiene 15 puntos", len(puntos_moto) == 15, puntos_moto)
    codigo, datos = peticion("POST", ruta_moto + "/inspecciones",
                             {"km": 1000, "notas": None, "resultados": respuestas_wizard(puntos_moto)}, token)
    comprobar("Chequeo de moto: sin cálculo de CO2, 20 puntos y Presión perfecta",
              codigo == 201 and datos["impacto"]["aplica"] is False
              and datos["desglose_puntos"]["total"] == 20
              and [x["codigo"] for x in datos["logros_nuevos"]] == ["PRESION_PERFECTA"], datos)

    codigo, datos = peticion("GET", "/api/gamificacion/resumen", token=token)
    comprobar("Resumen: 90 puntos y racha de 1 mes",
              codigo == 200 and datos["puntos_totales"] == 90 and datos["racha_meses"] == 1, datos)

    # ---------------- sostenibilidad
    codigo, datos = peticion("GET", "/api/estadisticas", token=token)
    comprobar("Estadísticas: responde", codigo == 200, datos)
    del_coche = datos["vehiculos"][0]
    comprobar("1.422 kg de CO2 al año, 16,5 de más y 2 chequeos en la evolución",
              (del_coche["co2_anual_kg"], del_coche["co2_extra_anual_kg"], len(del_coche["evolucion"]))
              == (1422.0, 16.5, 2), del_coche)
    comprobar("Recomienda inflar las ruedas (F1) y conducir con suavidad (F4)",
              {"F1", "F4"} <= {r["fuente"] for r in datos["recomendaciones"]}, datos["recomendaciones"])

    # ---------------- aislamiento entre usuarios, edición y borrado
    otro = crear_usuario(f"otro{marca}@example.com")
    codigo, datos = peticion("GET", ruta_coche, token=otro)
    comprobar("Otro usuario no ve mi coche: 404", codigo == 404, datos)
    codigo, datos = peticion("PUT", ruta_coche + "/intervalos/ACEITE", intervalo, otro)
    comprobar("Otro usuario no puede cambiar mis intervalos: 404", codigo == 404, datos)
    codigo, datos = peticion("PUT", ruta_coche, {**coche, "alias": "Nuevo nombre", "km_actuales": 90100}, token)
    comprobar("Editar vehículo", codigo == 200 and datos["alias"] == "Nuevo nombre", datos)
    codigo, datos = peticion("DELETE", f"{ruta_coche}/mantenimientos/{itv['id']}", token=token)
    comprobar("Borrar mantenimiento", codigo == 204, datos)
    codigo, datos = peticion("DELETE", ruta_coche, token=token)
    comprobar("Borrar vehículo", codigo == 204, datos)
    codigo, datos = peticion("GET", ruta_coche, token=token)
    comprobar("El vehículo borrado ya no existe", codigo == 404, datos)

    print("\nTodo correcto")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        BASE = sys.argv[1].rstrip("/")
    main()
