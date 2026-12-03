# datosco

[![CI](https://github.com/REKOL08/datosco/actions/workflows/ci.yml/badge.svg)](https://github.com/REKOL08/datosco/actions/workflows/ci.yml)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)

**Generador de datos de prueba realistas con formato colombiano.** Cédulas con longitudes reales, NIT con dígito
de verificación válido (algoritmo de la DIAN), departamentos y municipios con código DIVIPOLA, celulares y fijos
con el indicativo 60X que corresponde al departamento, direcciones tipo *Calle 45 # 12-34* y precios en pesos.

Lo más útil: **le das tu archivo `CREATE TABLE` y te devuelve los `INSERT` listos**, en el orden correcto y
respetando llaves primarias, llaves foráneas, `UNIQUE`, `NOT NULL` y longitudes de `VARCHAR`. Sin dependencias.

## Instalación

```bash
pip install git+https://github.com/REKOL08/datosco@v0.1.0
```

## Desde un esquema SQL

```sql
-- esquema.sql
CREATE TABLE clientes (
    id INTEGER PRIMARY KEY,
    cedula VARCHAR(10) NOT NULL UNIQUE,
    nombres VARCHAR(60) NOT NULL,
    email VARCHAR(120),
    ciudad VARCHAR(40)
);
CREATE TABLE pedidos (
    id INTEGER PRIMARY KEY,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id),
    total NUMERIC(12,2),
    fecha DATE
);
```

```bash
datosco esquema esquema.sql -n 100 -t pedidos=500 -s 42 -o seed.sql
datosco esquema esquema.sql -f csv -o datos/          # un CSV por tabla
datosco esquema esquema.sql -f json -d mysql
```

```sql
INSERT INTO "clientes" ("id", "cedula", "nombres", "email", "ciudad") VALUES
  (1, '1113740630', 'Isabella Alejandra', 'isabella.rojas500@example.com', 'Arauca'),
  ...
INSERT INTO "pedidos" ("id", "cliente_id", "total", "fecha") VALUES
  (1, 3, 263600, '2024-09-24'),
  ...
```

Cómo decide qué poner en cada columna:

- **Llaves**: las PK enteras se numeran 1..n; las FK toman valores existentes de la tabla padre; las tablas se
  generan en orden topológico (detecta ciclos) y las auto-referencias apuntan a filas anteriores.
- **Por nombre de columna**: `cedula`, `nit`, `nombres`, `apellidos`, `email`, `celular`, `telefono`, `direccion`,
  `barrio`, `ciudad`/`municipio`, `codigo_municipio`, `departamento`, `placa`, `precio`/`total`, `fecha`, `creado_en`...
- **Filas coherentes**: las columnas de persona de una misma fila salen de la misma persona: el email coincide
  con el nombre y el teléfono fijo tiene el indicativo del departamento de la ciudad.
- **Valores permitidos**: si la columna tiene `CHECK (col IN (...))` o es `ENUM(...)` de MySQL, solo usa esos valores.
- **Por tipo** cuando el nombre no dice nada: enteros, `NUMERIC(p,s)` dentro de su precisión, booleanos, fechas,
  `UUID` y texto.
- `--nulos 0.1` deja 10 % de `NULL` en columnas opcionales. `-s/--semilla` hace todo reproducible.

## Registros sueltos

```bash
datosco personas -n 5 -s 1            # JSON
datosco empresas -n 20 -f csv
datosco personas -n 100000 -f jsonl > personas.jsonl   # un objeto por línea
datosco personas -n 50 -f sql --tabla usuarios -d sqlite
datosco nit 800197268                 # DV 4  ->  800.197.268-4
datosco nit 900123456-1               # válido / inválido (código de salida 0/1)
datosco departamentos                 # catálogo DIVIPOLA incluido (--json)
```

### Como librería

```python
from datosco import Generador, parse_esquema, generar_filas, a_sql, validar_nit

g = Generador(semilla=7)
g.persona()      # dict con documento, nombres, email, celular, dirección, municipio...
g.empresa()      # razón social y NIT con DV válido
validar_nit("800.197.268-4")   # True

tablas = parse_esquema(open("esquema.sql", encoding="utf-8").read())
print(a_sql(generar_filas(tablas, {"clientes": 50, "pedidos": 200}, semilla=1)))
```

## Datos y responsabilidad

- Todo es **ficticio**: nombres y documentos se combinan al azar. Los correos usan los dominios reservados
  `example.com/org/net` (RFC 2606), así que nunca llegan a nadie.
- El catálogo geográfico es un **subconjunto** de DIVIPOLA (capitales y algunos municipios grandes). Para la lista
  oficial completa consulta DIVIPOLA en el sitio del DANE.
- Los indicativos fijos siguen el plan de numeración nacional vigente desde 2021 (601–608).
- El parser de `CREATE TABLE` cubre lo habitual (PostgreSQL, MySQL, SQLite); solo entiende `CHECK` de la forma
  `col IN (...)` y no evalúa tipos personalizados.

## Desarrollo

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
```

---

## English summary

**datosco** generates realistic fake data with Colombian formats: national ID numbers, NIT tax IDs with a valid
DIAN check digit, DANE/DIVIPOLA department and municipality codes, mobile and landline numbers with the right
area code, addresses and COP prices. Feed it your `CREATE TABLE` file and it outputs ready-to-load `INSERT`s
(or CSV/JSON) that respect primary keys, foreign keys, `UNIQUE`, `NOT NULL` and column lengths, with
per-row coherent person data and reproducible seeds. Zero dependencies, MIT licensed.
