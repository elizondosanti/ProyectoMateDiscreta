"""Genera el Informe Técnico final (DOCX, formato APA 7) con cifras reales del evaluador."""
import os, re, sys
from docx import Document
from docx.shared import Pt, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from prestamos import evaluador, logica

IMG = os.path.join(RAIZ, "informe", "img")
SALIDA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "informe", "Informe_Tecnico_Final.docx")

# ------------------------------------------------------------- datos reales
def solicitud(etapas, tipo="casa"):
    return {"tipo": tipo, "monto": 150000, "plazo_anios": 20, "garantia": 60000,
            "etapas": [{"nombre": n, "porcentaje": p, "dias": d, "condicion": c} for n, p, d, c in etapas]}
DEF = "P ∧ R ∧ O ∧ C"
C1 = solicitud([("Permisos y diseño", 10, 45, DEF), ("Cimientos", 20, 40, DEF), ("Obra gris", 30, 90, DEF),
                ("Techos e instalaciones", 20, 60, DEF), ("Obra fina y acabados", 20, 60, DEF)])
C2 = solicitud([("Permisos y diseño", 10, 45, DEF), ("Cimientos", 20, 40, "P ∧ R ∧ ¬P"), ("Obra gris", 30, 90, DEF),
                ("Techos e instalaciones", 20, 60, DEF), ("Obra fina y acabados", 20, 60, DEF)])
C3 = solicitud([("Permisos y diseño", 50, 45, DEF), ("Cimientos", 30, 40, DEF), ("Obra fina y acabados", 30, 60, DEF)])
R1, R2, R3 = evaluador.evaluar(C1), evaluador.evaluar(C2), evaluador.evaluar(C3)
assert R1["estado"] == "APROBADO" and R2["estado"] == "RECHAZADO" and "AJUSTES" in R3["estado"].upper(), (R1["estado"], R2["estado"], R3["estado"])

def es(x, d=2):
    """Formato numérico en español: 1 273,39"""
    return f"{x:,.{d}f}".replace(",", "\u00a0").replace(".", ",")

# ---------------------------------------------------------------- documento
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for a in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, a, Inches(1))
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")

# número de página arriba a la derecha (APA 7)
hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
run = hp.add_run()
for t, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    if t:
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); run._r.append(e)
    else:
        e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt; run._r.append(e)
run.font.name = "Times New Roman"; run.font.size = Pt(12)

def fmt(p, espacio=2.0, sangria=True, align=None, antes=0, despues=0):
    pf = p.paragraph_format
    pf.line_spacing = espacio; pf.space_before = Pt(antes); pf.space_after = Pt(despues)
    if sangria: pf.first_line_indent = Inches(0.5)
    if align is not None: p.alignment = align
    return p

def runs(p, texto, negrita=False, cursiva=False, size=None, mono=False):
    """Soporta *cursiva* y **negrita** simples dentro del texto."""
    for parte in re.split(r"(\*\*.+?\*\*|\*.+?\*)", texto):
        if not parte: continue
        b, c, t = negrita, cursiva, parte
        if parte.startswith("**"): b, t = True, parte[2:-2]
        elif parte.startswith("*") and len(parte) > 2: c, t = True, parte[1:-1]
        r = p.add_run(t); r.bold = b; r.italic = c
        r.font.name = "Consolas" if mono else "Times New Roman"
        r._r.rPr.rFonts.set(qn("w:eastAsia"), r.font.name)
        if size: r.font.size = Pt(size)
    return p

def P(texto, **kw):
    return runs(fmt(doc.add_paragraph(), **kw), texto)

def H1(t):
    p = fmt(doc.add_paragraph(), sangria=False, align=WD_ALIGN_PARAGRAPH.CENTER); runs(p, t, negrita=True); p.paragraph_format.keep_with_next = True
def H2(t):
    p = fmt(doc.add_paragraph(), sangria=False, align=WD_ALIGN_PARAGRAPH.LEFT); runs(p, t, negrita=True); p.paragraph_format.keep_with_next = True
def H3(t):
    p = fmt(doc.add_paragraph(), sangria=False, align=WD_ALIGN_PARAGRAPH.LEFT); runs(p, t, negrita=True, cursiva=True); p.paragraph_format.keep_with_next = True
def salto(): doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

def bullets(items):
    for it in items:
        p = fmt(doc.add_paragraph(), sangria=False); p.paragraph_format.left_indent = Inches(0.75); p.paragraph_format.first_line_indent = Inches(-0.25)
        runs(p, "•  " + it)

def titulo_fig(num, titulo):
    p = fmt(doc.add_paragraph(), 1.0, sangria=False, despues=0); p.paragraph_format.keep_with_next = True
    runs(p, f"Figura {num}", negrita=True)
    p2 = fmt(doc.add_paragraph(), 1.0, sangria=False, despues=6); p2.paragraph_format.keep_with_next = True
    runs(p2, titulo, cursiva=True)
def figura(num, titulo, ruta, ancho=6.0, nota=None):
    titulo_fig(num, titulo)
    p = fmt(doc.add_paragraph(), 1.0, sangria=False, align=WD_ALIGN_PARAGRAPH.CENTER); p.add_run().add_picture(ruta, width=Inches(ancho))
    if nota: runs(fmt(doc.add_paragraph(), 1.0, sangria=False, despues=10), "*Nota.* " + nota, size=10)
    else: fmt(doc.add_paragraph(), 1.0, sangria=False)

