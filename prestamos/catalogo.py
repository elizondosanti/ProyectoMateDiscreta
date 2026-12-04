"""Catálogo de tipos de proyecto, perfiles de riesgo e hitos por etapa."""

from __future__ import annotations

from copy import deepcopy
import unicodedata

from .logica import PROPOSICIONES

# --------------------------------------------------------- perfiles de riesgo
# tasa_base: % anual. cobertura_min: garantía / monto del préstamo.
PERFILES = {
    "bajo": {
        "nombre": "Bajo", "tasa_base": 8.50, "cobertura_min": 0.30,
        "pct_max_etapa": 40, "pct_max_primera": 20, "retencion_final_min": 5,
        "etapas_min": 3, "etapas_max": 8,
    },
    "medio": {
        "nombre": "Medio", "tasa_base": 10.00, "cobertura_min": 0.40,
        "pct_max_etapa": 35, "pct_max_primera": 20, "retencion_final_min": 5,
        "etapas_min": 3, "etapas_max": 10,
    },
    "alto": {
        "nombre": "Alto", "tasa_base": 11.75, "cobertura_min": 0.55,
        "pct_max_etapa": 30, "pct_max_primera": 15, "retencion_final_min": 8,
        "etapas_min": 4, "etapas_max": 12,
    },
    "muy_alto": {
        "nombre": "Muy alto", "tasa_base": 13.50, "cobertura_min": 0.70,
        "pct_max_etapa": 30, "pct_max_primera": 12, "retencion_final_min": 10,
        "etapas_min": 5, "etapas_max": 12,
    },
}

PCT_MIN_ETAPA = 5  # ninguna etapa puede liberar menos del 5 %
TASA_MIN, TASA_MAX = 6.0, 22.0

# ----------------------------------------------------- plantillas de etapas
# (nombre, % de fondos, días de ejecución)
ARQUETIPOS = {
    "vivienda": [
        ("Permisos y diseño", 10, 45), ("Cimientos", 20, 40), ("Obra gris", 30, 90),
        ("Techos e instalaciones", 20, 60), ("Obra fina y acabados", 20, 60),
    ],
    "edificio_alto": [
        ("Permisos y estudios", 5, 90), ("Excavación y cimentación", 15, 120),
        ("Estructura (obra gris)", 30, 300), ("Fachada y cerramientos", 15, 120),
        ("Instalaciones electromecánicas", 15, 120), ("Obra fina y acabados", 10, 150),
        ("Entrega y recepción", 10, 60),
    ],
    "comercial": [
        ("Permisos y diseño", 10, 45), ("Cimientos", 20, 45), ("Estructura (obra gris)", 30, 90),
        ("Instalaciones", 20, 60), ("Acabados y equipamiento", 20, 60),
    ],
    "industrial": [
        ("Permisos y estudios de suelo", 8, 45), ("Movimiento de tierras", 12, 30),
        ("Cimentación y losa", 20, 45), ("Estructura metálica", 25, 60),
        ("Cerramientos y techos", 15, 45), ("Instalaciones industriales", 10, 45),
        ("Entrega y recepción", 10, 20),
    ],
    "institucional": [
        ("Permisos y diseño", 8, 60), ("Cimientos", 17, 60), ("Estructura (obra gris)", 30, 150),
        ("Instalaciones especiales", 20, 90), ("Obra fina y acabados", 15, 90),
        ("Equipamiento y entrega", 10, 45),
    ],
    "remodelacion": [
        ("Diseño y permisos", 15, 30), ("Demolición y preparación", 20, 20),
        ("Obra de remodelación", 35, 60), ("Acabados y entrega", 30, 30),
    ],
    "modular": [
        ("Permisos y diseño", 10, 30), ("Cimentación", 20, 20), ("Fabricación de módulos", 35, 60),
        ("Montaje en sitio", 20, 20), ("Conexiones y entrega", 15, 20),
    ],
    "urbanizacion": [
        ("Permisos y diseño de sitio", 10, 120), ("Movimiento de tierras", 20, 90),
        ("Infraestructura vial", 25, 120), ("Redes de servicios", 25, 120),
        ("Entrega de lotes", 20, 60),
    ],
    "energia": [
        ("Permisos y estudios", 10, 90), ("Obra civil", 20, 60), ("Adquisición de equipos", 30, 90),
        ("Montaje", 25, 60), ("Conexión y puesta en marcha", 15, 45),
    ],
    "agro": [
        ("Permisos", 10, 30), ("Preparación del terreno", 20, 30), ("Estructura", 35, 60),
        ("Sistemas (riego, climatización)", 20, 30), ("Entrega", 15, 20),
    ],
}

