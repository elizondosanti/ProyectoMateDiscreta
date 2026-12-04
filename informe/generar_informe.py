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
runs(p, "Verificación formal de contratos inteligentes para préstamos inmobiliarios por etapas", negrita=True)
fmt(doc.add_paragraph(), 2.0, sangria=False)
for linea in ("Josue David Angulo Frino y Santiago Elizondo Bello", "Escuela de Fundamentos, Universidad CENFOTEC",
              "FUN-03 Matemática Discreta I, Sección FCP0", "Lic. Rebeca Chaves Morales", "5 de diciembre de 2026"):
    runs(fmt(doc.add_paragraph(), 2.0, sangria=False, align=WD_ALIGN_PARAGRAPH.CENTER), linea)
salto()

# ============================================================ INTRODUCCIÓN
H1("Verificación formal de contratos inteligentes para préstamos inmobiliarios por etapas")
H1("Introducción")
P("Un préstamo para construir una vivienda no se entrega de golpe: se desembolsa por fases (permisos, cimientos, obra gris, acabados) y, en la banca tradicional, cada fase depende de que un perito o un analista confirme el avance. Ese proceso es lento y concentra la decisión en pocas personas (Hamledari y Fischer, 2021). Un contrato inteligente propone otra cosa: un programa que libera el dinero solo cuando se cumplen condiciones acordadas de antemano (Szabo, 1997).")
P("El problema es que ese programa, una vez desplegado en una cadena de bloques, ya no se puede corregir, y un error de lógica puede dejar los fondos perdidos o bloqueados (Atzei et al., 2017). Por eso hay que revisar el contrato antes de desplegarlo. Este proyecto, de la temática *Sistema de Verificación Formal para Smart Contracts*, construye en Python un evaluador que recibe una solicitud de préstamo (tipo de proyecto, monto, plazo, garantía y etapas con su porcentaje y su condición de desembolso) y decide si se aprueba, se aprueba con ajustes o se rechaza. Para decidir usa tablas de verdad, equivalencias lógicas, reglas de inferencia, cuantificadores y un autómata finito.")
P("El informe presenta el marco teórico, la metodología, el análisis del algoritmo con tres casos de prueba, y las conclusiones. En esta entrega se atendió la observación de la docente: se amplió el marco teórico y todas las referencias están citadas en el texto.")

# ============================================================== OBJETIVOS
H1("Objetivos")
H2("Objetivo general")
P("Desarrollar en Python un algoritmo que verifique formalmente la viabilidad lógica de contratos inteligentes de préstamos por etapas, de modo que detecte contradicciones y estados muertos antes de que el contrato se despliegue.")
H2("Objetivos específicos")
bullets([
 "Clasificar con tablas de verdad cada condición de desembolso como tautología, contingencia o contradicción.",
 "Demostrar con equivalencias y reglas de inferencia que ninguna etapa libera fondos sin saldo ni evidencia.",
 "Modelar el contrato como un autómata finito determinista y comprobar que su estado final es alcanzable y que no tiene estados muertos.",
 "Usar cuantificadores para decidir si una solicitud se aprueba, se ajusta o se rechaza, y probar el programa con al menos dos casos completos.",
])