def borde_tabla(t):
    tbl = t._tbl; pr = tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for lado in ("top", "bottom"):
        e = OxmlElement(f"w:{lado}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "8"); e.set(qn("w:color"), "000000"); b.append(e)
    pr.append(b)
def tabla(num, titulo, cab, filas, anchos=None, size=10, nota=None):
    titulo_fig_t = fmt(doc.add_paragraph(), 1.0, sangria=False); titulo_fig_t.paragraph_format.keep_with_next = True
    runs(titulo_fig_t, f"Tabla {num}", negrita=True)
    p2 = fmt(doc.add_paragraph(), 1.0, sangria=False, despues=6); p2.paragraph_format.keep_with_next = True; runs(p2, titulo, cursiva=True)
    t = doc.add_table(rows=1, cols=len(cab)); t.alignment = WD_TABLE_ALIGNMENT.CENTER; borde_tabla(t)
    for i, c in enumerate(cab):
        cel = t.rows[0].cells[i]; cel.text = ""; runs(cel.paragraphs[0], c, negrita=True, size=size)
        tcpr = cel._tc.get_or_add_tcPr(); bd = OxmlElement("w:tcBorders"); e = OxmlElement("w:bottom")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "6"); e.set(qn("w:color"), "000000"); bd.append(e); tcpr.append(bd)
    for f in filas:
        cells = t.add_row().cells
        for i, v in enumerate(f):
            cells[i].text = ""; runs(cells[i].paragraphs[0], str(v), size=size)
    for row in t.rows:
        for i, cel in enumerate(row.cells):
            for pp in cel.paragraphs: pp.paragraph_format.space_after = Pt(2); pp.paragraph_format.space_before = Pt(2); pp.paragraph_format.line_spacing = 1.0
            if anchos: cel.width = Inches(anchos[i])
    if nota: runs(fmt(doc.add_paragraph(), 1.0, sangria=False, antes=4, despues=10), "*Nota.* " + nota, size=10)
    else: fmt(doc.add_paragraph(), 1.0, sangria=False)

def codigo(texto, size=8.5):
    for linea in texto.splitlines():
        p = fmt(doc.add_paragraph(), 1.0, sangria=False); p.paragraph_format.left_indent = Inches(0.3)
        runs(p, linea if linea else " ", mono=True, size=size)
    fmt(doc.add_paragraph(), 1.0, sangria=False)

def tv(formula, vars_):
    f = logica.parsear(formula)
    t = logica.tabla_de_verdad(f)
    filas = [[("V" if fi["valores"][v] else "F") for v in t["variables"]] + [("V" if fi["resultado"] else "F")] for fi in t["filas"]]
    return t["variables"], filas, logica.clasificar(f)

def fila_tv(formula):
    v, filas, cl = tv(formula, None); return v + [formula], filas, cl

# =============================================================== PORTADA
for _ in range(3): fmt(doc.add_paragraph(), 2.0, sangria=False)
p = fmt(doc.add_paragraph(), 2.0, sangria=False, align=WD_ALIGN_PARAGRAPH.CENTER)
runs(p, "Sistema de verificación formal de contratos inteligentes para la administración de préstamos inmobiliarios por etapas", negrita=True)
fmt(doc.add_paragraph(), 2.0, sangria=False)
for linea in ("Josue David Angulo Frino y Santiago Elizondo Bello", "Escuela de Fundamentos, Universidad CENFOTEC",
              "FUN-03 Matemática Discreta I, Sección FCP0", "Lic. Rebeca Chaves Morales", "5 de diciembre de 2026"):
    runs(fmt(doc.add_paragraph(), 2.0, sangria=False, align=WD_ALIGN_PARAGRAPH.CENTER), linea)
salto()

# ============================================================ INTRODUCCIÓN
H1("Sistema de verificación formal de contratos inteligentes para la administración de préstamos inmobiliarios por etapas")
H1("Introducción")
P("Los préstamos para construir o adquirir vivienda se desembolsan por fases (permisos, cimientos, obra gris, acabados) y, en el modelo bancario tradicional, cada liberación depende de la evaluación manual de peritos, oficiales de crédito y analistas de desembolso. Esa dependencia ralentiza el proceso y concentra la decisión en pocas personas, lo que abre la puerta a sesgos y a posibles fraudes (Hamledari y Fischer, 2021). Los contratos inteligentes ofrecen una alternativa: programas que se ejecutan en una cadena de bloques y liberan los fondos de forma automática cuando se cumplen condiciones preestablecidas (Szabo, 1997; Buterin, 2014).")
P("Esa automatización tiene un costo. Un contrato inteligente es código inmutable, de modo que un error en su lógica condicional no se puede corregir una vez desplegado y puede traducirse en fondos perdidos o bloqueados para siempre (Atzei et al., 2017). Por ello, antes de desplegar el contrato es indispensable verificar formalmente que sus condiciones no se contradigan y que ninguna etapa sea un “estado muerto”, es decir, un estado desde el cual el dinero jamás podría liberarse.")
P("Este proyecto, correspondiente a la temática *Sistema de Verificación Formal para Smart Contracts (Blockchain)* del curso, desarrolla un algoritmo evaluador escrito en Python que recibe la solicitud de un préstamo (tipo de proyecto, monto, plazo, garantía y etapas con su porcentaje de fondos y su condición de desembolso) y utiliza tablas de verdad, equivalencias lógicas, reglas de inferencia, cuantificadores y un autómata finito determinista para decidir si la solicitud se aprueba, se aprueba con ajustes o se rechaza. El sistema se acompaña de una interfaz web que permite ejecutarlo y comprobar sus resultados.")
P("El presente informe documenta el problema, el marco teórico que lo sustenta, la metodología seguida, el diseño y la implementación del algoritmo, tres casos de prueba ejecutados con el programa real, y las conclusiones y recomendaciones del equipo. Atiende, además, las observaciones de la docente a los avances anteriores: se amplía el marco teórico y toda referencia del listado final aparece citada en el texto.")

