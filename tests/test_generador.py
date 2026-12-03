import re

from datosco import Generador, validar_nit
from datosco.data import DEPARTAMENTOS, PREFIJOS_CELULAR


def test_reproducible_con_semilla():
    assert Generador(42).persona() == Generador(42).persona()
    assert Generador(1).persona() != Generador(2).persona()


def test_persona_coherente():
    g = Generador(7)
    for _ in range(100):
        p = g.persona()
        assert p["celular"][:3] in PREFIJOS_CELULAR and len(p["celular"]) == 10
        assert re.fullmatch(r"60[1-8]\d{7}", p["telefono_fijo"])
        cod = p["codigo_municipio"]
        nombre_depto, indicativo, municipios = DEPARTAMENTOS[cod[:2]]
        assert p["departamento"] == nombre_depto
        assert (cod, p["municipio"]) in municipios
        assert p["telefono_fijo"].startswith(indicativo)  # el fijo corresponde al departamento
        assert re.fullmatch(r"[a-z]+\.[a-z]+\d+@example\.(com|org|net)", p["email"])
        assert " # " in p["direccion"]


def test_codigos_divipola_consistentes():
    for cod, (_, indicativo, municipios) in DEPARTAMENTOS.items():
        assert len(cod) == 2 and re.fullmatch(r"60[1-8]", indicativo)
        for codigo_muni, _ in municipios:
            assert len(codigo_muni) == 5 and codigo_muni.startswith(cod)
    assert len(DEPARTAMENTOS) == 33


def test_empresa():
    e = Generador(3).empresa()
    assert validar_nit(e["nit"])
    assert e["razon_social"].endswith(("S.A.S.", "S.A.", "Ltda."))


def test_precio_redondeado():
    g = Generador(5)
    assert all(g.precio_cop() % 100 == 0 for _ in range(50))
