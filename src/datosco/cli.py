"""CLI de datosco."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .data import DEPARTAMENTOS
from .documentos import digito_verificacion, formatear_nit, validar_nit
from .esquema import a_csv, a_json, a_sql, escribir_csv, generar_filas, parse_esquema
from .generador import Generador


def _filas_por_tabla(valores: list[str]) -> dict[str, int]:
    out = {}
    for v in valores:
        tabla, _, n = v.partition("=")
        if not n.isdigit():
            raise ValueError(f"Usa tabla=numero, no {v!r}")
        out[tabla] = int(n)
    return out


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="datosco", description="Datos de prueba realistas con formato colombiano.")
    p.add_argument("-V", "--version", action="version", version=f"datosco {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    for nombre, ayuda in (("personas", "Genera personas"), ("empresas", "Genera empresas con NIT válido")):
        sp = sub.add_parser(nombre, help=ayuda)
        sp.add_argument("-n", type=int, default=10, help="Cantidad de registros")
        sp.add_argument("-f", "--formato", choices=["json", "jsonl", "csv", "sql"], default="json",
                        help="jsonl: un objeto JSON por línea, ideal para streaming o para cargar en lotes")
        sp.add_argument("-s", "--semilla", type=int, help="Semilla para resultados reproducibles")
        sp.add_argument("--tabla", default=nombre, help="Nombre de tabla para el formato sql")
        sp.add_argument("-d", "--dialecto", choices=["postgres", "mysql", "sqlite"], default="postgres")

    e = sub.add_parser("esquema", help="Genera datos a partir de un archivo con CREATE TABLE")
    e.add_argument("archivo", type=Path)
    e.add_argument("-n", "--filas", type=int, default=10, help="Filas por tabla")
    e.add_argument("-t", "--filas-tabla", action="append", default=[], metavar="TABLA=N",
                   help="Filas para una tabla específica (repetible)")
    e.add_argument("-f", "--formato", choices=["sql", "json", "csv"], default="sql")
    e.add_argument("-d", "--dialecto", choices=["postgres", "mysql", "sqlite"], default="postgres")
    e.add_argument("-s", "--semilla", type=int)
    e.add_argument("--nulos", type=float, default=0.0, help="Probabilidad de NULL en columnas opcionales (0-1)")
    e.add_argument("-o", "--salida", type=Path, help="Archivo (sql/json) o carpeta (csv)")

    dp = sub.add_parser("departamentos", help="Lista el catálogo DIVIPOLA incluido")
    dp.add_argument("--json", action="store_true")

    n = sub.add_parser("nit", help="Calcula o valida el dígito de verificación de un NIT")
    n.add_argument("valor", help="NIT sin DV (calcula) o con DV como 800197268-4 (valida)")
    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = _parser().parse_args(argv)
    try:
        if args.cmd in ("personas", "empresas"):
            g = Generador(args.semilla)
            fn = g.persona if args.cmd == "personas" else g.empresa
            filas = [fn() for _ in range(args.n)]
            if args.formato == "json":
                print(a_json({args.tabla: filas}))
            elif args.formato == "jsonl":
                for fila in filas:
                    sys.stdout.write(json.dumps(fila, ensure_ascii=False) + "\n")
            elif args.formato == "csv":
                sys.stdout.write(a_csv(filas))
            else:
                sys.stdout.write(a_sql({args.tabla: filas}, args.dialecto))
            return 0

        if args.cmd == "departamentos":
            if args.json:
                print(json.dumps([{"codigo": c, "nombre": n, "indicativo": ind,
                                   "municipios": [{"codigo": mc, "nombre": mn} for mc, mn in munis]}
                                  for c, (n, ind, munis) in DEPARTAMENTOS.items()], ensure_ascii=False, indent=2))
            else:
                for c, (n, ind, munis) in DEPARTAMENTOS.items():
                    print(f"{c}  {n:<30} {ind}  " + ", ".join(f"{mn} ({mc})" for mc, mn in munis))
            return 0

        if args.cmd == "nit":
            if "-" in args.valor:
                ok = validar_nit(args.valor)
                print("válido" if ok else "inválido")
                return 0 if ok else 1
            print(f"DV {digito_verificacion(args.valor)}  ->  {formatear_nit(args.valor)}")
            return 0

        tablas = parse_esquema(args.archivo.read_text(encoding="utf-8"))
        if not tablas:
            raise ValueError(f"No se encontraron sentencias CREATE TABLE en {args.archivo}")
        filas_cfg: int | dict[str, int] = args.filas
        if args.filas_tabla:
            filas_cfg = {t: args.filas for t in tablas} | _filas_por_tabla(args.filas_tabla)
        datos = generar_filas(tablas, filas_cfg, args.semilla, args.nulos)
        if args.formato == "csv":
            carpeta = args.salida or Path("datos_csv")
            for ruta in escribir_csv(datos, carpeta):
                print(ruta)
            return 0
        texto = a_sql(datos, args.dialecto) if args.formato == "sql" else a_json(datos)
        if args.salida:
            args.salida.write_text(texto, encoding="utf-8")
        else:
            sys.stdout.write(texto)
        return 0
    except (ValueError, KeyError, OSError) as exc:
        print(f"datosco: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