# ============================================================== OBJETIVOS
H1("Objetivos")
H2("Objetivo general")
P("Desarrollar un algoritmo de verificación formal, implementado en Python, que valide la viabilidad lógica de contratos inteligentes de préstamos inmobiliarios por etapas y garantice la ausencia de contradicciones y de estados muertos, mediante los fundamentos de la lógica proposicional y la matemática discreta.")
H2("Objetivos específicos")
bullets([
 "Modelar cada condición de desembolso como una fórmula de la lógica proposicional y clasificarla mediante tablas de verdad como tautología, contingencia o contradicción.",
 "Aplicar equivalencias lógicas y reglas de inferencia (modus ponens, modus tollens, simplificación y silogismo hipotético) para demostrar que cada etapa puede y debe desembolsar solo cuando se cumplen sus condiciones.",
 "Representar el contrato como un autómata finito determinista y comprobar con teoría de conjuntos y grafos que es determinista, que su estado final es alcanzable y que no posee estados muertos.",
 "Expresar las reglas del préstamo con cuantificadores universales y existenciales para aprobar, ajustar o rechazar una solicitud explicando el motivo.",
 "Validar el funcionamiento del programa con al menos dos casos de prueba completos y documentar los resultados, las ventajas, las desventajas y las mejoras posibles.",
])

# ============================================================ MARCO TEÓRICO
salto()
H1("Marco teórico")
P("Este marco teórico reúne las definiciones sobre las que se construye el sistema. Primero se presentan los conceptos del dominio (contratos inteligentes, cadena de bloques, oráculos y préstamos por etapas) y las variables del proyecto definidas en el primer avance; luego, los conceptos matemáticos que se implementan, cada uno con un ejemplo aplicado al problema.")

H2("Contratos inteligentes y cadena de bloques")
P("Szabo (1997) definió un contrato inteligente como un conjunto de promesas, especificadas de forma digital, que incluye los protocolos con los que las partes cumplen esas promesas. En la práctica actual, un contrato inteligente es un programa almacenado en una cadena de bloques que se ejecuta automáticamente cuando se satisfacen las condiciones codificadas en él (Buterin, 2014). Una cadena de bloques es un registro distribuido en el que las transacciones se agrupan en bloques encadenados criptográficamente, de modo que, una vez confirmadas, no pueden alterarse sin el acuerdo de la red (Nakamoto, 2008).")
P("Como el código desplegado es inmutable, los errores de lógica no pueden corregirse con un parche posterior. Atzei et al. (2017) clasifican las vulnerabilidades de los contratos inteligentes y muestran que errores en la programación y en el diseño de la lógica del contrato han permitido ataques reales, lo que justifica la verificación previa al despliegue. *Ejemplo aplicado:* si un contrato de préstamo exige a la vez “el saldo es suficiente” y “el saldo no es suficiente” para liberar la etapa de cimientos, nunca desembolsará y los fondos quedarán bloqueados.")

H2("Oráculos descentralizados")
P("Los contratos inteligentes no pueden consultar por sí mismos datos del mundo exterior. Un oráculo es el mecanismo que introduce esa información en la cadena de bloques; un oráculo descentralizado obtiene el dato de varias fuentes independientes y lo agrega, de modo que ninguna entidad única decide el resultado (Breidenbach et al., 2021). *Ejemplo aplicado:* la proposición *O* del sistema (“consenso de al menos 2 de 3 fuentes independientes”) representa que tres oráculos consultaron el registro municipal de permisos y al menos dos coinciden.")

H2("Préstamos de construcción desembolsados por etapas")
P("En la construcción, el pago a los contratistas se organiza por hitos de avance. Hamledari y Fischer (2021) proponen automatizar esos pagos con contratos inteligentes alimentados por captura de la realidad con robots y fotogrametría, de modo que la verificación del avance sea objetiva. Jurgelaitis et al. (2022) muestran que el comportamiento de un contrato por etapas se describe de forma natural como una máquina de estados y que, a partir de ese modelo, se puede generar el código del contrato. Desde el lado del usuario, Yeoh et al. (2023) estudian los factores que influyen en la aceptación de la cadena de bloques entre compradores y vendedores de inmuebles, lo que respalda el interés práctico de reducir intermediarios en este sector.")

H2("Variables del proyecto")
P("Dado que cada obra es distinta, el sistema se parametriza con las variables definidas en el primer avance, que aquí se precisan:")
bullets([
 "**Número de etapas (n).** Cantidad de fases del proyecto; el conjunto de etapas es E = {E₁, …, Eₙ}. Cada tipo de proyecto admite un rango n_min ≤ n ≤ n_max (por ejemplo, de 3 a 8 etapas para una casa unifamiliar).",
 "**Distribución porcentual de fondos (pctᵢ).** Porcentaje del préstamo que se libera en la etapa i. Debe cumplirse Σ pctᵢ = 100 y, para toda etapa, 5 ≤ pctᵢ ≤ pct_max.",
 "**Condiciones lógicas de cumplimiento o hitos (Gᵢ).** Fórmula proposicional que, al ser verdadera, dispara el desembolso de la etapa i.",
 "**Tiempos y plazos (díasᵢ y plazo).** Fecha límite de cada etapa antes de aplicar penalizaciones y plazo de pago del préstamo en años.",
 "**Monto (M) y garantía o colateral (G).** El monto total solicitado y los fondos bloqueados en el contrato; la cobertura se define como G/M y debe superar un mínimo según el riesgo del tipo de proyecto.",
])
P("La relación entre las proposiciones atómicas y el significado de cada símbolo se resume en la Tabla 1.")
tabla(1, "Proposiciones atómicas del modelo", ["Símbolo", "Significado", "Fuente del dato"], [
 ["P", "Saldo del contrato suficiente para el desembolso de la etapa", "Estado del contrato"],
 ["R", "Evidencia de avance validada (fotos, drones, planos)", "Inteligencia artificial"],
 ["O", "Consenso de oráculos (≥ 2 de 3 fuentes)", "Oráculos descentralizados"],
 ["C", "Garantía por encima del umbral de cobertura", "Estado del contrato"],
 ["S", "Sensores IoT del sitio reportan datos consistentes", "Internet de las cosas"],
 ["H", "Inspección humana de respaldo aprobada", "Inspector"],
 ["Q", "Etapa cumplida dentro del plazo", "Calendario"],
 ["X", "Retraso excede la tolerancia máxima", "Calendario"],
], anchos=[0.8, 3.7, 1.9])

