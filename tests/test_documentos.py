import random

import pytest

from datosco import digito_verificacion, formatear_nit, validar_nit
from datosco.documentos import generar_cedula, generar_nit, generar_placa


def test_dv_nit_conocido():
    # NIT público de la DIAN: 800.197.268-4
    assert digito_verificacion("800197268") == 4
    assert digito_verificacion(800197268) == 4
    assert digito_verificacion("800.197.268") == 4


@pytest.mark.parametrize("nit", ["800197268-4", "800.197.268-4", " 800197268 - 4 "])
def test_validar_nit(nit):
    assert validar_nit(nit)


@pytest.mark.parametrize("nit", ["800197268-5", "abc-1", "800197268", "", "1234567890123456-1"])
def test_nit_invalido(nit):
    assert not validar_nit(nit)


def test_formatear():
    assert formatear_nit("800197268") == "800.197.268-4"
    assert formatear_nit("800197268", con_puntos=False) == "800197268-4"
    with pytest.raises(ValueError):
        digito_verificacion("12a")


def test_nits_generados_siempre_validos():
    rng = random.Random(1)
    for _ in range(500):
        nit = generar_nit(rng)
        assert validar_nit(nit), nit
        assert len(nit.split("-")[0]) == 9


def test_cedula_y_placas():
    rng = random.Random(2)
    for _ in range(200):
        c = generar_cedula(rng)
        assert c.isdigit() and len(c) in (8, 10)
    assert len(generar_placa(rng)) == 6 and generar_placa(rng)[:3].isalpha()
    moto = generar_placa(rng, moto=True)
    assert moto[:3].isalpha() and moto[3:5].isdigit() and moto[5].isalpha()