# ============================================================ MARCO TEÓRICO
salto()
H1("Marco teórico")
H2("Contratos inteligentes")
P("Szabo (1997) define un contrato inteligente como un conjunto de promesas, especificadas en forma digital, que incluye los protocolos con los que las partes las cumplen. Hoy se implementan como programas que corren sobre una cadena de bloques, y su código no puede modificarse una vez desplegado, por lo que un error de lógica no tiene parche posterior (Atzei et al., 2017). Para la construcción, Hamledari y Fischer (2021) proponen automatizar los pagos según el avance de obra verificado con tecnología de captura de la realidad, y Jurgelaitis et al. (2022) modelan el comportamiento del contrato como una máquina de estados a partir de la cual se genera su código. Yeoh et al. (2024) estudian la aceptación de la cadena de bloques entre compradores y vendedores de inmuebles, lo que muestra el interés práctico del sector. Por ejemplo, si un contrato exige a la vez “hay saldo” y “no hay saldo” para pagar los cimientos, nunca pagará: el dinero queda atrapado en un estado muerto.")
H2("Variables del proyecto")
P("Cada obra es distinta, así que el sistema trabaja con cinco variables definidas en el primer avance. El número de etapas n (por ejemplo, de 3 a 8 para una casa) define el conjunto E = {E₁, …, Eₙ}. La distribución de fondos asigna a cada etapa un porcentaje pctᵢ, con Σ pctᵢ = 100 y 5 ≤ pctᵢ ≤ pct_max. Las condiciones de cumplimiento Gᵢ son fórmulas lógicas cuya verdad dispara el desembolso de la etapa i. Los plazos fijan los días de cada etapa y los años del préstamo. Por último, el monto M y la garantía G, con una cobertura G/M que debe superar un mínimo según el riesgo del proyecto. Las proposiciones que usan las condiciones se listan en la Tabla 1.")
tabla(1, "Proposiciones atómicas del modelo", ["Símbolo", "Significado", "Origen del dato"], [
 ["P", "Saldo suficiente en el contrato para el desembolso", "Estado del contrato"],
 ["R", "Evidencia de avance validada (fotos, drones, planos)", "Inteligencia artificial"],
 ["O", "Consenso de oráculos (al menos 2 de 3 fuentes)", "Oráculos descentralizados"],
 ["C", "Garantía por encima del umbral de cobertura", "Estado del contrato"],
 ["S, H", "Sensores IoT consistentes; inspección humana aprobada", "IoT; inspector"],
 ["Q, X", "Etapa cumplida a tiempo; retraso mayor a la tolerancia", "Calendario"],
], anchos=[0.8, 3.6, 2.0])
H2("Proposiciones, conectivas y tablas de verdad")
P("Una proposición es un enunciado que es verdadero o falso, pero no ambas cosas (Rosen, 2019). Se combinan con las conectivas ¬, ∧, ∨, → y ↔ (Epp, 2019), con precedencia de mayor a menor en ese orden (Huth y Ryan, 2004). Una tabla de verdad lista todas las combinaciones de valores de las variables de una fórmula: con k variables hay 2ᵏ filas (Rosen, 2019). Por ejemplo, la condición G = P ∧ R tiene cuatro filas y solo se cumple cuando ambas son verdaderas (Tabla 2).")
v, filas, cl = tv("P ∧ R", None)
tabla(2, "Tabla de verdad de G = P ∧ R", v + ["P ∧ R"], filas, anchos=[1.0, 1.0, 1.3])
H2("Tautología, contradicción y contingencia")
P("Una fórmula es una tautología si es verdadera en todas las filas, una contradicción si es falsa en todas, y una contingencia en los demás casos (Rosen, 2019). Una condición de desembolso que sea contradicción nunca se cumple y deja un estado muerto. Por ejemplo, G = P ∧ ¬P es falsa en todas sus filas (Tabla 3).")
v, filas, cl = tv("P ∧ ¬P", None)
tabla(3, "Tabla de verdad de G = P ∧ ¬P", v + ["P ∧ ¬P"], filas, anchos=[1.0, 1.3])
H2("Equivalencias lógicas")
P("Dos fórmulas son equivalentes (p ≡ q) si p ↔ q es una tautología. Las más usadas son las leyes de De Morgan, ¬(p ∧ q) ≡ ¬p ∨ ¬q, la doble negación ¬¬p ≡ p, y la eliminación del condicional p → q ≡ ¬p ∨ q (Rosen, 2019; Epp, 2019). Por ejemplo, la condición para que una etapa no desembolse, ¬(P ∧ R ∧ O ∧ C), equivale a ¬P ∨ ¬R ∨ ¬O ∨ ¬C: basta con que falle una de las cuatro.")
H2("Reglas de inferencia")
P("Una regla de inferencia es un razonamiento válido: la implicación entre las premisas y la conclusión es una tautología (Rosen, 2019). El modus ponens concluye q de p y p → q; el modus tollens concluye ¬p de ¬q y p → q; la simplificación concluye p de p ∧ q; y el silogismo hipotético concluye p → r de p → q y q → r (Huth y Ryan, 2004). Se escribe A ⊨ B cuando A → B es tautología. Por ejemplo, (P ∧ R ∧ O ∧ C) ⊨ P, así que ninguna etapa puede pagar sin saldo.")
H2("Cuantificadores")
P("El cuantificador universal ∀x P(x) afirma que un predicado vale para todo elemento de un dominio, y el existencial ∃x P(x) que vale para al menos uno; además ¬∀x P(x) ≡ ∃x ¬P(x) (Rosen, 2019). Por ejemplo, sobre el conjunto de etapas, “ninguna condición es una contradicción” se escribe ∀i ∈ E: Gᵢ no es contradicción.")
H2("Conjuntos, particiones y autómatas")
P("Una partición de un conjunto es una familia de subconjuntos no vacíos, disjuntos, cuya unión es todo el conjunto (Epp, 2019). Un autómata finito determinista (AFD) es una quíntupla (Q, Σ, δ, q₀, F) de estados, alfabeto, función de transición, estado inicial y estados finales; un estado es alcanzable si existe un camino desde q₀ hasta él (Hopcroft et al., 2006). En este proyecto el contrato es un AFD con los estados E₀ (aprobado), E₁ a Eₙ (etapas), E_F (finalizado) y E_L (garantía ejecutada). Las condiciones que mueven el contrato desde cada etapa (cumplida a tiempo, tarde, no cumplida, incumplimiento grave) forman una partición de todas las situaciones posibles, y eso es lo que lo hace determinista. Un estado muerto es uno no final desde el cual no se llega a ningún estado final.")