H2("Proposición y conectivas lógicas")
P("Una proposición es un enunciado declarativo que es verdadero o falso, pero no ambas cosas a la vez (Rosen, 2019). Las proposiciones se combinan con conectivas para formar proposiciones compuestas: la negación (¬p), la conjunción (p ∧ q), la disyunción (p ∨ q), la implicación o condicional (p → q) y la bicondicional (p ↔ q) (Epp, 2019). La implicación p → q es falsa únicamente cuando p es verdadera y q es falsa. La precedencia usual, de mayor a menor, es ¬, ∧, ∨, →, ↔ (Huth y Ryan, 2004). *Ejemplo aplicado:* la regla “si el saldo es suficiente y la evidencia está validada, entonces se transfiere” se escribe (P ∧ R) → T.")

H2("Tabla de verdad")
P("Una tabla de verdad enumera todas las combinaciones de valores de verdad de las proposiciones atómicas de una fórmula y muestra el valor de la fórmula en cada una; una fórmula con k variables tiene 2ᵏ filas (Rosen, 2019). *Ejemplo aplicado:* la condición de desembolso G = P ∧ R tiene dos variables y por eso cuatro filas (Tabla 2). Solo en la primera fila la etapa puede desembolsar.")
v, filas, cl = tv("P ∧ R", None)
tabla(2, "Tabla de verdad de la condición G = P ∧ R", v + ["P ∧ R"], filas, anchos=[1.0, 1.0, 1.3], nota=f"Generada por el programa; clasificación: {cl}.")

H2("Tautología, contradicción y contingencia")
P("Una tautología es una proposición compuesta que es verdadera para todas las asignaciones de valores de verdad; una contradicción es falsa para todas; y una contingencia no es ni lo uno ni lo otro (Rosen, 2019). En el contexto del contrato, una condición de desembolso que es una contradicción nunca se cumple y genera un estado muerto. *Ejemplo aplicado:* G = P ∧ ¬P es una contradicción (Tabla 3), por lo que el sistema rechaza cualquier contrato que la contenga.")
v, filas, cl = tv("P ∧ ¬P", None)
tabla(3, "Tabla de verdad de la condición G = P ∧ ¬P", v + ["P ∧ ¬P"], filas, anchos=[1.0, 1.3], nota=f"Generada por el programa; clasificación: {cl}.")

H2("Equivalencia lógica y leyes de De Morgan")
P("Dos proposiciones p y q son lógicamente equivalentes (p ≡ q) si p ↔ q es una tautología, es decir, si tienen la misma tabla de verdad (Rosen, 2019). Entre las equivalencias fundamentales están las leyes de De Morgan, ¬(p ∧ q) ≡ ¬p ∨ ¬q y ¬(p ∨ q) ≡ ¬p ∧ ¬q; la doble negación, ¬¬p ≡ p; y la eliminación del condicional, p → q ≡ ¬p ∨ q (Epp, 2019). *Ejemplo aplicado:* la condición por la cual una etapa NO desembolsa es ¬(P ∧ R ∧ O ∧ C), que por De Morgan equivale a ¬P ∨ ¬R ∨ ¬O ∨ ¬C: basta que falle una de las cuatro condiciones.")

H2("Consecuencia lógica y reglas de inferencia")
P("Una regla de inferencia es un esquema válido de razonamiento: de unas premisas se concluye una conclusión de modo que la implicación (premisas) → conclusión es una tautología (Rosen, 2019). El modus ponens afirma que de p y p → q se concluye q; el modus tollens, que de ¬q y p → q se concluye ¬p; la simplificación, que de p ∧ q se concluye p; y el silogismo hipotético, que de p → q y q → r se concluye p → r (Huth y Ryan, 2004). Se escribe A ⊨ B cuando B es consecuencia lógica de A, esto es, cuando A → B es tautología. *Ejemplo aplicado:* como (P ∧ R ∧ O ∧ C) ⊨ P, ninguna etapa puede desembolsar sin saldo suficiente.")

H2("Cuantificadores")
P("Un predicado es un enunciado con variables que se convierte en proposición al asignarles valores de un dominio. El cuantificador universal (∀x P(x)) afirma que el predicado vale para todos los elementos del dominio y el existencial (∃x P(x)), que vale para al menos uno; además, ¬∀x P(x) ≡ ∃x ¬P(x) (Rosen, 2019; Epp, 2019). *Ejemplo aplicado:* sobre el conjunto de etapas E, la regla “ninguna condición es una contradicción” es ∀i ∈ E: Gᵢ ≢ ⊥, o equivalentemente ¬∃i ∈ E: Gᵢ es contradicción.")

