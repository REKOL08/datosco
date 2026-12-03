import json
import sqlite3

from datosco.cli import main
from tests.test_esquema import ESQUEMA


def test_personas_json(capsys):
    assert main(["personas", "-n", "3", "-s", "1"]) == 0
    assert len(json.loads(capsys.readouterr().out)["personas"]) == 3


def test_empresas_csv_y_sql(capsys):
    assert main(["empresas", "-n", "2", "-f", "csv"]) == 0
    assert capsys.readouterr().out.startswith("nit,razon_social")
    assert main(["personas", "-n", "2", "-f", "sql", "--tabla", "gente"]) == 0
    assert 'INSERT INTO "gente"' in capsys.readouterr().out


def test_jsonl(capsys):
    assert main(["empresas", "-n", "4", "-f", "jsonl", "-s", "2"]) == 0
    lineas = capsys.readouterr().out.strip().splitlines()
    assert len(lineas) == 4
    assert all("nit" in json.loads(linea) for linea in lineas)


def test_nit(capsys):
    assert main(["nit", "800197268"]) == 0
    assert "800.197.268-4" in capsys.readouterr().out
    assert main(["nit", "800197268-4"]) == 0
    assert main(["nit", "800197268-1"]) == 1


def test_esquema_sql_csv_json(tmp_path, capsys):
    f = tmp_path / "esquema.sql"
    f.write_text(ESQUEMA, encoding="utf-8")
    out = tmp_path / "seed.sql"
    assert main(["esquema", str(f), "-n", "5", "-t", "pedidos=20", "-d", "sqlite", "-o", str(out), "-s", "9"]) == 0
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(ESQUEMA)
    conn.executescript(out.read_text(encoding="utf-8"))
    assert conn.execute("SELECT count(*) FROM pedidos").fetchone()[0] == 20
    assert main(["esquema", str(f), "-f", "csv", "-o", str(tmp_path / "csv")]) == 0
    assert (tmp_path / "csv" / "clientes.csv").exists()
    capsys.readouterr()
    assert main(["esquema", str(f), "-f", "json", "-n", "2"]) == 0
    assert "clientes" in json.loads(capsys.readouterr().out)


def test_errores(tmp_path, capsys):
    vacio = tmp_path / "v.sql"
    vacio.write_text("SELECT 1;", encoding="utf-8")
    assert main(["esquema", str(vacio)]) == 2
    assert main(["esquema", str(tmp_path / "no.sql")]) == 2
    assert main(["esquema", str(vacio), "-t", "malo"]) == 2


def test_departamentos(capsys):
    assert main(["departamentos"]) == 0
    assert "Medellín (05001)" in capsys.readouterr().out
    assert main(["departamentos", "--json"]) == 0
    assert len(json.loads(capsys.readouterr().out)) == 33