# ============================================================ METODOLOGÍA
salto()
H1("Metodologías")
P("El trabajo siguió las cuatro fases de la consigna. Primero se investigó el problema y se definieron las variables y proposiciones. Luego se modeló cada condición de desembolso como fórmula Gᵢ y cada regla del préstamo como un predicado sobre las etapas. Con eso se diseñó el algoritmo y se dibujó su diagrama de flujo (Figura 1) y su seudocódigo antes de programar. Después se implementó y, por último, se probó con las pruebas automáticas y con tres casos reales de uso, y se documentaron los resultados.")
P("Las preguntas que guían el análisis son cuatro: ¿cómo detectar que una condición es contradictoria?, ¿cómo garantizar que ninguna etapa pague sin saldo ni evidencia?, ¿cómo asegurar que el contrato siempre pueda terminar?, y ¿cómo decidir entre aprobar, ajustar o rechazar? Las respuestas se presentan en el análisis de datos.")
P("El programa se escribió en Python 3. La lógica usa solo la biblioteca estándar; Flask sirve la interfaz web, hecha en HTML, CSS y JavaScript, que únicamente muestra lo que Python calcula. Las pruebas automáticas usan unittest. La Figura 1 muestra el diagrama de flujo completo.")
figura(1, "Diagrama de flujo del algoritmo evaluador", os.path.join(RAIZ, "static", "diagrama_flujo.png"), 4.6,
       "Elaboración propia. Cada rombo es una verificación formal; si una falla, el resultado es el rechazo con su motivo.")