H2("Conjuntos, particiones y relaciones")
P("Un conjunto es una colección de objetos distintos; una partición de un conjunto A es una familia de subconjuntos no vacíos, disjuntos entre sí, cuya unión es A (Epp, 2019). Dos condiciones son mutuamente excluyentes si su conjunción es contradicción, y exhaustivas si su disyunción es tautología. *Ejemplo aplicado:* en cada etapa, las cuatro condiciones de transición σ_ok, σ_tarde, σ_no y σ_grave forman una partición del conjunto de situaciones posibles: en cada fila de la tabla de verdad se cumple exactamente una. Esa propiedad hace que el contrato sea determinista.")

H2("Autómata finito determinista y grafos")
P("Un autómata finito determinista (AFD) es una quíntupla (Q, Σ, δ, q₀, F), con un conjunto finito de estados Q, un alfabeto Σ, una función de transición δ: Q × Σ → Q, un estado inicial q₀ y un conjunto de estados finales F (Hopcroft et al., 2006). Un AFD se representa como un grafo dirigido: los estados son vértices y las transiciones, aristas. Un estado es alcanzable si existe un camino desde q₀ hasta él, lo cual se comprueba con una búsqueda en anchura (BFS), y es un estado muerto si es no final y desde él no se llega a ningún estado final (Hopcroft et al., 2006). *Ejemplo aplicado:* el contrato se modela con los estados E₀ (aprobado), E₁…Eₙ (etapas), E_F (finalizado) y E_L (garantía ejecutada); siguiendo el enfoque de máquina de estados de Jurgelaitis et al. (2022), la corrección del contrato se verifica comprobando que E_F es alcanzable desde E₀.")

H2("Análisis sintáctico y árbol de una fórmula")
P("Una fórmula bien formada se construye recursivamente a partir de proposiciones atómicas y conectivas, y su estructura se representa mediante un árbol sintáctico cuyas hojas son las proposiciones atómicas y cuyos nodos internos son conectivas (Huth y Ryan, 2004). Evaluar la fórmula equivale a recorrer el árbol de las hojas a la raíz. *Ejemplo aplicado:* la condición ¬(P ∧ R) ∨ Q tiene como raíz la disyunción, con hijos ¬(P ∧ R) y Q.")

# ============================================================ METODOLOGÍA
salto()
H1("Metodologías")
P("La metodología sigue las cuatro fases que exige la consigna del proyecto (investigación, diseño lógico, implementación técnica y documentación). Las preguntas que orientan el trabajo son: ¿cómo detectar que una condición de desembolso es contradictoria?, ¿cómo garantizar que ninguna etapa libere fondos sin saldo y sin evidencia?, ¿cómo asegurar que el contrato siempre pueda llegar a su estado final? y ¿cómo decidir si una propuesta se aprueba, se ajusta o se rechaza? Los pasos siguientes plantean cómo se responde cada una; las respuestas se presentan en el análisis de datos.")
bullets([
 "**Paso 1: investigación.** Revisión bibliográfica de contratos inteligentes, verificación formal y préstamos por etapas, y definición de las variables y las proposiciones atómicas (Tabla 1).",
 "**Paso 2: modelado lógico.** Traducir cada condición de desembolso a una fórmula proposicional Gᵢ y cada regla del préstamo a un predicado cuantificado sobre el conjunto de etapas.",
 "**Paso 3: diseño del algoritmo.** Elaborar el diagrama de flujo (Figura 1) y el seudocódigo antes de codificar, definiendo el orden de las verificaciones y los criterios de rechazo, ajuste y aprobación.",
 "**Paso 4: implementación.** Programar en Python un módulo de lógica proposicional (parser, tablas de verdad, equivalencias, inferencia), un módulo de autómata, el evaluador y una interfaz web.",
 "**Paso 5: verificación.** Ejecutar las pruebas automáticas y tres casos de prueba (uno aprobado, uno rechazado por contradicción y uno aprobado con ajustes) y comparar los resultados con lo esperado manualmente.",
 "**Paso 6: documentación y análisis.** Registrar resultados, ventajas, desventajas y mejoras.",
])
P("**Programa utilizado.** El código se desarrolló en Python 3, con la biblioteca estándar para toda la lógica matemática (itertools, dataclasses, re) y el microframework Flask como servidor web; la interfaz se escribió en HTML, CSS y JavaScript, y se limita a mostrar los resultados calculados por Python. Las pruebas automáticas usan unittest. El sistema se ejecuta localmente con *python app.py* y se abre en el navegador.")
P("**Diagrama de flujo.** La Figura 1 muestra el algoritmo evaluador completo, con todas las decisiones necesarias para implementarlo.")
figura(1, "Diagrama de flujo del algoritmo evaluador", os.path.join(RAIZ, "static", "diagrama_flujo.png"), 5.0,
       "Elaboración propia. Los rombos son decisiones lógicas; cualquier verificación fallida conduce al rechazo con un motivo concreto.")

