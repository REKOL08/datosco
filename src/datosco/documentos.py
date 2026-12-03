"""Documentos colombianos: NIT con dígito de verificación (algoritmo DIAN), cédula y placas."""

from __future__ import annotations

import random
import re

_PESOS_NIT = (3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71)


def _digitos(valor: str | int) -> str:
    texto = re.sub(r"[\s.,]", "", str(valor))
    if not texto.isdigit():
        raise ValueError(f"NIT inválido: {valor!r}")
    if len(texto) > len(_PESOS_NIT):
        raise ValueError(f"NIT demasiado largo: {valor!r}")
    return texto


def digito_verificacion(nit: str | int) -> int:
    """Calcula el dígito de verificación de un NIT con el algoritmo de módulo 11 de la DIAN.

    >>> digito_verificacion("800197268")
    4
    """
    digitos = _digitos(nit)
    total = sum(int(d) * p for d, p in zip(reversed(digitos), _PESOS_NIT))
    residuo = total % 11
    return residuo if residuo in (0, 1) else 11 - residuo


def validar_nit(nit_con_dv: str) -> bool:
    """Valida un NIT con dígito de verificación: ``800197268-4`` o ``800.197.268-4``."""
    m = re.fullmatch(r"\s*([\d.\s]+)\s*-\s*(\d)\s*", nit_con_dv)
    if not m:
        return False
    try:
        return digito_verificacion(m.group(1)) == int(m.group(2))
    except ValueError:
        return False


def formatear_nit(nit: str | int, con_puntos: bool = True) -> str:
    digitos = _digitos(nit)
    cuerpo = f"{int(digitos):,}".replace(",", ".") if con_puntos else digitos
    return f"{cuerpo}-{digito_verificacion(digitos)}"


def generar_nit(rng: random.Random, con_puntos: bool = False) -> str:
    """NIT de persona jurídica (9 dígitos, prefijos 800/900/901) con DV válido."""
    base = f"{rng.choice((800, 830, 860, 890, 900, 901))}{rng.randint(0, 999_999):06d}"
    return formatear_nit(base, con_puntos)


def generar_cedula(rng: random.Random) -> str:
    """Número de cédula de ciudadanía con longitudes reales (8 o 10 dígitos).

    Son números aleatorios, no corresponden a personas reales de forma intencional.
    """
    if rng.random() < 0.55:
        return str(rng.randint(1_000_000_000, 1_130_000_000))
    return str(rng.randint(10_000_000, 99_999_999))


def generar_placa(rng: random.Random, moto: bool = False) -> str:
    letras = "".join(rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(3))
    if moto:
        return f"{letras}{rng.randint(0, 99):02d}{rng.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}"
    return f"{letras}{rng.randint(0, 999):03d}"
