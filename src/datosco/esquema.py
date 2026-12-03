"""Lee sentencias CREATE TABLE y genera filas que respetan llaves primarias, foráneas y UNIQUE."""

from __future__ import annotations

import csv
import io
import json
import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from .generador import Generador

_IDENT = r'(?:"[^"]+"|`[^`]+`|\[[^\]]+\]|[A-Za-z_][\w$]*)'
_QNAME = rf"{_IDENT}(?:\s*\.\s*{_IDENT})?"


def _clean(name: str) -> str:
    return re.split(r"\s*\.\s*", name.strip())[-1].strip('"`[]')


@dataclass
class Columna:
    nombre: str
    tipo: str
    longitud: int | None = None
    precision: tuple[int, int] | None = None
    not_null: bool = False
    pk: bool = False
    unique: bool = False
    autoincremento: bool = False
    tiene_default: bool = False
    referencia: tuple[str, str] | None = None  # (tabla, columna)
    valores: list[str] | None = None  # valores permitidos por CHECK ... IN (...) o ENUM(...)

    @property
    def tipo_base(self) -> str:
        return self.tipo.upper().split("(")[0].strip()


@dataclass
class Tabla:
    nombre: str
    columnas: list[Columna] = field(default_factory=list)

    def columna(self, nombre: str) -> Columna:
        for c in self.columnas:
            if c.nombre.lower() == nombre.lower():
                return c
        raise KeyError(f"La tabla {self.nombre} no tiene la columna {nombre}")

    @property
    def dependencias(self) -> set[str]:
        return {c.referencia[0] for c in self.columnas if c.referencia and c.referencia[0] != self.nombre}


# ---------------------------------------------------------------------------- parser


def _quitar_comentarios(sql: str) -> str:
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    return re.sub(r"--[^\n]*", " ", sql)


def _partir(cuerpo: str) -> list[str]:
    partes, nivel, actual, en_cadena = [], 0, [], False
    for ch in cuerpo:
        if ch == "'":
            en_cadena = not en_cadena
        if not en_cadena:
            if ch == "(":
                nivel += 1
            elif ch == ")":
                nivel -= 1
            elif ch == "," and nivel == 0:
                partes.append("".join(actual).strip())
                actual = []
                continue
        actual.append(ch)
    if "".join(actual).strip():
        partes.append("".join(actual).strip())
    return partes


def _cuerpo_parentesis(sql: str, inicio: int) -> tuple[str, int]:
    nivel, en_cadena = 0, False
    for i in range(inicio, len(sql)):
        ch = sql[i]
        if ch == "'":
            en_cadena = not en_cadena
        elif not en_cadena:
            if ch == "(":
                nivel += 1
            elif ch == ")":
                nivel -= 1
                if nivel == 0:
                    return sql[inicio + 1:i], i
    raise ValueError("Paréntesis sin cerrar en CREATE TABLE")


def parse_esquema(sql: str) -> dict[str, Tabla]:
    """Devuelve las tablas definidas con CREATE TABLE, en orden de aparición."""
    sql = _quitar_comentarios(sql)
    tablas: dict[str, Tabla] = {}
    patron = re.compile(r"CREATE\s+(?:TEMP(?:ORARY)?\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(" + _QNAME + r")\s*\(",
                        re.IGNORECASE)
    pos = 0
    while m := patron.search(sql, pos):
        nombre = _clean(m.group(1))
        cuerpo, fin = _cuerpo_parentesis(sql, m.end() - 1)
        tabla = Tabla(nombre)
        restricciones = []
        for parte in _partir(cuerpo):
            if re.match(r"(CONSTRAINT\s+" + _IDENT + r"\s+)?(PRIMARY\s+KEY|FOREIGN\s+KEY|UNIQUE|CHECK|KEY|INDEX)\b",
                        parte, re.IGNORECASE):
                restricciones.append(parte)
            else:
                tabla.columnas.append(_parse_columna(parte))
        for r in restricciones:
            _aplicar_restriccion(tabla, r)
        tablas[nombre] = tabla
        pos = fin
    return tablas