# ========================================================= ANÁLISIS DE DATOS
salto()
H1("Análisis de datos")
H2("Solución propuesta")
P("La solución es un algoritmo evaluador que, ante una solicitud, ejecuta en orden las siguientes verificaciones formales. Cada una corresponde a un elemento de matemática discreta exigido por la consigna.")
bullets([
 "**Tablas de verdad.** Cada condición Gᵢ se analiza con las 2ᵏ asignaciones de sus k variables y se clasifica como tautología, contingencia o contradicción. Una contradicción provoca el rechazo porque crea un estado muerto.",
 "**Reglas de inferencia.** Se verifica que Gᵢ ⊨ P y Gᵢ ⊨ R (ninguna etapa desembolsa sin saldo ni evidencia) y, para cada etapa, se comprueba como tautología el modus ponens, el modus tollens y la simplificación; sobre la cadena de etapas se comprueba el silogismo hipotético (E₁ → E₂) ∧ … ∧ (Eₙ → E_F) → (E₁ → E_F).",
 "**Equivalencias lógicas.** La condición de no desembolso ¬Gᵢ se transforma con De Morgan, doble negación y eliminación del condicional, y se comprueba su equivalencia con una tabla de verdad.",
 "**Cuantificadores.** Catorce predicados sobre el conjunto de etapas (por ejemplo ∀i: pctᵢ ≥ 5, ∃ etapa de anticipo ≤ máximo, ¬∃i: Gᵢ contradicción) deciden entre rechazo (requisitos no negociables) y ajuste (reglas ajustables).",
 "**Conjuntos y autómata.** Las guardas de cada estado se verifican como partición (excluyentes y exhaustivas) para garantizar el determinismo; con BFS se comprueba que E_F es alcanzable y que no hay estados muertos ni inalcanzables.",
])
H2("Seudocódigo")
P("El siguiente seudocódigo se elaboró antes de la codificación y corresponde al diagrama de la Figura 1.")
codigo(open(os.path.join(RAIZ, "informe", "pseudocodigo.txt"), encoding="utf-8").read(), 8)
P("La Figura 2 muestra el mismo seudocódigo tal como se presenta dentro del programa (página */algoritmo* de la aplicación web).")
figura(2, "Seudocódigo mostrado en la aplicación", os.path.join(IMG, "seudocodigo.png"), 6.0)
H2("Cálculo de la cuota")
P("Para las solicitudes aprobadas, el programa calcula la cuota con el sistema de amortización francés, C = M · r / (1 − (1 + r)⁻ᴺ), donde M es el monto, r la tasa periódica y N el número de cuotas. Por ejemplo, 150 000 USD a 20 años con tasa anual de 8,2 % (r = 0,082/12, N = 240) producen una cuota mensual de 1 273,39 USD, valor que coincide con el caso de prueba 1.")
H2("Resumen de los elementos lógicos utilizados")
P("La Tabla 4 resume dónde se aplica cada elemento de matemática discreta exigido por la temática y qué verifica en el programa.")
tabla(4, "Elementos lógicos y su aplicación en el algoritmo", ["Elemento", "Definición breve", "Aplicación en el programa"], [
 ["Proposiciones y conectivas", "Enunciados verdaderos o falsos combinados con ¬, ∧, ∨, →, ↔", "Cada condición de desembolso Gᵢ se escribe como fórmula con P, R, O, C, S, H, Q, X"],
 ["Tablas de verdad", "Enumeran las 2ᵏ asignaciones de una fórmula", "Clasifican Gᵢ: una contradicción es un estado muerto y se rechaza"],
 ["Equivalencias lógicas", "p ≡ q si p ↔ q es tautología (De Morgan, doble negación)", "Se obtiene ¬Gᵢ (condición de no desembolso) y se comprueba con tabla de verdad"],
 ["Reglas de inferencia", "Modus ponens, modus tollens, simplificación, silogismo hipotético", "Gᵢ ⊨ P y Gᵢ ⊨ R; cadena E₁ → … → E_F; todas verificadas como tautologías"],
 ["Cuantificadores", "∀ (para todo) y ∃ (existe)", "14 predicados sobre el conjunto de etapas deciden rechazo, ajuste o aprobación"],
 ["Conjuntos y particiones", "Subconjuntos disjuntos cuya unión es el conjunto", "Las guardas de cada estado forman partición, lo que hace determinista el contrato"],
 ["Autómata finito y grafos", "AFD (Q, Σ, δ, q₀, F); alcanzabilidad por BFS", "Verifica que E_F sea alcanzable y que no haya estados muertos"],
], anchos=[1.5, 2.3, 2.7], size=9)

H2("Implementación en código")
P("La Tabla 5 relaciona cada archivo del programa con su función y con los conceptos de matemática discreta que implementa.")
tabla(5, "Estructura del programa y matemática discreta aplicada", ["Archivo", "Función", "Matemática discreta"], [
 ["prestamos/logica.py", "Parser de fórmulas, tablas de verdad, clasificación, equivalencia, consecuencia, De Morgan", "Lógica proposicional, tablas de verdad, equivalencias, inferencia, árboles"],
 ["prestamos/automata.py", "AFD del contrato, determinismo, BFS, estados muertos", "Autómatas, grafos, conjuntos y particiones"],
 ["prestamos/evaluador.py", "Algoritmo condicional: verificaciones, ajustes, tasa, cuota", "Cuantificadores, inferencia, aritmética"],
 ["prestamos/catalogo.py", "52 tipos de proyecto, plantillas e hitos", "Conjuntos (categorización)"],
 ["app.py, templates/, static/", "Servidor Flask y página web", "—"],
 ["tests/test_sistema.py", "24 pruebas automáticas", "Comprobación de tautologías y casos"],
], anchos=[1.7, 2.7, 2.0], size=9)
P("El fragmento siguiente, tomado del módulo de lógica, muestra cómo se clasifica una fórmula mediante su tabla de verdad y cómo se define la consecuencia lógica como tautología de una implicación:")
src = open(os.path.join(RAIZ, "prestamos", "logica.py"), encoding="utf-8").read()
m = re.search(r"def clasificar\(.*?(?=\n\ndef |\n\n# )", src, re.S)
m2 = re.search(r"def implica\(.*?(?=\n\ndef |\n\n# |\Z)", src, re.S)
codigo((m.group(0) if m else "") + "\n\n" + (m2.group(0) if m2 else ""), 8)