# ========================================================= ANÁLISIS DE DATOS
salto()
H1("Análisis de datos")
H2("Solución propuesta")
P("El algoritmo recibe la solicitud y ejecuta, en orden, las verificaciones de la Tabla 4. Cada una responde a un elemento de matemática discreta que pide la temática. Si falla un requisito no negociable (monto, garantía, plazo, sintaxis, contradicciones, saldo o evidencia), la solicitud se rechaza con su motivo. Si fallan solo reglas ajustables (suma 100 %, rango por etapa, anticipo, retención final), el programa arma una contraoferta y la aprueba con ajustes. La cuota se calcula con el sistema francés, C = M · r / (1 − (1 + r)⁻ᴺ).")
tabla(4, "Elementos lógicos y su aplicación en el algoritmo", ["Elemento", "Qué verifica el programa"], [
 ["Tablas de verdad", "Clasifican cada Gᵢ; una contradicción es un estado muerto y se rechaza"],
 ["Equivalencias lógicas", "Obtienen ¬Gᵢ con De Morgan, doble negación y eliminación de →, y lo comprueban con tabla de verdad"],
 ["Reglas de inferencia", "Gᵢ ⊨ P y Gᵢ ⊨ R; modus ponens, modus tollens, simplificación y silogismo E₁ → … → E_F, todos tautologías"],
 ["Cuantificadores", "14 verificaciones sobre el conjunto de etapas deciden rechazo, ajuste o aprobación"],
 ["Conjuntos y autómata", "Las guardas de cada estado forman partición (determinismo); con búsqueda en anchura se comprueba que E_F es alcanzable y que no hay estados muertos"],
], anchos=[1.6, 4.9], size=9.5)
H2("Seudocódigo")
P("El seudocódigo (Figura 2) se escribió antes de programar y sigue el diagrama de flujo. La figura es la misma página que muestra la aplicación.")
figura(2, "Seudocódigo del algoritmo evaluador", os.path.join(IMG, "seudocodigo.png"), 5.4)
H2("Caso de prueba 1: contrato correcto")
c1 = R1["contrato"]
P(f"Entrada: casa unifamiliar de {es(150000,0)} USD a 20 años, con garantía de {es(60000,0)} USD (cobertura de 40 %, el mínimo es 30 %), cinco etapas (10, 20, 30, 20 y 20 %) y condición P ∧ R ∧ O ∧ C en todas. Se esperaba una aprobación sin cambios. El programa respondió *aprobado*: las 14 verificaciones se cumplieron, la tasa fue de {es(c1['tasa_anual'], 1)} % y la cuota de {es(c1['pagos']['cuota_mensual'])} USD durante {c1['pagos']['numero_cuotas']} meses. Cada condición resultó ser una contingencia (su tabla de verdad tiene 16 filas y solo una es verdadera), el autómata resultó determinista con el camino E₀ → E₁ → … → E₅ → E_F, y el silogismo E₁ → E_F fue una tautología. El resultado coincide con lo esperado (Figura 3).")
figura(3, "Caso 1: solicitud aprobada", os.path.join(IMG, "caso1_resultado.png"), 5.0)
H2("Caso de prueba 2: condición contradictoria")
P(f"Entrada: los mismos datos, pero la condición de los cimientos se escribió como P ∧ R ∧ ¬P, que exige saldo y a la vez que no haya saldo. Se esperaba un rechazo. El programa respondió *rechazado* con el motivo: «{R2['razones'][0]}». La tabla de verdad de esa condición (Tabla 3) es falsa en todas las filas, así que el algoritmo la detectó como contradicción y se detuvo antes de calcular tasa o cuota. Con esto se evita desplegar un contrato donde el dinero quedaría atrapado (Figura 4).")
figura(4, "Caso 2: solicitud rechazada por contradicción", os.path.join(IMG, "caso2_resultado.png"), 5.0)
H2("Caso de prueba 3: propuesta que se ajusta")
c3 = R3["contrato"]
ajustes = " ".join(a if isinstance(a, str) else str(a) for a in R3["ajustes"])
P(f"Entrada: tres etapas con 50, 30 y 30 % de los fondos. La suma es 110 % y el anticipo de 50 % excede el 20 % permitido para una casa. No hay contradicciones, solo reglas ajustables, por lo que se esperaba una contraoferta. El programa respondió *aprobado con ajustes*: {ajustes} Quedó una distribución que suma 100 %, con tasa de {es(c3['tasa_anual'], 1)} % y cuota de {es(c3['pagos']['cuota_mensual'])} USD (Figura 5).")
figura(5, "Caso 3: solicitud aprobada con ajustes", os.path.join(IMG, "caso3_resultado.png"), 5.0)
P("Además, el proyecto incluye 25 pruebas automáticas (unittest) que verifican las conectivas, la detección de contradicciones, De Morgan, las reglas de inferencia como tautologías, el determinismo del autómata y las respuestas de aprobar, ajustar y rechazar.")
H2("Ventajas y desventajas")
P("La principal ventaja es que la verificación es exhaustiva: la tabla de verdad revisa todas las combinaciones, así que no depende de probar casos al azar, y detecta estados muertos antes del despliegue. Además explica cada decisión, ofrece una contraoferta cuando el error es corregible y separa la lógica de la interfaz, lo que permite reutilizarla. Como desventajas, las tablas de verdad crecen como 2ᵏ; con las 8 proposiciones del modelo son a lo sumo 256 filas, pero el método no escalaría a decenas de variables. Tampoco comprueba que los datos de los oráculos, la IA o los sensores sean ciertos: los toma como entradas confiables. Finalmente, las tasas y los límites del catálogo son ilustrativos y no provienen de una entidad financiera.")