def _parse_columna(texto: str) -> Columna:
    m = re.match(r"(" + _IDENT + r")\s+([A-Za-z][\w ]*?(?:\s*\([^)]*\))?)(?=\s|$|,)(.*)$", texto.strip(), re.DOTALL)
    if not m:
        m2 = re.match(r"(" + _IDENT + r")\s*$", texto.strip())
        if not m2:
            raise ValueError(f"No se pudo interpretar la columna: {texto!r}")
        return Columna(_clean(m2.group(1)), "TEXT")
    nombre, tipo, resto = _clean(m.group(1)), m.group(2).strip(), m.group(3)
    # El tipo puede haber absorbido palabras como "NOT NULL PRIMARY": las devolvemos al resto.
    palabras_restriccion = r"\b(NOT|NULL|PRIMARY|UNIQUE|DEFAULT|REFERENCES|CHECK|AUTO_INCREMENT|AUTOINCREMENT|GENERATED|IDENTITY|CONSTRAINT|COLLATE)\b"
    corte = re.search(palabras_restriccion, tipo, re.IGNORECASE)
    if corte:
        resto = tipo[corte.start():] + resto
        tipo = tipo[:corte.start()].strip()
    sup = resto.upper()
    col = Columna(nombre, tipo)
    if lm := re.search(r"\(\s*(\d+)\s*(?:,\s*(\d+)\s*)?\)", tipo):
        if lm.group(2) is not None:
            col.precision = (int(lm.group(1)), int(lm.group(2)))
        elif col.tipo_base in ("NUMERIC", "DECIMAL"):
            col.precision = (int(lm.group(1)), 0)
        else:
            col.longitud = int(lm.group(1))
    col.not_null = "NOT NULL" in sup
    col.pk = "PRIMARY KEY" in sup
    col.unique = bool(re.search(r"\bUNIQUE\b", sup))
    col.tiene_default = bool(re.search(r"\bDEFAULT\b", sup))
    col.autoincremento = (
        col.tipo_base in ("SERIAL", "BIGSERIAL", "SMALLSERIAL")
        or bool(re.search(r"AUTO_?INCREMENT|IDENTITY|GENERATED", sup))
        or (col.pk and col.tipo_base == "INTEGER")
    )
    if rm := re.search(r"REFERENCES\s+(" + _QNAME + r")\s*(?:\(\s*(" + _IDENT + r")\s*\))?", resto, re.IGNORECASE):
        col.referencia = (_clean(rm.group(1)), _clean(rm.group(2)) if rm.group(2) else "")
    if col.tipo_base == "ENUM":
        col.valores = _literales(tipo[tipo.find("(") + 1: tipo.rfind(")")])
    elif cm := re.search(r"CHECK\s*\(\s*(?:" + _IDENT + r"\s+)?IN\s*\(([^)]*)\)", resto, re.IGNORECASE):
        col.valores = _literales(cm.group(1))
    return col


def _literales(lista: str) -> list[str] | None:
    """Convierte ``'a', 'b'`` (o números) en una lista de valores."""
    valores = re.findall(r"'((?:[^']|'')*)'|(-?\d+(?:\.\d+)?)", lista)
    out = [txt.replace("''", "'") if txt or not num else num for txt, num in valores]
    return out or None


def _aplicar_restriccion(tabla: Tabla, texto: str) -> None:
    sup = texto.upper()
    cols = [_clean(c) for c in re.findall(_IDENT, texto[texto.find("(") + 1: texto.find(")")])] if "(" in texto else []
    if "PRIMARY KEY" in sup:
        for c in cols:
            col = tabla.columna(c)
            col.pk = True
            if len(cols) == 1 and col.tipo_base == "INTEGER":
                col.autoincremento = True
    elif sup.lstrip().startswith(("CHECK", "CONSTRAINT")) and "CHECK" in sup and " IN " in f" {sup} ":
        cm = re.search(r"CHECK\s*\(\s*(" + _IDENT + r")\s+IN\s*\(([^)]*)\)", texto, re.IGNORECASE)
        if cm:
            tabla.columna(_clean(cm.group(1))).valores = _literales(cm.group(2))
    elif "FOREIGN KEY" in sup:
        rm = re.search(r"REFERENCES\s+(" + _QNAME + r")\s*(?:\(\s*(" + _IDENT + r")\s*\))?", texto, re.IGNORECASE)
        if rm and cols:
            tabla.columna(cols[0]).referencia = (_clean(rm.group(1)), _clean(rm.group(2)) if rm.group(2) else "")
    elif (sup.startswith("UNIQUE") or re.match(r"CONSTRAINT\s+\S+\s+UNIQUE", sup)) and len(cols) == 1:
        tabla.columna(cols[0]).unique = True