# ------------------------------------------------------------ tipos de proyecto
# id, nombre, categoría, arquetipo, perfil, monto mín, monto máx (USD),
# factor de duración, plazo máximo del préstamo (años)
_TIPOS = [
    # Residencial
    ("casa", "Casa unifamiliar", "Residencial", "vivienda", "bajo", 20_000, 600_000, 1.0, 30),
    ("casa_interes_social", "Vivienda de interés social", "Residencial", "vivienda", "bajo", 10_000, 120_000, 0.8, 30),
    ("casa_campo", "Casa de campo / rural", "Residencial", "vivienda", "medio", 20_000, 500_000, 1.1, 25),
    ("casa_lujo", "Residencia de lujo", "Residencial", "vivienda", "medio", 300_000, 5_000_000, 1.5, 25),
    ("duplex", "Dúplex / casas adosadas (townhouses)", "Residencial", "vivienda", "bajo", 60_000, 1_200_000, 1.2, 30),
    ("condominio_horizontal", "Condominio horizontal", "Residencial", "urbanizacion", "medio", 500_000, 15_000_000, 1.2, 25),
    ("edificio_apartamentos", "Edificio de apartamentos (≤ 5 pisos)", "Residencial", "edificio_alto", "medio", 400_000, 12_000_000, 0.6, 25),
    ("torre_apartamentos", "Torre de apartamentos (gran altura)", "Residencial", "edificio_alto", "alto", 3_000_000, 120_000_000, 1.0, 25),
    ("remodelacion_vivienda", "Remodelación / ampliación de vivienda", "Residencial", "remodelacion", "bajo", 5_000, 250_000, 1.0, 15),
    ("vivienda_modular", "Vivienda modular / prefabricada", "Residencial", "modular", "bajo", 15_000, 400_000, 1.0, 25),
    ("residencia_estudiantil", "Residencia estudiantil", "Residencial", "edificio_alto", "medio", 1_000_000, 25_000_000, 0.7, 20),
    ("residencia_adultos_mayores", "Residencia para adultos mayores", "Residencial", "institucional", "medio", 500_000, 20_000_000, 1.0, 20),
    # Comercial
    ("local_comercial", "Local comercial", "Comercial", "comercial", "medio", 30_000, 1_500_000, 0.8, 20),
    ("plaza_comercial", "Plaza comercial (strip mall)", "Comercial", "comercial", "medio", 500_000, 15_000_000, 1.3, 20),
    ("centro_comercial", "Centro comercial (mall)", "Comercial", "edificio_alto", "alto", 5_000_000, 150_000_000, 1.1, 20),
    ("edificio_oficinas", "Edificio de oficinas", "Comercial", "edificio_alto", "medio", 1_000_000, 80_000_000, 0.9, 20),
    ("coworking", "Espacio de coworking", "Comercial", "remodelacion", "medio", 50_000, 2_000_000, 1.2, 15),
    ("supermercado", "Supermercado", "Comercial", "comercial", "medio", 500_000, 15_000_000, 1.2, 20),
    ("restaurante", "Restaurante / cafetería", "Comercial", "comercial", "alto", 50_000, 2_000_000, 0.7, 15),
    ("hotel", "Hotel urbano", "Comercial", "edificio_alto", "alto", 2_000_000, 100_000_000, 1.0, 25),
    ("hotel_boutique", "Hotel boutique / hostal", "Comercial", "institucional", "alto", 300_000, 10_000_000, 0.8, 20),
    ("resort", "Resort turístico", "Comercial", "urbanizacion", "muy_alto", 5_000_000, 200_000_000, 1.5, 25),
    ("uso_mixto", "Desarrollo de uso mixto (residencial + comercial)", "Comercial", "edificio_alto", "alto", 3_000_000, 150_000_000, 1.1, 25),
    ("estacion_servicio", "Estación de servicio (gasolinera)", "Comercial", "comercial", "alto", 300_000, 5_000_000, 0.9, 15),
    ("concesionario", "Concesionario / sala de exhibición", "Comercial", "comercial", "medio", 300_000, 10_000_000, 1.0, 20),
    ("parqueo", "Edificio de parqueos", "Comercial", "edificio_alto", "medio", 500_000, 30_000_000, 0.7, 20),
    # Industrial y logístico
    ("bodega", "Bodega / almacén", "Industrial", "industrial", "bajo", 100_000, 10_000_000, 0.8, 20),
    ("nave_industrial", "Nave industrial / fábrica", "Industrial", "industrial", "medio", 500_000, 50_000_000, 1.0, 20),
    ("centro_logistico", "Centro logístico / de distribución", "Industrial", "industrial", "medio", 2_000_000, 80_000_000, 1.2, 20),
    ("parque_industrial", "Parque industrial", "Industrial", "urbanizacion", "alto", 5_000_000, 200_000_000, 1.5, 25),
    ("centro_datos", "Centro de datos (data center)", "Industrial", "industrial", "alto", 5_000_000, 300_000_000, 1.3, 20),
    ("frigorifico", "Frigorífico / cámara de refrigeración", "Industrial", "industrial", "medio", 300_000, 20_000_000, 0.9, 20),
    ("planta_agroindustrial", "Planta agroindustrial", "Industrial", "industrial", "alto", 500_000, 40_000_000, 1.1, 20),
    ("planta_tratamiento", "Planta de tratamiento de aguas", "Industrial", "energia", "alto", 1_000_000, 50_000_000, 1.2, 25),
    # Institucional y servicios
    ("clinica", "Clínica / consultorios médicos", "Institucional", "institucional", "medio", 200_000, 15_000_000, 0.8, 20),
    ("hospital", "Hospital", "Institucional", "institucional", "alto", 5_000_000, 250_000_000, 1.6, 25),
    ("escuela", "Centro educativo / escuela", "Institucional", "institucional", "bajo", 300_000, 20_000_000, 1.0, 25),
    ("campus", "Campus universitario", "Institucional", "institucional", "medio", 5_000_000, 200_000_000, 1.5, 25),
    ("guarderia", "Guardería / centro infantil", "Institucional", "institucional", "bajo", 100_000, 3_000_000, 0.6, 20),
    ("templo", "Iglesia / templo", "Institucional", "institucional", "medio", 100_000, 10_000_000, 0.9, 20),
    ("centro_deportivo", "Centro deportivo / gimnasio", "Institucional", "comercial", "medio", 200_000, 30_000_000, 1.1, 20),
    ("centro_eventos", "Centro de eventos / auditorio", "Institucional", "institucional", "alto", 500_000, 50_000_000, 1.1, 20),
    ("laboratorio", "Laboratorio", "Institucional", "institucional", "alto", 500_000, 40_000_000, 1.0, 20),
    # Turismo y agro
    ("cabanas", "Cabañas turísticas / eco-lodge", "Turismo y agro", "vivienda", "alto", 50_000, 3_000_000, 0.9, 15),
    ("glamping", "Glamping", "Turismo y agro", "modular", "medio", 30_000, 1_500_000, 0.7, 10),
    ("invernadero", "Invernadero", "Turismo y agro", "agro", "medio", 20_000, 3_000_000, 1.0, 15),
    ("granja", "Instalaciones agropecuarias (granja / finca)", "Turismo y agro", "agro", "medio", 30_000, 5_000_000, 1.2, 20),
    # Desarrollo de suelo e infraestructura
    ("lotificacion", "Urbanización / lotificación", "Infraestructura", "urbanizacion", "alto", 500_000, 50_000_000, 1.0, 20),
    ("parque_solar", "Parque solar / energía renovable", "Infraestructura", "energia", "medio", 500_000, 150_000_000, 1.0, 25),
    ("parque_eolico", "Parque eólico", "Infraestructura", "energia", "alto", 5_000_000, 300_000_000, 1.4, 25),
    ("marina", "Marina / muelle", "Infraestructura", "urbanizacion", "muy_alto", 2_000_000, 100_000_000, 1.3, 25),
    ("vial_privada", "Infraestructura vial privada", "Infraestructura", "urbanizacion", "alto", 500_000, 50_000_000, 0.9, 20),
]

