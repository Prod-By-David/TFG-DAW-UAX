"""Pruebas de los avisos de mantenimiento.   python -m tests.test_mantenimiento
Los intervalos usados aquí son valores de prueba, no recomendaciones."""
from datetime import date, timedelta

from app.servicios.mantenimiento import calcular_aviso, sumar_meses

HOY = date(2026, 12, 23)
RECIENTE = date(2026, 12, 1)


def aviso(ultima=RECIENTE, km_ultimo=80000, km=80000, i_km=None, i_meses=None, anuales=None):
    return calcular_aviso(ultima, km_ultimo, km, i_km, i_meses, anuales, HOY)


def test_sumar_meses():
    assert sumar_meses(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert sumar_meses(date(2026, 11, 15), 3) == date(2027, 2, 15)
    assert sumar_meses(date(2027, 12, 31), 2) == date(2028, 2, 29)


def test_sin_intervalo_y_sin_datos():
    assert aviso()["estado"] == "sin_intervalo"
    assert aviso(ultima=None, km_ultimo=None, i_km=10000)["estado"] == "sin_datos"


def test_por_kilometros():
    al_dia = aviso(km=83000, i_km=10000)
    assert (al_dia["estado"], al_dia["km_restantes"], al_dia["desgaste_pct"]) == ("al_dia", 7000, 30)
    assert aviso(km=89500, i_km=10000)["estado"] == "proximo"
    pasado = aviso(km=90500, i_km=10000)
    assert (pasado["estado"], pasado["km_restantes"], pasado["desgaste_pct"]) == ("vencido", -500, 105)


def test_por_tiempo():
    pronto = aviso(ultima=date(2026, 1, 15), i_meses=12)
    assert (pronto["estado"], pronto["fecha_limite"], pronto["desgaste_pct"]) == ("proximo", date(2027, 1, 15), 94)
    assert aviso(ultima=date(2024, 1, 1), i_meses=12)["estado"] == "vencido"


def test_manda_lo_que_llegue_antes():
    r = aviso(ultima=date(2024, 1, 1), km=80100, i_km=10000, i_meses=12)
    assert r["estado"] == "vencido" and r["km_restantes"] == 9900


def test_fecha_estimada_segun_el_ritmo():
    r = aviso(km=80000, i_km=3650, anuales=3650)
    assert r["fecha_estimada_km"] == HOY + timedelta(days=365)


if __name__ == "__main__":
    pruebas = [f for nombre, f in sorted(globals().items()) if nombre.startswith("test_")]
    for prueba in pruebas:
        prueba()
        print("OK  ", prueba.__name__)
    print(f"\n{len(pruebas)} pruebas pasadas")