# ---------------------------------------------------------------------------- inferencia


def _norm(nombre: str) -> str:
    sin = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().lower()
    return sin


class Fila:
    """Contexto de una fila: todas sus columnas de persona salen de la misma persona.

    Así el email coincide con el nombre, y la ciudad, el departamento y el indicativo del teléfono
    fijo son coherentes entre sí.
    """

    def __init__(self, g: Generador):
        self._g = g
        self._persona: dict | None = None

    @property
    def persona(self) -> dict:
        if self._persona is None:
            self._persona = self._g.persona()
        return self._persona


# (patrón sobre el nombre de la columna, función generadora)
Regla = tuple[str, Callable[[Generador, Columna, Fila], Any]]


def _nombre(g: Generador, c: Columna, f: Fila) -> str:
    if "completo" in c.nombre.lower():
        return f"{f.persona['nombres']} {f.persona['apellidos']}"
    return f.persona["nombres"]


REGLAS_NOMBRE: list[Regla] = [
    (r"(^|_)nit($|_)", lambda g, c, f: g.nit()),
    (r"cedula|documento|identificacion|num_doc|nro_doc|^dni$", lambda g, c, f: f.persona["numero_documento"]),
    (r"razon_social|empresa|compania|proveedor_nombre", lambda g, c, f: g.razon_social()),
    (r"apellido", lambda g, c, f: f.persona["apellidos"]),
    (r"^(nombres?|primer_nombre|nombre_persona|nombre_completo|first_name)$|^nombre_(cliente|usuario|estudiante)", _nombre),
    (r"e?mail|correo", lambda g, c, f: f.persona["email"]),
    (r"celular|movil|mobile", lambda g, c, f: f.persona["celular"]),
    (r"telefono|tel$|phone|fijo", lambda g, c, f: f.persona["telefono_fijo"]),
    (r"direccion|address", lambda g, c, f: f.persona["direccion"]),
    (r"barrio", lambda g, c, f: f.persona["barrio"]),
    (r"cod(igo)?_?(municipio|dane|divipola)", lambda g, c, f: f.persona["codigo_municipio"]),
    (r"municipio|ciudad|city", lambda g, c, f: f.persona["municipio"]),
    (r"cod(igo)?_?departamento", lambda g, c, f: f.persona["codigo_municipio"][:2]),
    (r"departamento|depto", lambda g, c, f: f.persona["departamento"]),
    (r"placa", lambda g, c, f: g.placa()),
    (r"sexo|genero", lambda g, c, f: f.persona["sexo"]),
    (r"producto|articulo|item", lambda g, c, f: g.producto()),
    (r"nacimiento|birth", lambda g, c, f: date.fromisoformat(f.persona["fecha_nacimiento"])),
    (r"precio|valor|total|monto|salario|costo|price|amount", lambda g, c, f: g.precio_cop()),
    (r"edad|age$", lambda g, c, f: g.rng.randint(18, 85)),
    (r"cantidad|stock|unidades|qty", lambda g, c, f: g.rng.randint(1, 50)),
    (r"estado|status", lambda g, c, f: g.rng.choice(["activo", "inactivo", "pendiente"])),
    (r"(creado|actualizado|created|updated|fecha_hora|_at$)", lambda g, c, f: g.fecha_hora()),
    (r"fecha|date", lambda g, c, f: g.fecha()),
]


