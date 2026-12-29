"""Pruebas de las reglas de gamificación.
Ejecutar desde la carpeta backend:  python -m tests.test_gamificacion
"""
from datetime import date

from app.servicios.gamificacion import (calcular_nivel, calcular_puntos_inspeccion,
                                        calcular_racha, contar_resueltos, logros_a_conceder)


# ------------------------------------------------------------ racha
def test_racha_de_tres_meses():
    r = calcular_racha({(2026, 12), (2026, 11), (2026, 10)}, date(2026, 12, 21))
    assert r == {"racha_meses": 3, "en_riesgo": False}


def test_racha_sigue_viva_si_el_mes_actual_aun_no_tiene_inspeccion():
    r = calcular_racha({(2026, 11), (2026, 10)}, date(2026, 12, 5))
    assert r == {"racha_meses": 2, "en_riesgo": True}


def test_racha_se_rompe_con_un_hueco():
    assert calcular_racha({(2026, 12), (2026, 10)}, date(2026, 12, 21))["racha_meses"] == 1


def test_racha_cruza_el_cambio_de_anio():
    r = calcular_racha({(2027, 1), (2026, 12), (2026, 11)}, date(2027, 1, 15))
    assert r["racha_meses"] == 3


def test_racha_cero_si_el_ultimo_mes_es_antiguo_o_no_hay_datos():
    assert calcular_racha({(2026, 10)}, date(2026, 12, 21))["racha_meses"] == 0
    assert calcular_racha(set(), date(2026, 12, 21))["racha_meses"] == 0


# ------------------------------------------------------------ puntos
def test_primera_inspeccion_coche_completa():
    p = calcular_puntos_inspeccion(19, 19, 0, True, True, 1)
    assert (p["base"], p["completitud"], p["resueltos"], p["racha"], p["total"]) == (10, 10, 0, 5, 25)


def test_segundo_y_tercer_mes_del_ejemplo():
    mes2 = calcular_puntos_inspeccion(19, 19, 1, True, True, 2)
    assert mes2["total"] == 35        # 10 + 10 + 5 (resuelto) + 10 (racha 2)
    mes3 = calcular_puntos_inspeccion(19, 19, 0, True, True, 3)
    assert mes3["total"] == 35        # 10 + 10 + 15 (racha 3)


def test_ejemplo_acumulado_y_nivel():
    total = 25 + 20            # mes 1 + logro Primer chequeo
    assert total == 45 and calcular_nivel(total)["nivel"] == 1
    total += 35                # mes 2
    assert total == 80
    total += 35 + 50           # mes 3 + logro Constante
    assert total == 165
    assert calcular_nivel(total) == {"nivel": 2, "puntos_para_siguiente": 35}


def test_tope_de_problemas_resueltos():
    assert calcular_puntos_inspeccion(19, 19, 5, True, False, 1)["resueltos"] == 15


def test_tope_del_bonus_de_racha():
    assert calcular_puntos_inspeccion(19, 19, 0, True, True, 9)["racha"] == 30


def test_bonus_de_racha_solo_en_la_primera_del_mes():
    assert calcular_puntos_inspeccion(19, 19, 0, True, False, 4)["racha"] == 0


def test_segunda_inspeccion_del_dia_no_puntua():
    p = calcular_puntos_inspeccion(19, 19, 2, False, False, 3)
    assert p["total"] == 0 and p["motivo"]


def test_completitud_redondea_en_el_medio_hacia_arriba():
    assert calcular_puntos_inspeccion(19, 20, 0, True, False, 0)["completitud"] == 10  # 9,5 -> 10
    assert calcular_puntos_inspeccion(18, 19, 0, True, False, 0)["completitud"] == 9   # 9,47
    assert calcular_puntos_inspeccion(12, 19, 0, True, False, 0)["completitud"] == 6   # 6,31
    assert calcular_puntos_inspeccion(1, 2, 0, True, False, 0)["completitud"] == 5


def test_no_se_premia_el_ok_por_si_mismo():
    """Principio de diseño: los puntos no dependen de si los resultados son ok o fallo.
    Se garantiza por construcción: la función de puntos no recibe ningún estado,
    solo cuántos puntos se respondieron y cuántos problemas se resolvieron."""
    import inspect
    parametros = set(inspect.signature(calcular_puntos_inspeccion).parameters)
    assert parametros == {"respondidos", "total_puntos", "resueltos",
                          "primera_del_dia", "primera_del_mes", "racha_meses"}


def test_contar_resueltos():
    anteriores = {1: "fallo", 2: "atencion", 3: "ok", 4: "fallo"}
    actuales = {1: "ok", 2: "ok", 3: "ok", 4: "fallo", 5: "ok"}
    assert contar_resueltos(anteriores, actuales) == 2


# ------------------------------------------------------------ nivel
def test_nivel():
    assert calcular_nivel(0) == {"nivel": 1, "puntos_para_siguiente": 100}
    assert calcular_nivel(99)["nivel"] == 1
    assert calcular_nivel(100) == {"nivel": 2, "puntos_para_siguiente": 100}


# ------------------------------------------------------------ logros
def test_logros_primera_inspeccion():
    assert logros_a_conceder(set(), 1, 1, ["ok", "atencion"], 1) == ["PRIMER_CHEQUEO"]


def test_logro_presion_perfecta_necesita_al_menos_dos_ruedas_y_todas_ok():
    assert "PRESION_PERFECTA" in logros_a_conceder(set(), 1, 5, ["ok", "ok"], 1)
    assert "PRESION_PERFECTA" not in logros_a_conceder(set(), 1, 5, ["ok"], 1)
    assert "PRESION_PERFECTA" not in logros_a_conceder(set(), 1, 5, ["ok", "atencion"], 1)
    assert "PRESION_PERFECTA" not in logros_a_conceder(set(), 1, 5, [], 1)


def test_logro_constante_con_racha_de_tres():
    assert "RACHA_3_MESES" in logros_a_conceder({"PRIMER_CHEQUEO"}, 3, 3, [], 1)
    assert "RACHA_3_MESES" not in logros_a_conceder({"PRIMER_CHEQUEO"}, 2, 3, [], 1)


def test_logro_garaje_doble_y_no_se_repiten():
    assert logros_a_conceder(set(), 0, 0, [], 2) == ["GARAJE_DOBLE"]
    assert logros_a_conceder({"GARAJE_DOBLE"}, 0, 0, [], 3) == []


if __name__ == "__main__":
    pruebas = [f for nombre, f in sorted(globals().items()) if nombre.startswith("test_")]
    for prueba in pruebas:
        prueba()
        print("OK  ", prueba.__name__)
    print(f"\n{len(pruebas)} pruebas pasadas")
