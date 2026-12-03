"""Catálogos usados por el generador.

Departamentos y capitales con sus códigos DIVIPOLA (DANE). Es un subconjunto: las capitales
departamentales y algunos municipios grandes. Para datos oficiales completos consulta DIVIPOLA en
el sitio del DANE. Los indicativos fijos siguen el plan de numeración nacional de 2021 (60X).
"""

from __future__ import annotations

# código DANE del departamento -> (nombre, indicativo fijo, [(código municipio, nombre), ...])
DEPARTAMENTOS: dict[str, tuple[str, str, list[tuple[str, str]]]] = {
    "05": ("Antioquia", "604", [("05001", "Medellín")]),
    "08": ("Atlántico", "605", [("08001", "Barranquilla")]),
    "11": ("Bogotá, D.C.", "601", [("11001", "Bogotá, D.C.")]),
    "13": ("Bolívar", "605", [("13001", "Cartagena de Indias")]),
    "15": ("Boyacá", "608", [("15001", "Tunja")]),
    "17": ("Caldas", "606", [("17001", "Manizales")]),
    "18": ("Caquetá", "608", [("18001", "Florencia")]),
    "19": ("Cauca", "602", [("19001", "Popayán")]),
    "20": ("Cesar", "605", [("20001", "Valledupar")]),
    "23": ("Córdoba", "604", [("23001", "Montería")]),
    "25": ("Cundinamarca", "601", [("25754", "Soacha"), ("25175", "Chía"), ("25899", "Zipaquirá"),
                                    ("25290", "Fusagasugá")]),
    "27": ("Chocó", "604", [("27001", "Quibdó")]),
    "41": ("Huila", "608", [("41001", "Neiva")]),
    "44": ("La Guajira", "605", [("44001", "Riohacha")]),
    "47": ("Magdalena", "605", [("47001", "Santa Marta")]),
    "50": ("Meta", "608", [("50001", "Villavicencio")]),
    "52": ("Nariño", "602", [("52001", "Pasto")]),
    "54": ("Norte de Santander", "607", [("54001", "Cúcuta")]),
    "63": ("Quindío", "606", [("63001", "Armenia")]),
    "66": ("Risaralda", "606", [("66001", "Pereira")]),
    "68": ("Santander", "607", [("68001", "Bucaramanga")]),
    "70": ("Sucre", "605", [("70001", "Sincelejo")]),
    "73": ("Tolima", "608", [("73001", "Ibagué")]),
    "76": ("Valle del Cauca", "602", [("76001", "Cali")]),
    "81": ("Arauca", "607", [("81001", "Arauca")]),
    "85": ("Casanare", "608", [("85001", "Yopal")]),
    "86": ("Putumayo", "608", [("86001", "Mocoa")]),
    "88": ("Archipiélago de San Andrés, Providencia y Santa Catalina", "605", [("88001", "San Andrés")]),
    "91": ("Amazonas", "608", [("91001", "Leticia")]),
    "94": ("Guainía", "608", [("94001", "Inírida")]),
    "95": ("Guaviare", "608", [("95001", "San José del Guaviare")]),
    "97": ("Vaupés", "608", [("97001", "Mitú")]),
    "99": ("Vichada", "608", [("99001", "Puerto Carreño")]),
}

# Peso aproximado para que las ciudades grandes salgan más seguido.
PESO_DEPARTAMENTO = {"11": 16, "05": 13, "76": 9, "08": 5, "25": 6, "68": 4, "13": 4}

NOMBRES_F = [
    "María", "Luisa", "Ana", "Laura", "Valentina", "Daniela", "Camila", "Sofía", "Isabella", "Mariana",
    "Gabriela", "Natalia", "Paula", "Juliana", "Carolina", "Andrea", "Diana", "Sandra", "Claudia", "Paola",
    "Luz", "Marta", "Gloria", "Ángela", "Catalina", "Alejandra", "Manuela", "Salomé", "Sara", "Lina",
]
NOMBRES_M = [
    "Juan", "José", "Carlos", "Luis", "Andrés", "Santiago", "Sebastián", "Alejandro", "Diego", "David",
    "Felipe", "Daniel", "Jorge", "Óscar", "Miguel", "Camilo", "Esteban", "Nicolás", "Mateo", "Samuel",
    "Julián", "Ricardo", "Fernando", "Jaime", "Hernán", "Mauricio", "Fabián", "Iván", "Cristian", "Javier",
]
APELLIDOS = [
    "Rodríguez", "Gómez", "González", "Martínez", "García", "López", "Hernández", "Sánchez", "Ramírez", "Pérez",
    "Díaz", "Muñoz", "Rojas", "Moreno", "Jiménez", "Vargas", "Castro", "Gutiérrez", "Ortiz", "Álvarez",
    "Torres", "Suárez", "Ruiz", "Romero", "Herrera", "Valencia", "Quintero", "Restrepo", "Ospina", "Cárdenas",
    "Mejía", "Castaño", "Giraldo", "Zapata", "Arango", "Salazar", "Cardona", "Patiño", "Mosquera", "Ríos",
]

VIAS = ["Calle", "Carrera", "Avenida Calle", "Avenida Carrera", "Diagonal", "Transversal"]
COMPLEMENTOS = ["Apto", "Casa", "Oficina", "Local", "Torre 1 Apto", "Torre 2 Apto", "Interior"]
BARRIOS = ["Centro", "La Esperanza", "San José", "Villa del Río", "El Prado", "Las Palmas", "Santa Fe",
           "La Floresta", "Los Alpes", "El Rosal", "Bellavista", "La Castellana"]

PREFIJOS_CELULAR = [str(p) for p in (*range(300, 306), *range(310, 325), 350, 351)]

TIPOS_EMPRESA = ["Inversiones", "Comercializadora", "Distribuidora", "Soluciones", "Servicios",
                 "Tecnologías", "Constructora", "Transportes", "Alimentos", "Consultores"]
NOMBRES_EMPRESA = ["del Valle", "La Montaña", "Río Claro", "Cafetera", "del Caribe", "Los Andes Verdes",
                   "Sol Naciente", "El Cóndor", "Horizonte", "La Ceiba", "Nueva Era", "Tres Cordilleras"]
SOCIEDADES = ["S.A.S.", "S.A.S.", "S.A.S.", "S.A.", "Ltda."]

DOMINIOS = ["example.com", "example.org", "example.net"]  # reservados para documentación (RFC 2606)

PRODUCTOS = ["Café de origen 500 g", "Panela orgánica", "Arepa de maíz x5", "Chocolate de mesa", "Bocadillo veleño",
             "Queso campesino", "Aguacate Hass", "Mango Tommy", "Lulo kg", "Guayaba kg", "Arroz 1 kg", "Fríjol cargamanto"]
