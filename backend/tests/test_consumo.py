"""Pruebas del cálculo de consumo/CO2 y de las reglas del wizard.
Ejecutar desde la carpeta backend:  python -m tests.test_consumo
"""
from app.servicios.consumo import calcular_impacto
from app.servicios.inspeccion import estado_global, estado_presion

PARAMS = {"psi_por_bar": 14.5038, "extra_consumo_pct_por_psi": 0.2,
          "co2_kg_litro_gasolina": 2.37, "co2_kg_litro_diesel": 2.682}

BAR_POR_PSI = 1 / PARAMS["psi_por_bar"]


def cuatro_ruedas(recomendada, deficit_psi):
    """Cuatro ruedas con el mismo déficit de presión, expresado en psi."""
    medida = recomendada - deficit_psi * BAR_POR_PSI
    return [(recomendada, medida)] * 4


def casi(a, b, margen=0.01):
    return abs(a - b) <= margen


# ------------------------------------------------------------ estado de presión
def test_estado_presion_limites():
    assert estado_presion(2.2, 2.2, 0.2, 0.5) == "ok"
    assert estado_presion(2.2, 2.0, 0.2, 0.5) == "ok"        # justo en el límite
    assert estado_presion(2.2, 2.4, 0.2, 0.5) == "ok"        # límite por arriba (coma flotante)
    assert estado_presion(2.2, 1.99, 0.2, 0.5) == "atencion"
    assert estado_presion(2.2, 1.7, 0.2, 0.5) == "atencion"  # justo en el límite
    assert estado_presion(2.2, 1.69, 0.2, 0.5) == "fallo"
    assert estado_presion(2.2, 3.0, 0.2, 0.5) == "fallo"     # muy alta también es fallo


def test_estado_global_es_el_del_peor_punto():
    assert estado_global(["ok", "ok"]) == "ok"
    assert estado_global(["ok", "atencion", "ok"]) == "atencion"
    assert estado_global(["atencion", "fallo", "ok"]) == "fallo"


# ------------------------------------------------------------ impacto consumo / CO2
def test_ejemplo_de_la_memoria_gasolina():
    # 6 l/100 km, 10.000 km/año -> 600 l. Déficit 6 psi -> 1,2 % -> 7,2 l -> x 2,37 = 17,06 kg
    r = calcular_impacto("coche", "gasolina", 6.0, 10000, cuatro_ruedas(2.2, 6), PARAMS)
    assert r["aplica"] is True
    assert casi(r["deficit_medio_psi"], 6.0)
    assert casi(r["extra_consumo_pct"], 1.2)
    assert casi(r["extra_litros_anuales"], 7.2)
    assert casi(r["co2_extra_kg_anuales"], 17.06)
    assert casi(r["extra_litros_100km"], 0.072, 0.001)


def test_diesel_usa_su_factor():
    r = calcular_impacto("coche", "diesel", 6.0, 10000, cuatro_ruedas(2.2, 6), PARAMS)
    assert casi(r["co2_extra_kg_anuales"], 19.31)


def test_presion_correcta_no_genera_extra():
    r = calcular_impacto("coche", "gasolina", 6.0, 10000, cuatro_ruedas(2.2, 0), PARAMS)
    assert r["extra_consumo_pct"] == 0
    assert r["co2_extra_kg_anuales"] == 0


def test_sobrepresion_no_compensa_una_rueda_baja():
    # Una rueda 8 psi baja y otra por encima: la alta no resta
    presiones = [(2.2, 2.2 - 8 * BAR_POR_PSI), (2.2, 3.0)]
    r = calcular_impacto("coche", "gasolina", 6.0, 10000, presiones, PARAMS)
    assert casi(r["deficit_medio_psi"], 4.0)


def test_media_de_las_ruedas_medidas():
    # Dos ruedas a 0 psi de déficit y dos a 4 psi -> media 2 psi
    presiones = cuatro_ruedas(2.2, 0)[:2] + cuatro_ruedas(2.2, 4)[:2]
    r = calcular_impacto("coche", "gasolina", 6.0, 10000, presiones, PARAMS)
    assert casi(r["deficit_medio_psi"], 2.0)


def test_moto_no_aplica():
    r = calcular_impacto("moto", "gasolina", 4.0, 5000, [(2.2, 1.5)], PARAMS)
    assert r["aplica"] is False
    assert r["motivo"]


def test_sin_presiones_no_aplica():
    r = calcular_impacto("coche", "gasolina", 6.0, 10000, [], PARAMS)
    assert r["aplica"] is False


def test_faltan_datos_del_vehiculo():
    r = calcular_impacto("coche", "gasolina", None, None, cuatro_ruedas(2.2, 6), PARAMS)
    assert r["aplica"] is True
    assert casi(r["extra_consumo_pct"], 1.2)          # el porcentaje sí se puede dar
    assert r["co2_extra_kg_anuales"] is None           # los kg no
    assert set(r["datos_faltantes"]) == {"consumo_medio_l100", "km_anuales"}


# ------------------------------------------------------------ contraste con F2 (ORNL)
def test_el_modelo_no_exagera_respecto_al_estudio_del_ornl():
    """F2: con las ruedas al 75 % de la presión recomendada el consumo sube un 2-3 %;
    al 50 %, un 5-10 %. Nuestro modelo lineal (F1) da menos que el extremo bajo de esos
    rangos, es decir, es CONSERVADOR: no exagera el impacto."""
    recomendada = 2.2
    r75 = calcular_impacto("coche", "gasolina", 6.0, 10000, [(recomendada, recomendada * 0.75)] * 4, PARAMS)
    r50 = calcular_impacto("coche", "gasolina", 6.0, 10000, [(recomendada, recomendada * 0.50)] * 4, PARAMS)
    assert 1.0 < r75["extra_consumo_pct"] < 2.0   # ORNL: 2-3 %
    assert 3.0 < r50["extra_consumo_pct"] < 5.0   # ORNL: 5-10 %


if __name__ == "__main__":
    pruebas = [f for nombre, f in sorted(globals().items()) if nombre.startswith("test_")]
    for prueba in pruebas:
        prueba()
        print("OK  ", prueba.__name__)
    print(f"\n{len(pruebas)} pruebas pasadas")
