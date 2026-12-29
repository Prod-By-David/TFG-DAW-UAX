"""Pruebas de la regla de la ITV.

Se pueden ejecutar sin instalar nada, desde la carpeta backend:
    python -m tests.test_itv
(o con pytest, si lo tienes instalado)
"""
from datetime import date

from app.servicios.itv import anios_cumplidos, calcular_itv, sumar_anios

HOY = date(2026, 12, 21)


def test_sumar_anios_29_febrero():
    assert sumar_anios(date(2020, 2, 29), 1) == date(2021, 2, 28)
    assert sumar_anios(date(2020, 2, 29), 4) == date(2024, 2, 29)


def test_anios_cumplidos():
    assert anios_cumplidos(date(2016, 3, 10), date(2026, 3, 9)) == 9
    assert anios_cumplidos(date(2016, 3, 10), date(2026, 3, 10)) == 10


def test_coche_nuevo_sin_itv_toca_primera_a_los_4_anios():
    r = calcular_itv("coche", date(2023, 5, 10), None, HOY)
    assert r["proxima_itv"] == date(2027, 5, 10)
    assert r["dias_restantes"] == 140
    assert r["estado"] == "al_dia"


def test_vehiculo_con_mas_de_4_anios_sin_itv_registrada_es_sin_datos():
    r = calcular_itv("coche", date(2020, 3, 1), None, HOY)
    assert r["estado"] == "sin_datos"
    assert r["proxima_itv"] is None


def test_primera_itv_justo_hoy_es_proxima_con_0_dias():
    r = calcular_itv("coche", date(2022, 12, 21), None, HOY)
    assert r["dias_restantes"] == 0
    assert r["estado"] == "proxima"


def test_coche_menos_de_10_anios_es_bienal():
    r = calcular_itv("coche", date(2018, 1, 10), date(2025, 2, 1), HOY)
    assert r["proxima_itv"] == date(2027, 2, 1)
    assert r["estado"] == "al_dia"


def test_coche_a_partir_de_10_anios_es_anual_y_puede_estar_caducada():
    r = calcular_itv("coche", date(2015, 6, 15), date(2025, 6, 20), HOY)
    assert r["proxima_itv"] == date(2026, 6, 20)
    assert r["estado"] == "caducada"
    assert r["dias_restantes"] < 0


def test_limite_de_los_10_anios():
    # Un día antes de cumplir 10 años -> todavía bienal
    r = calcular_itv("coche", date(2016, 3, 10), date(2026, 3, 9), HOY)
    assert r["proxima_itv"] == date(2028, 3, 9)
    # El día que cumple 10 años -> anual
    r = calcular_itv("coche", date(2016, 3, 10), date(2026, 3, 10), HOY)
    assert r["proxima_itv"] == date(2027, 3, 10)


def test_moto_siempre_bienal():
    r = calcular_itv("moto", date(2010, 1, 1), date(2026, 12, 1), HOY)
    assert r["proxima_itv"] == date(2028, 12, 1)


def test_aviso_cuando_quedan_30_dias_o_menos():
    r = calcular_itv("coche", date(2018, 1, 10), date(2025, 1, 15), HOY)
    assert r["proxima_itv"] == date(2027, 1, 15)
    assert r["dias_restantes"] == 25
    assert r["estado"] == "proxima"


def test_nunca_antes_de_la_primera_itv_obligatoria():
    r = calcular_itv("coche", date(2024, 6, 1), date(2025, 1, 1), HOY)
    assert r["proxima_itv"] == date(2028, 6, 1)


if __name__ == "__main__":
    pruebas = [f for nombre, f in sorted(globals().items()) if nombre.startswith("test_")]
    for prueba in pruebas:
        prueba()
        print("OK  ", prueba.__name__)
    print(f"\n{len(pruebas)} pruebas pasadas")