H2("Caso de prueba 1: contrato correcto (aprobado)")
P(f"**Entrada.** Casa unifamiliar, monto de 150 000 USD, plazo de 20 años y garantía de 60 000 USD (cobertura de 40 %, superior al mínimo de 30 %). Cinco etapas (10 %, 20 %, 30 %, 20 % y 20 %) y condición de desembolso Gᵢ = P ∧ R ∧ O ∧ C en todas ellas. **Resultado esperado:** aprobado sin cambios, porque las condiciones son contingencias, exigen P y R, y suman 100 %.")
c1 = R1["contrato"]
P(f"**Resultado obtenido.** El programa devolvió *aprobado*. Las 14 verificaciones se cumplieron; la tasa anual fue de {es(c1['tasa_anual'], 1)} %, la cuota mensual de {es(c1['pagos']['cuota_mensual'])} USD en {c1['pagos']['numero_cuotas']} cuotas y el costo total de {es(c1['pagos']['costo_total'])} USD. Las condiciones se clasificaron como contingencia (por ejemplo, la tabla de verdad de P ∧ R ∧ O ∧ C tiene 16 filas y solo una verdadera). El autómata resultó determinista, con todos sus estados alcanzables, sin estados muertos y con el camino de éxito E₀ → E₁ → E₂ → E₃ → E₄ → E₅ → E_F. El silogismo hipotético E₁ → E_F se verificó como tautología con {c1['inferencia_contrato']['filas']} filas. El resultado coincide con lo esperado: **el caso se cumple**.")
tabla(6, "Verificaciones del caso 1", ["Código", "Descripción", "Resultado"], [[v["codigo"], v["descripcion"], "Cumple" if v["cumple"] else "No cumple"] for v in R1["verificaciones"]], anchos=[1.5, 4.0, 0.9], size=8.5)
figura(3, "Interfaz del programa: caso 1 (formulario con los datos de entrada)", os.path.join(IMG, "caso1_form.png"), 5.6)
figura(4, "Interfaz del programa: caso 1 (resultado aprobado)", os.path.join(IMG, "caso1_resultado.png"), 5.6)

H2("Caso de prueba 2: condición contradictoria (rechazado)")
P("**Entrada.** Los mismos datos del caso 1, pero la condición de la etapa 2 (cimientos) se escribió como G₂ = P ∧ R ∧ ¬P, que exige a la vez que el saldo sea suficiente y que no lo sea. **Resultado esperado:** rechazo, pues G₂ es una contradicción y deja el contrato con un estado muerto.")
P(f"**Resultado obtenido.** El programa devolvió *rechazado* con la razón: «{R2['razones'][0]}». La tabla de verdad de G₂ (Tabla 3 del marco teórico) muestra que es falsa en todas sus filas. Con ella, el algoritmo se detuvo antes de calcular tasa y cuota, tal como indica el diagrama de flujo. El resultado coincide con lo esperado: **el caso se cumple** y demuestra que el algoritmo evita desplegar un contrato donde el dinero quedaría atrapado.")
figura(5, "Interfaz del programa: caso 2 (resultado rechazado por contradicción)", os.path.join(IMG, "caso2_resultado.png"), 5.6)

H2("Caso de prueba 3: propuesta que se ajusta (aprobado con ajustes)")
c3 = R3["contrato"]
ajustes = " ".join(a if isinstance(a, str) else str(a) for a in R3["ajustes"])
P(f"**Entrada.** Tres etapas con 50 %, 30 % y 30 % de los fondos (suma 110 %, y un anticipo de 50 % que excede el máximo permitido de 20 % para una casa). **Resultado esperado:** la propuesta no es lógicamente inconsistente, solo incumple reglas ajustables; por tanto, debe aprobarse con una contraoferta.")
P(f"**Resultado obtenido.** El programa devolvió *aprobado con ajustes*. Ajustes aplicados: {ajustes} Tasa anual de {es(c3['tasa_anual'], 1)} % y cuota mensual de {es(c3['pagos']['cuota_mensual'])} USD. La suma de la distribución aprobada es {sum(e['pct'] if 'pct' in e else e.get('porcentaje', 0) for e in c3['etapas']):.0f} %. **El caso se cumple.**")
figura(6, "Interfaz del programa: caso 3 (resultado aprobado con ajustes)", os.path.join(IMG, "caso3_resultado.png"), 5.6)

H2("Pruebas automáticas")
P("Además de los casos anteriores, el proyecto incluye 24 pruebas automáticas con unittest que comprueban, entre otras cosas, la tabla de verdad de las conectivas, la detección de contradicciones y tautologías, las leyes de De Morgan, las reglas de inferencia como tautologías, el determinismo del autómata y el rechazo y ajuste de solicitudes. Todas se ejecutan correctamente con el comando *python -m unittest discover -s tests -t .*.")

H2("Beneficios, ventajas y desventajas del código")
P("**Ventajas.** (a) Es una verificación formal y exhaustiva: la tabla de verdad examina todas las combinaciones, por lo que no depende de que alguien “pruebe” casos al azar. (b) Detecta estados muertos antes de desplegar el contrato, lo que previene pérdidas irreversibles (Atzei et al., 2017). (c) Explica cada rechazo con un motivo concreto y ofrece una contraoferta cuando el problema es corregible. (d) La lógica está separada de la interfaz, de manera que puede reutilizarse. (e) Es adaptable: 52 tipos de proyecto y condiciones escritas por el usuario.")
P("**Desventajas.** (a) La tabla de verdad crece de forma exponencial (2ᵏ filas); con las 8 proposiciones del modelo son a lo sumo 256 filas, un costo insignificante, pero el método no escalaría a fórmulas con decenas de variables. (b) El sistema verifica la lógica del contrato, no la veracidad de los datos: asume que los oráculos, la IA y los sensores entregan información correcta. (c) Las tasas, los rangos y los porcentajes del catálogo son ilustrativos y no provienen de una institución financiera. (d) No genera ni despliega código en una cadena de bloques; es un verificador previo.")

