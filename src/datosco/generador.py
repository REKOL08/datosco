"""Generador reproducible de datos de prueba con formato colombiano."""

from __future__ import annotations

import random
import unicodedata
from datetime import date, datetime, timedelta

from . import data
from .documentos import generar_cedula, generar_nit, generar_placa


def _ascii(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return "".join(c for c in sin_tildes.lower() if c.isalnum())


class Generador:
    """Genera datos falsos pero realistas. Con la misma ``semilla`` produce siempre lo mismo."""

    def __init__(self, semilla: int | None = None):
        self.rng = random.Random(semilla)
        codigos = list(data.DEPARTAMENTOS)
        self._deptos = codigos
        self._pesos = [data.PESO_DEPARTAMENTO.get(c, 1) for c in codigos]

    # ------------------------------------------------------------------ personas
    def sexo(self) -> str:
        return self.rng.choice("FM")

    def nombre(self, sexo: str | None = None) -> str:
        sexo = sexo or self.sexo()
        lista = data.NOMBRES_F if sexo == "F" else data.NOMBRES_M
        primero = self.rng.choice(lista)
        if self.rng.random() < 0.4:
            segundo = self.rng.choice([n for n in lista if n != primero])
            return f"{primero} {segundo}"
        return primero

    def apellidos(self) -> str:
        a, b = self.rng.sample(data.APELLIDOS, 2)
        return f"{a} {b}"

    def cedula(self) -> str:
        return generar_cedula(self.rng)

    def email(self, nombre: str | None = None, apellidos: str | None = None) -> str:
        nombre = nombre or self.nombre()
        apellidos = apellidos or self.apellidos()
        usuario = f"{_ascii(nombre.split()[0])}.{_ascii(apellidos.split()[0])}{self.rng.randint(1, 999)}"
        return f"{usuario}@{self.rng.choice(data.DOMINIOS)}"

    def celular(self) -> str:
        return f"{self.rng.choice(data.PREFIJOS_CELULAR)}{self.rng.randint(0, 9_999_999):07d}"

    def telefono_fijo(self, codigo_departamento: str | None = None) -> str:
        cod = codigo_departamento or self._depto_codigo()
        indicativo = data.DEPARTAMENTOS[cod][1]
        return f"{indicativo}{self.rng.randint(2_000_000, 8_999_999)}"

    def fecha_nacimiento(self, edad_min: int = 18, edad_max: int = 85, hoy: date | None = None) -> date:
        hoy = hoy or date(2026, 1, 1)
        dias = self.rng.randint(edad_min * 365, edad_max * 365)
        return hoy - timedelta(days=dias)

    # ------------------------------------------------------------------ lugares
    def _depto_codigo(self) -> str:
        return self.rng.choices(self._deptos, weights=self._pesos)[0]

    def departamento(self) -> dict:
        cod = self._depto_codigo()
        return {"codigo": cod, "nombre": data.DEPARTAMENTOS[cod][0]}

    def municipio(self, codigo_departamento: str | None = None) -> dict:
        cod = codigo_departamento or self._depto_codigo()
        nombre_depto, _, municipios = data.DEPARTAMENTOS[cod]
        codigo, nombre = self.rng.choice(municipios)
        return {"codigo": codigo, "nombre": nombre, "departamento": nombre_depto, "codigo_departamento": cod}

    def direccion(self) -> str:
        via = self.rng.choice(data.VIAS)
        numero = self.rng.randint(1, 180)
        letra = self.rng.choice(["", "", "", "A", "B", "C", " Bis"])
        placa1, placa2 = self.rng.randint(1, 120), self.rng.randint(1, 99)
        texto = f"{via} {numero}{letra} # {placa1}-{placa2:02d}"
        if self.rng.random() < 0.5:
            texto += f" {self.rng.choice(data.COMPLEMENTOS)} {self.rng.randint(101, 1504)}"
        return texto

    def barrio(self) -> str:
        return self.rng.choice(data.BARRIOS)

    # ------------------------------------------------------------------ empresas y otros
    def nit(self, con_puntos: bool = False) -> str:
        return generar_nit(self.rng, con_puntos)

    def razon_social(self) -> str:
        return (f"{self.rng.choice(data.TIPOS_EMPRESA)} {self.rng.choice(data.NOMBRES_EMPRESA)} "
                f"{self.rng.choice(data.SOCIEDADES)}")

    def placa(self, moto: bool = False) -> str:
        return generar_placa(self.rng, moto)

    def producto(self) -> str:
        return self.rng.choice(data.PRODUCTOS)

    def precio_cop(self, minimo: int = 1_000, maximo: int = 500_000) -> int:
        """Precio en pesos redondeado a centenas, como suelen verse en Colombia."""
        return round(self.rng.randint(minimo, maximo), -2)

    def fecha(self, desde: date = date(2020, 1, 1), hasta: date = date(2026, 12, 31)) -> date:
        return desde + timedelta(days=self.rng.randint(0, (hasta - desde).days))

    def fecha_hora(self, desde: date = date(2020, 1, 1), hasta: date = date(2026, 12, 31)) -> datetime:
        d = self.fecha(desde, hasta)
        return datetime(d.year, d.month, d.day, self.rng.randint(6, 21), self.rng.randint(0, 59), self.rng.randint(0, 59))

    # ------------------------------------------------------------------ registros completos
    def persona(self) -> dict:
        sexo = self.sexo()
        nombre, apellidos = self.nombre(sexo), self.apellidos()
        muni = self.municipio()
        return {
            "tipo_documento": "CC",
            "numero_documento": self.cedula(),
            "nombres": nombre,
            "apellidos": apellidos,
            "sexo": sexo,
            "fecha_nacimiento": self.fecha_nacimiento().isoformat(),
            "email": self.email(nombre, apellidos),
            "celular": self.celular(),
            "telefono_fijo": self.telefono_fijo(muni["codigo_departamento"]),
            "direccion": self.direccion(),
            "barrio": self.barrio(),
            "municipio": muni["nombre"],
            "codigo_municipio": muni["codigo"],
            "departamento": muni["departamento"],
        }

    def empresa(self) -> dict:
        muni = self.municipio()
        nombre = self.razon_social()
        dominio = self.rng.choice(data.DOMINIOS)
        return {
            "nit": self.nit(),
            "razon_social": nombre,
            "email": f"contacto.{_ascii(nombre.split()[0])}{self.rng.randint(1, 99)}@{dominio}",
            "telefono": self.telefono_fijo(muni["codigo_departamento"]),
            "direccion": self.direccion(),
            "municipio": muni["nombre"],
            "codigo_municipio": muni["codigo"],
            "departamento": muni["departamento"],
        }