def _por_tipo(g: Generador, c: Columna, f: Fila | None = None) -> Any:
    t = c.tipo_base
    if t in ("INT", "INTEGER", "BIGINT", "SMALLINT", "TINYINT", "MEDIUMINT", "SERIAL", "BIGSERIAL", "SMALLSERIAL"):
        return g.rng.randint(1, 32_000 if t in ("SMALLINT", "SMALLSERIAL") else 100_000)
    if t in ("NUMERIC", "DECIMAL", "REAL", "FLOAT", "DOUBLE", "DOUBLE PRECISION", "MONEY"):
        p, s = c.precision or (10, 2)
        maximo = min(10 ** (p - s) - 1, 1_000_000)
        return round(Decimal(g.rng.uniform(0, maximo)), s) if s else g.rng.randint(0, maximo)
    if t in ("BOOLEAN", "BOOL", "BIT"):
        return g.rng.random() < 0.5
    if t == "DATE":
        return g.fecha()
    if t.startswith(("TIMESTAMP", "DATETIME")):
        return g.fecha_hora()
    if t in ("UUID",):
        r = g.rng.getrandbits
        return f"{r(32):08x}-{r(16):04x}-4{r(12):03x}-a{r(12):03x}-{r(48):012x}"
    palabras = ["dato", "prueba", "ejemplo", "registro", "valor", "texto"]
    return " ".join(g.rng.choice(palabras) for _ in range(g.rng.randint(1, 4)))


def generador_para(columna: Columna) -> Callable[[Generador, Columna, Fila], Any]:
    nombre = _norm(columna.nombre)
    es_texto = columna.tipo_base in ("VARCHAR", "CHAR", "TEXT", "CHARACTER", "NVARCHAR", "CHARACTER VARYING", "STRING")
    for patron, fn in REGLAS_NOMBRE:
        if re.search(patron, nombre):
            # No ponemos un nombre en una columna numérica ni un precio en una de texto corto.
            if columna.tipo_base in ("INT", "INTEGER", "BIGINT", "SMALLINT") and not re.search(
                    r"edad|age|cantidad|stock|unidades|qty|precio|valor|total|monto|salario|costo|price|amount", nombre):
                continue
            if columna.tipo_base in ("DATE",) and not re.search(r"fecha|date|nacimiento|birth", nombre):
                continue
            if columna.tipo_base == "BOOLEAN":
                continue
            if es_texto or columna.tipo_base in ("INT", "INTEGER", "BIGINT", "SMALLINT", "NUMERIC", "DECIMAL", "DATE") \
                    or columna.tipo_base.startswith(("TIMESTAMP", "DATETIME")):
                return fn
    return _por_tipo


# ---------------------------------------------------------------------------- generación


def orden_topologico(tablas: dict[str, Tabla]) -> list[str]:
    pendientes = {n: {d for d in t.dependencias if d in tablas} for n, t in tablas.items()}
    orden: list[str] = []
    while pendientes:
        listas = [n for n, deps in pendientes.items() if not deps]
        if not listas:
            ciclo = ", ".join(sorted(pendientes))
            raise ValueError(f"Dependencia circular entre tablas: {ciclo}")
        for n in listas:
            orden.append(n)
            del pendientes[n]
        for deps in pendientes.values():
            deps.difference_update(listas)
    return orden


def generar_filas(tablas: dict[str, Tabla], filas: int | dict[str, int] = 10, semilla: int | None = None,
                  prob_nulos: float = 0.0) -> dict[str, list[dict]]:
    """Genera filas para todas las tablas respetando PK, FK, UNIQUE y longitudes."""
    g = Generador(semilla)
    pks = {n: next((c.nombre for c in t.columnas if c.pk), t.columnas[0].nombre) for n, t in tablas.items()}
    resultado: dict[str, list[dict]] = {}
    for nombre in orden_topologico(tablas):
        tabla = tablas[nombre]
        n = filas.get(nombre, 10) if isinstance(filas, dict) else filas
        usados: dict[str, set] = {c.nombre: set() for c in tabla.columnas if c.unique or c.pk}
        filas_tabla: list[dict] = []
        for i in range(1, n + 1):
            fila: dict[str, Any] = {}
            contexto = Fila(g)
            for col in tabla.columnas:
                fila[col.nombre] = _valor(g, tabla, col, i, resultado, usados, prob_nulos, filas_tabla, pks, contexto)
            filas_tabla.append(fila)
        resultado[nombre] = filas_tabla
    return resultado


