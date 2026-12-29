"""Pruebas de estadísticas y recomendaciones.   python -m tests.test_estadisticas"""
from app.servicios.estadisticas import co2_anual_kg, recomendar_vehiculo


def textos(**cambios):
    datos = dict(tipo="coche", dias_sin_chequeo=5, fallos=[], extra_consumo_pct=0,
                 filtro_vencido=False, faltan_datos=False)
    datos.update(cambios)
    return recomendar_vehiculo(**datos)


def test_co2_anual():
    assert co2_anual_kg(6.0, 10000, 2.37) == 1422.0
    assert co2_anual_kg(None, 10000, 2.37) is None
    assert co2_anual_kg(6.0, None, 2.37) is None


def test_si_todo_esta_bien_no_recomienda_nada():
    assert textos() == []


def test_la_seguridad_va_primero():
    r = textos(fallos=["Luces de freno"], extra_consumo_pct=1.16)
    assert "Luces de freno" in r[0]["texto"]
    assert r[1]["fuente"] == "F1" and "1,16 %" in r[1]["texto"]


def test_aviso_mensual_solo_pasados_30_dias():
    assert textos(dias_sin_chequeo=30) == []
    assert textos(dias_sin_chequeo=31)[0]["fuente"] == "F2"
    assert "primer chequeo" in textos(dias_sin_chequeo=None)[0]["texto"]


def test_filtro_y_datos_que_faltan():
    assert textos(filtro_vencido=True)[0]["fuente"] == "F3"
    assert len(textos(faltan_datos=True)) == 1
    assert textos(tipo="moto", faltan_datos=True) == []


if __name__ == "__main__":
    pruebas = [f for nombre, f in sorted(globals().items()) if nombre.startswith("test_")]
    for prueba in pruebas:
        prueba()
        print("OK  ", prueba.__name__)
    print(f"\n{len(pruebas)} pruebas pasadas")