TIPOS = {
    t[0]: {
        "id": t[0], "nombre": t[1], "categoria": t[2], "arquetipo": t[3], "perfil": t[4],
        "monto_min": t[5], "monto_max": t[6], "factor_duracion": t[7], "plazo_max_anios": t[8],    }
    for t in _TIPOS
}

# ---------------------------------------------------------- hitos por etapa
# Palabra clave en el nombre de la etapa -> (hito verificable, evidencias)
_HITOS = [
    ("permiso", "Permisos de construcción aprobados y registrados",
     ["Oráculo: consulta al registro municipal de permisos", "IA: verificación documental de planos aprobados"]),
    ("diseño", "Planos arquitectónicos y estructurales aprobados",
     ["Oráculo: firma digital del colegio profesional", "IA: revisión de consistencia de planos"]),
    ("estudio", "Estudios técnicos (suelos, impacto ambiental) entregados",
     ["Oráculo: registro del ente ambiental", "IA: análisis de informes técnicos"]),
    ("excavación", "Excavación a la profundidad indicada en planos",
     ["Dron: levantamiento topográfico 3D", "IA: comparación volumen excavado vs. diseño"]),
    ("tierra", "Terreno nivelado y compactado según diseño",
     ["Dron: modelo digital del terreno", "IoT: sensores de compactación"]),
    ("terreno", "Terreno preparado y delimitado",
     ["Dron: fotogrametría del sitio", "IA: verificación de linderos"]),
    ("ciment", "Cimientos colados y curados según plano estructural",
     ["IA: análisis de fotografías de armado y colado", "IoT: sensores de curado del concreto"]),
    ("losa", "Losa de piso terminada y nivelada",
     ["IoT: sensores de nivel y curado", "IA: análisis fotográfico"]),
    ("estructura", "Estructura levantada al 100 % del diseño",
     ["Dron: escaneo LiDAR de la estructura", "IA: comparación con el modelo BIM"]),
    ("obra gris", "Paredes y estructura (obra gris) completas",
     ["Cámaras en sitio + IA: avance de mampostería", "Dron: escaneo 3D"]),
    ("techo", "Cubierta de techo instalada",
     ["Dron: inspección aérea de la cubierta", "IA: detección de faltantes"]),
    ("fachada", "Fachada y cerramientos instalados",
     ["Dron: inspección de fachada", "IA: comparación con renders aprobados"]),
    ("cerramiento", "Cerramientos perimetrales instalados",
     ["Dron: inspección perimetral", "IA: análisis fotográfico"]),
    ("instalacion", "Instalaciones eléctricas, mecánicas y sanitarias probadas",
     ["IoT: medidores de presión y continuidad eléctrica", "Oráculo: certificado de la compañía eléctrica"]),
    ("sistema", "Sistemas instalados y en operación de prueba",
     ["IoT: telemetría de operación", "IA: análisis de registros"]),
    ("acabado", "Acabados finales (pisos, pintura, carpintería) completos",
     ["IA: inspección fotográfica habitación por habitación", "Inspección humana de respaldo"]),
    ("obra fina", "Obra fina completada",
     ["IA: inspección fotográfica", "Inspección humana de respaldo"]),
    ("fabricación", "Módulos fabricados y certificados en planta",
     ["Oráculo: certificado de calidad del fabricante", "IoT: trazabilidad RFID de módulos"]),
    ("montaje", "Montaje completado en sitio",
     ["Dron: escaneo 3D", "IA: verificación de uniones"]),
    ("equipo", "Equipos adquiridos y recibidos en sitio",
     ["Oráculo: facturas y conocimientos de embarque en cadena", "IoT: etiquetas de rastreo"]),
    ("vial", "Vías pavimentadas según diseño",
     ["Dron: fotogrametría", "IoT: sensores de compactación de asfalto"]),
    ("redes", "Redes de agua, electricidad y drenaje conectadas",
     ["IoT: pruebas de presión y flujo", "Oráculo: aceptación de la empresa de servicios"]),
    ("conexión", "Conexión a la red y puesta en marcha",
     ["IoT: telemetría de producción", "Oráculo: aceptación del operador de red"]),
    ("demolición", "Demolición y retiro de escombros completados",
     ["Cámaras en sitio + IA", "Oráculo: comprobante de disposición de residuos"]),
    ("remodelación", "Obras de remodelación completadas",
     ["IA: comparación antes/después", "Inspección humana de respaldo"]),
    ("lote", "Lotes segregados e inscritos",
     ["Oráculo: registro catastral", "Dron: verificación de mojones"]),
    ("equipamiento", "Equipamiento instalado y probado",
     ["IoT: pruebas de funcionamiento", "Inspección humana de respaldo"]),
    ("entrega", "Recepción final y permiso de ocupación",
     ["Oráculo: permiso de habitabilidad municipal", "Inspección humana de respaldo"]),
]