def _valor(g, tabla, col, i, resultado, usados, prob_nulos, filas_tabla, pks, contexto):
    if col.autoincremento:
        return i
    if col.valores and not col.referencia:
        valor = g.rng.choice(col.valores)
        if col.tipo_base in ("INT", "INTEGER", "BIGINT", "SMALLINT") and valor.lstrip("-").isdigit():
            return int(valor)
        return valor
    if col.referencia:
        padre, col_padre = col.referencia
        if padre == tabla.nombre:  # auto-referencia: apunta a una fila anterior o queda nula
            if not filas_tabla:
                return None
            return g.rng.choice(filas_tabla)[col_padre or pks[tabla.nombre]]
        if resultado.get(padre):
            ref = col_padre or pks[padre]
            candidatos = [f[ref] for f in resultado[padre]]
            if col.unique or col.pk:
                libres = [v for v in candidatos if v not in usados[col.nombre]]
                if not libres:
                    raise ValueError(f"No hay suficientes filas en {padre} para {tabla.nombre}.{col.nombre} UNIQUE")
                valor = g.rng.choice(libres)
                usados[col.nombre].add(valor)
                return valor
            return g.rng.choice(candidatos)
        return None if not col.not_null else i
    if not col.not_null and not col.pk and prob_nulos and g.rng.random() < prob_nulos:
        return None
    fn = generador_para(col)
    for intento in range(60):
        # Primer intento: dato coherente con la fila. Si choca con un UNIQUE, se generan otros.
        valor = _ajustar(fn(g, col, contexto if intento == 0 else Fila(g)), col)
        if col.nombre not in usados or valor not in usados[col.nombre]:
            break
        if intento >= 40 and isinstance(valor, str):
            valor = _ajustar(f"{valor}-{i}", col)
            if valor not in usados[col.nombre]:
                break
    else:
        raise ValueError(f"No se lograron valores únicos para {tabla.nombre}.{col.nombre}")
    if col.nombre in usados:
        usados[col.nombre].add(valor)
    return valor


def _ajustar(valor: Any, col: Columna) -> Any:
    if isinstance(valor, str) and col.longitud:
        return valor[: col.longitud]
    if isinstance(valor, datetime) and col.tipo_base == "DATE":
        return valor.date()
    return valor


# ---------------------------------------------------------------------------- salida


def _sql_literal(v: Any, dialecto: str) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return ("TRUE" if v else "FALSE") if dialecto == "postgres" else ("1" if v else "0")
    if isinstance(v, (int, float, Decimal)):
        return str(v)
    if isinstance(v, datetime):
        return f"'{v.isoformat(sep=' ')}'"
    if isinstance(v, date):
        return f"'{v.isoformat()}'"
    return "'" + str(v).replace("'", "''") + "'"


def _quote(nombre: str, dialecto: str) -> str:
    return f"`{nombre}`" if dialecto == "mysql" else f'"{nombre}"'


def a_sql(datos: dict[str, list[dict]], dialecto: str = "postgres", lote: int = 100) -> str:
    salida = []
    for tabla, filas in datos.items():
        if not filas:
            continue
        cols = list(filas[0])
        cab = f"INSERT INTO {_quote(tabla, dialecto)} ({', '.join(_quote(c, dialecto) for c in cols)}) VALUES"
        for k in range(0, len(filas), lote):
            valores = ",\n  ".join("(" + ", ".join(_sql_literal(f[c], dialecto) for c in cols) + ")"
                                   for f in filas[k:k + lote])
            salida.append(f"{cab}\n  {valores};")
    return "\n".join(salida) + "\n"


def _json_default(v):
    if isinstance(v, (date, datetime)):
        return v.isoformat()
    if isinstance(v, Decimal):
        return float(v)
    raise TypeError(type(v))


def a_json(datos: dict[str, list[dict]]) -> str:
    return json.dumps(datos, ensure_ascii=False, indent=2, default=_json_default)


def a_csv(filas: list[dict]) -> str:
    buf = io.StringIO()
    if filas:
        w = csv.DictWriter(buf, fieldnames=list(filas[0]), lineterminator="\n")
        w.writeheader()
        for f in filas:
            w.writerow({k: (_json_default(v) if isinstance(v, (date, datetime, Decimal)) else v) for k, v in f.items()})
    return buf.getvalue()


def escribir_csv(datos: dict[str, list[dict]], carpeta: Path) -> list[Path]:
    carpeta.mkdir(parents=True, exist_ok=True)
    rutas = []
    for tabla, filas in datos.items():
        ruta = carpeta / f"{tabla}.csv"
        ruta.write_text(a_csv(filas), encoding="utf-8")
        rutas.append(ruta)
    return rutas
