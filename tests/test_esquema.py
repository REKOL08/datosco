import sqlite3

import pytest

from datosco import a_sql, generar_filas, parse_esquema, validar_nit
from datosco.esquema import a_json, generador_para, orden_topologico

ESQUEMA = """
-- tienda de ejemplo
CREATE TABLE pedidos (
    id INTEGER PRIMARY KEY,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id),
    proveedor_nit VARCHAR(15),
    fecha DATE NOT NULL,
    total NUMERIC(12,2) NOT NULL,
    pagado BOOLEAN DEFAULT FALSE
);
CREATE TABLE clientes (
    id INTEGER PRIMARY KEY,
    cedula VARCHAR(10) NOT NULL UNIQUE,
    nombres VARCHAR(60) NOT NULL,
    apellidos VARCHAR(60) NOT NULL,
    email VARCHAR(120) UNIQUE,
    celular CHAR(10),
    ciudad VARCHAR(40),
    creado_en TIMESTAMP
);
CREATE TABLE detalle (
    pedido_id INTEGER NOT NULL,
    producto VARCHAR(80) NOT NULL,
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    precio NUMERIC(10, 0) NOT NULL,
    PRIMARY KEY (pedido_id, producto),
    CONSTRAINT fk_det FOREIGN KEY (pedido_id) REFERENCES pedidos (id)
);
CREATE TABLE empleados (
    id INTEGER PRIMARY KEY,
    nombre_completo TEXT NOT NULL,
    jefe_id INTEGER REFERENCES empleados(id)
);
"""


def test_parser():
    t = parse_esquema(ESQUEMA)
    assert list(t) == ["pedidos", "clientes", "detalle", "empleados"]
    c = t["clientes"]
    assert c.columna("cedula").unique and c.columna("cedula").longitud == 10 and c.columna("cedula").not_null
    assert c.columna("id").autoincremento
    p = t["pedidos"]
    assert p.columna("cliente_id").referencia == ("clientes", "id")
    assert p.columna("total").precision == (12, 2)
    assert p.columna("pagado").tiene_default
    d = t["detalle"]
    assert d.columna("pedido_id").referencia == ("pedidos", "id") and d.columna("pedido_id").pk
    assert t["empleados"].columna("jefe_id").referencia == ("empleados", "id")


def test_orden_topologico():
    orden = orden_topologico(parse_esquema(ESQUEMA))
    assert orden.index("clientes") < orden.index("pedidos") < orden.index("detalle")


def test_ciclo_detectado():
    sql = "CREATE TABLE a (id INT PRIMARY KEY, b_id INT REFERENCES b(id)); CREATE TABLE b (id INT PRIMARY KEY, a_id INT REFERENCES a(id));"
    with pytest.raises(ValueError, match="circular"):
        orden_topologico(parse_esquema(sql))


def test_inferencia_por_nombre():
    t = parse_esquema(ESQUEMA)
    g_cedula = generador_para(t["clientes"].columna("cedula"))
    assert g_cedula.__name__ == "<lambda>"


def test_carga_en_sqlite_con_fk_activas():
    tablas = parse_esquema(ESQUEMA)
    datos = generar_filas(tablas, {"clientes": 30, "pedidos": 80, "detalle": 60, "empleados": 15}, semilla=11)
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(ESQUEMA)
    conn.executescript(a_sql(datos, dialecto="sqlite"))
    assert conn.execute("SELECT count(*) FROM clientes").fetchone()[0] == 30
    assert conn.execute("SELECT count(*) FROM pedidos").fetchone()[0] == 80
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    assert conn.execute("SELECT count(DISTINCT cedula) FROM clientes").fetchone()[0] == 30
    assert conn.execute("SELECT max(length(cedula)) FROM clientes").fetchone()[0] <= 10
    nits = [r[0] for r in conn.execute("SELECT proveedor_nit FROM pedidos")]
    assert all(validar_nit(n) for n in nits)
    assert conn.execute("SELECT min(cantidad) FROM detalle").fetchone()[0] >= 1


def test_reproducible():
    t = parse_esquema(ESQUEMA)
    assert a_json(generar_filas(t, 5, semilla=3)) == a_json(generar_filas(t, 5, semilla=3))


def test_nulos_opcionales():
    t = parse_esquema(ESQUEMA)
    datos = generar_filas(t, 50, semilla=1, prob_nulos=1.0)
    assert all(f["celular"] is None for f in datos["clientes"])
    assert all(f["nombres"] is not None for f in datos["clientes"])


def test_sql_postgres_y_mysql():
    t = parse_esquema("CREATE TABLE x (id SERIAL PRIMARY KEY, activo BOOLEAN, nota TEXT);")
    datos = {"x": [{"id": 1, "activo": True, "nota": "it's"}]}
    assert "TRUE" in a_sql(datos, "postgres") and "'it''s'" in a_sql(datos)
    assert a_sql(datos, "mysql").startswith("INSERT INTO `x`")
    assert generar_filas(t, 3)["x"][2]["id"] == 3


def test_check_in_y_enum_se_respetan():
    sql = """
    CREATE TABLE pedidos (
        id INTEGER PRIMARY KEY,
        estado VARCHAR(12) NOT NULL CHECK (estado IN ('nuevo', 'pagado', 'enviado')),
        prioridad INTEGER CHECK (prioridad IN (1, 2, 3)),
        canal ENUM('web','tienda','app') NOT NULL,
        nota TEXT,
        CONSTRAINT ck_nota CHECK (nota IN ('a''b', 'c'))
    );
    """
    t = parse_esquema(sql)["pedidos"]
    assert t.columna("estado").valores == ["nuevo", "pagado", "enviado"]
    assert t.columna("canal").valores == ["web", "tienda", "app"]
    assert t.columna("nota").valores == ["a'b", "c"]
    filas = generar_filas({"pedidos": t}, 60, semilla=2)["pedidos"]
    assert {f["estado"] for f in filas} <= {"nuevo", "pagado", "enviado"}
    assert {f["prioridad"] for f in filas} <= {1, 2, 3}
    assert {f["canal"] for f in filas} == {"web", "tienda", "app"}
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE pedidos (id INTEGER PRIMARY KEY, estado TEXT CHECK (estado IN ('nuevo','pagado','enviado')),"
                 " prioridad INTEGER CHECK (prioridad IN (1,2,3)), canal TEXT, nota TEXT CHECK (nota IN ('a''b','c')))")
    conn.executescript(a_sql({"pedidos": filas}, "sqlite"))  # la base valida los CHECK
    assert conn.execute("SELECT count(*) FROM pedidos").fetchone()[0] == 60


def test_fila_coherente():
    sql = ("CREATE TABLE p (id INTEGER PRIMARY KEY, nombres TEXT, apellidos TEXT, email TEXT, ciudad TEXT, "
           "departamento TEXT, telefono VARCHAR(10));")
    from datosco.data import DEPARTAMENTOS
    por_nombre = {v[0]: v for v in DEPARTAMENTOS.values()}
    for f in generar_filas(parse_esquema(sql), 40, semilla=8)["p"]:
        import unicodedata
        base = unicodedata.normalize("NFKD", f["nombres"].split()[0]).encode("ascii", "ignore").decode().lower()
        assert f["email"].startswith(base + ".")
        _, indicativo, municipios = por_nombre[f["departamento"]]
        assert f["ciudad"] in [m[1] for m in municipios]
        assert f["telefono"].startswith(indicativo)