# ================================================== CONCLUSIONES
H1("Conclusiones y recomendaciones")
H2("Conclusiones")
P("El algoritmo cumple el objetivo del proyecto: en los tres casos distinguió correctamente entre aprobar, ajustar y rechazar, y detectó la contradicción que habría dejado el dinero atrapado. Las tablas de verdad permiten encontrar los estados muertos; las reglas de inferencia convierten requisitos como “no se paga sin saldo ni evidencia” en tautologías que se pueden comprobar, y no solo leer; y el autómata, con guardas que forman una partición, garantiza que en cada situación hay una sola transición y que el contrato puede llegar a su final. La limitación principal es el crecimiento exponencial de las tablas de verdad y la dependencia de datos externos confiables.")
H2("Recomendaciones")
P("Para escalar el método a contratos con muchas variables conviene reemplazar las tablas de verdad por un solucionador SAT. También sería valioso conectar el verificador con un generador de código para la cadena de bloques, siguiendo la idea de máquinas de estados de Jurgelaitis et al. (2022), y con oráculos reales. Las tasas y coberturas deberían calibrarse con datos de entidades financieras, y el lenguaje de condiciones podría aceptar comparaciones numéricas y fechas, como “saldo > X y fecha > Y”. El método es especialmente eficiente en contratos con pocas variables y muchas etapas, como los préstamos por hitos, donde cada fórmula es pequeña pero todo el contrato debe garantizar que nunca se bloquee.")

# ================================================== REFERENCIAS
salto()
H1("Referencias")
REFS = [
 "Atzei, N., Bartoletti, M., & Cimoli, T. (2017). A survey of attacks on Ethereum smart contracts (SoK). En M. Maffei & M. Ryan (Eds.), *Principles of security and trust (POST 2017)* (pp. 164–186). Springer. https://doi.org/10.1007/978-3-662-54455-6_8",
 "Epp, S. S. (2019). *Discrete mathematics with applications* (5.ª ed.). Cengage Learning.",
 "Hamledari, H., & Fischer, M. (2021). Construction payment automation using blockchain-enabled smart contracts and robotic reality capture technologies. *Automation in Construction, 132*, Artículo 103926. https://doi.org/10.1016/j.autcon.2021.103926",
 "Hopcroft, J. E., Motwani, R., & Ullman, J. D. (2006). *Introduction to automata theory, languages, and computation* (3.ª ed.). Pearson.",
 "Huth, M., & Ryan, M. (2004). *Logic in computer science: Modelling and reasoning about systems* (2.ª ed.). Cambridge University Press.",
 "Jurgelaitis, M., Čeponienė, L., & Butkienė, R. (2022). Solidity code generation from UML state machines in model-driven smart contract development. *IEEE Access, 10*, 33465–33481. https://doi.org/10.1109/ACCESS.2022.3162227",
 "Rosen, K. H. (2019). *Discrete mathematics and its applications* (8.ª ed.). McGraw-Hill Education.",
 "Szabo, N. (1997). Formalizing and securing relationships on public networks. *First Monday, 2*(9). https://doi.org/10.5210/fm.v2i9.548",
 "Yeoh, W., Lee, A. S. H., Ng, C., Popovič, A., & Han, Y. (2024). Examining the acceptance of blockchain by real estate buyers and sellers. *Information Systems Frontiers, 26*(3), 1121–1137. https://doi.org/10.1007/s10796-023-10411-8",
]
for r in REFS:
    p = fmt(doc.add_paragraph(), 2.0, sangria=False); p.paragraph_format.left_indent = Inches(0.5); p.paragraph_format.first_line_indent = Inches(-0.5)
    runs(p, r)

# ---- control: toda referencia listada debe estar citada en el texto
idx = [i for i, pp in enumerate(doc.paragraphs) if pp.text == "Referencias"][-1]
cuerpo = "\n".join(pp.text for pp in doc.paragraphs[:idx])
faltan = [re.match(r"([^,]+),", r).group(1) for r in REFS if re.match(r"([^,]+),", r).group(1) not in cuerpo]
assert not faltan, f"Referencias sin cita en el texto: {faltan}"
doc.save(SALIDA)
print("OK", SALIDA, "referencias:", len(REFS))