def _normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")


def hito_para(nombre_etapa: str) -> dict:
    n = _normalizar(nombre_etapa)
    for clave, hito, evidencias in _HITOS:
        if _normalizar(clave) in n:
            return {"hito": hito, "evidencias": evidencias}
    return {
        "hito": f"Avance de «{nombre_etapa}» completado según el plan aprobado",
        "evidencias": ["IA: análisis fotográfico del avance", "Oráculo: consenso de 3 fuentes independientes"],
    }


def plantilla_etapas(tipo_id: str) -> list[dict]:
    tipo = TIPOS[tipo_id]
    factor = tipo["factor_duracion"]
    return [
        {"nombre": n, "porcentaje": p, "dias": max(10, round(d * factor))}
        for n, p, d in ARQUETIPOS[tipo["arquetipo"]]
    ]


def reglas_tipo(tipo_id: str) -> dict:
    tipo = deepcopy(TIPOS[tipo_id])
    tipo.update(PERFILES[tipo["perfil"]])
    tipo["perfil_nombre"] = PERFILES[tipo["perfil"]]["nombre"]
    return tipo


NOMBRES_ETAPA_SUGERIDOS = sorted({n for plantilla in ARQUETIPOS.values() for n, _, _ in plantilla})


def catalogo_publico() -> dict:
    categorias = {}
    for t in TIPOS.values():
        r = reglas_tipo(t["id"])
        categorias.setdefault(t["categoria"], []).append({
            "id": t["id"], "nombre": t["nombre"], "perfil": r["perfil_nombre"],
            "monto_min": r["monto_min"], "monto_max": r["monto_max"],
            "etapas_min": r["etapas_min"], "etapas_max": r["etapas_max"],
            "pct_max_etapa": r["pct_max_etapa"], "pct_max_primera": r["pct_max_primera"],
            "retencion_final_min": r["retencion_final_min"], "cobertura_min": r["cobertura_min"],
            "plazo_max_anios": r["plazo_max_anios"], "tasa_base": r["tasa_base"],
            "plantilla": plantilla_etapas(t["id"]),
        })
    return {
        # Lista (no dict) para conservar el orden: JSON ordena las claves alfabéticamente.
        "categorias": [{"nombre": c, "tipos": tipos} for c, tipos in categorias.items()],
        "proposiciones": PROPOSICIONES,
        "nombres_etapa": NOMBRES_ETAPA_SUGERIDOS,
        "pct_min_etapa": PCT_MIN_ETAPA,
    }
