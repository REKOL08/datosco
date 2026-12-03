"""datosco: generador de datos de prueba realistas con formato colombiano."""

__version__ = "0.1.0"

from .documentos import digito_verificacion, formatear_nit, validar_nit
from .esquema import a_json, a_sql, generar_filas, parse_esquema
from .generador import Generador

__all__ = [
           "Generador",
           "__version__",
           "a_json",
           "a_sql",
           "digito_verificacion",
           "formatear_nit",
           "generar_filas",
           "parse_esquema",
           "validar_nit",
]