# ================================================== CONCLUSIONES
H1("Conclusiones y recomendaciones")
H2("Conclusiones")
bullets([
 "Se cumplió el objetivo general: el programa verifica formalmente los contratos de préstamo por etapas y distingue correctamente entre aprobar, aprobar con ajustes y rechazar, como lo demuestran los tres casos de prueba y las 24 pruebas automáticas.",
 "Las tablas de verdad permiten clasificar cada condición de desembolso y detectar contradicciones, que son la causa lógica de los estados muertos; el caso 2 lo comprueba.",
 "Las reglas de inferencia y las equivalencias convierten requisitos informales (“no se paga sin saldo ni evidencia”) en tautologías comprobables, lo que da una garantía matemática y no solo una revisión visual.",
 "Modelar el contrato como un autómata finito determinista, con guardas que forman una partición, asegura que en cada situación exista una única transición y que el estado final sea alcanzable.",
 "Entre las ventajas del sistema están la exhaustividad, la explicación de cada decisión y la reutilización; entre las desventajas, el crecimiento exponencial de las tablas de verdad y la dependencia de datos externos confiables.",
])
H2("Recomendaciones")
bullets([
 "Reemplazar el recorrido de tablas de verdad por un solucionador SAT para fórmulas con muchas variables, lo que haría el método eficiente en contratos mucho más complejos.",
 "Conectar el verificador con un generador de código de contratos (por ejemplo Solidity a partir de la máquina de estados, siguiendo a Jurgelaitis et al., 2022) y con oráculos reales para cerrar el ciclo de validación y despliegue.",
 "Calibrar tasas, coberturas y límites con datos de entidades financieras reales y revisar la validación de los datos que aportan la IA y los sensores.",
 "Ampliar el lenguaje de condiciones con comparaciones numéricas y fechas, de modo que el usuario escriba reglas como “saldo > X y fecha > Y” directamente.",
 "El método es especialmente eficiente en contratos con pocas variables y muchas etapas, como los préstamos por hitos, donde cada fórmula es pequeña pero el contrato completo debe garantizar que nunca se bloquee.",
])

# ================================================== REFERENCIAS
salto()
H1("Referencias")
REFS = [
 "Atzei, N., Bartoletti, M., & Cimoli, T. (2017). A survey of attacks on Ethereum smart contracts (SoK). En M. Maffei & M. Ryan (Eds.), *Principles of security and trust (POST 2017)* (pp. 164–186). Springer. https://doi.org/10.1007/978-3-662-54455-6_8",
 "Breidenbach, L., Cachin, C., Chan, B., Coventry, A., Ellis, S., Juels, A., Koushanfar, F., Miller, A., Magauran, B., Moroz, D., Nazarov, S., Topliceanu, A., Tramèr, F., & Zhang, F. (2021). *Chainlink 2.0: Next steps in the evolution of decentralized oracle networks*. Chainlink Labs. https://chain.link/whitepaper",
 "Buterin, V. (2014). *A next-generation smart contract and decentralized application platform* [Libro blanco]. Ethereum. https://ethereum.org/en/whitepaper/",
 "Epp, S. S. (2019). *Discrete mathematics with applications* (5.ª ed.). Cengage Learning.",
 "Hamledari, H., & Fischer, M. (2021). Construction payment automation using blockchain-enabled smart contracts and robotic reality capture technologies. *Automation in Construction, 132*, 103926. https://doi.org/10.1016/j.autcon.2021.103926",
 "Hopcroft, J. E., Motwani, R., & Ullman, J. D. (2006). *Introduction to automata theory, languages, and computation* (3.ª ed.). Pearson.",
 "Huth, M., & Ryan, M. (2004). *Logic in computer science: Modelling and reasoning about systems* (2.ª ed.). Cambridge University Press.",
 "Jurgelaitis, M., Čeponienė, L., & Butkienė, R. (2022). Solidity code generation from UML state machines in model-driven smart contract development. *IEEE Access, 10*, 33465–33481. https://doi.org/10.1109/ACCESS.2022.3162227",
 "Nakamoto, S. (2008). *Bitcoin: A peer-to-peer electronic cash system*. https://bitcoin.org/bitcoin.pdf",
 "Rosen, K. H. (2019). *Discrete mathematics and its applications* (8.ª ed.). McGraw-Hill Education.",
 "Szabo, N. (1997). Formalizing and securing relationships on public networks. *First Monday, 2*(9). https://doi.org/10.5210/fm.v2i9.548",
 "Yeoh, W., Lee, A. S. H., Ng, C., Popovič, A., & Han, Y. (2023). Examining the acceptance of blockchain by real estate buyers and sellers. *Information Systems Frontiers, 26*(3), 1121–1137. https://doi.org/10.1007/s10796-023-10411-8",
]
for r in REFS:
    p = fmt(doc.add_paragraph(), 2.0, sangria=False); p.paragraph_format.left_indent = Inches(0.5); p.paragraph_format.first_line_indent = Inches(-0.5)
    runs(p, r)

# ---- control: toda referencia debe estar citada en el texto (observación de la docente)
cuerpo = "\n".join(pp.text for pp in doc.paragraphs[: [i for i, pp in enumerate(doc.paragraphs) if pp.text == "Referencias"][-1]])
faltan = []
for r in REFS:
    ap = re.match(r"([^,]+),", r).group(1)
    if ap not in cuerpo: faltan.append(ap)
assert not faltan, f"Referencias sin cita en el texto: {faltan}"
doc.save(SALIDA)
print("OK", SALIDA, "referencias citadas:", len(REFS))
