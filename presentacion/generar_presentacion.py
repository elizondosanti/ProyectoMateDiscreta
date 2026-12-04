"""Genera Presentacion.pptx (15 min, dos presentadores, notas con técnica Feynman)."""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(RAIZ, "informe", "img")
URL = "https://proyecto-mate-discreta-selizondob-2752.vercel.app"
INK, MUTED, LINE, SOFT = RGBColor(0x37,0x35,0x2F), RGBColor(0x78,0x76,0x71), RGBColor(0xE3,0xE2,0xDE), RGBColor(0xF7,0xF6,0xF3)
BLUE, GREEN, RED, AMBER = RGBColor(0x2E,0x6F,0xD8), RGBColor(0x2F,0x7D,0x4F), RGBColor(0xC0,0x39,0x2B), RGBColor(0xB7,0x79,0x1F)
JOSUE, SANTI = "Josue", "Santiago"

prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
blank = prs.slide_layouts[6]

def txt(sl, x, y, w, h, texto, size=20, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font="Calibri", head=False):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    tf.vertical_anchor = anchor
    lines = texto if isinstance(texto, list) else [texto]
    for i, l in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; r = p.add_run(); r.text = l; r.font.size = Pt(size); r.font.bold = bold or (head and i == 0); r.font.color.rgb = (BLUE if (head and i == 0) else color); r.font.name = font
        p.space_after = Pt(6)
    return tb

def box(sl, x, y, w, h, fill=SOFT, line=LINE, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = sl.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = fill; s.line.color.rgb = line; s.line.width = Pt(1)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE: s.adjustments[0] = 0.08
    s.shadow.inherit = False
    return s

def box_text(sl, x, y, w, h, texto, size=16, fill=SOFT, color=INK, bold=False, line=LINE):
    s = box(sl, x, y, w, h, fill, line); tf = s.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    lines = texto if isinstance(texto, list) else [texto]
    for i, l in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = l; r.font.size = Pt(size); r.font.color.rgb = color; r.font.bold = bold; r.font.name = "Calibri"
    return s

def arrow(sl, x1, y1, x2, y2, color=MUTED):
    c = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color; c.line.width = Pt(1.75)
    ln = c.line._get_or_add_ln(); from lxml import etree
    tail = etree.SubElement(ln, "{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd"); tail.set("type", "triangle")

def slide(titulo, quien, minutos, notas, subtitulo=None):
    sl = prs.slides.add_slide(blank)
    txt(sl, 0.6, 0.4, 12, 0.9, titulo, 34, True)
    if subtitulo: txt(sl, 0.6, 1.2, 12, 0.5, subtitulo, 18, False, MUTED)
    txt(sl, 0.6, 7.0, 8, 0.4, "Matemática Discreta I · Verificación formal de contratos inteligentes", 11, False, MUTED)
    txt(sl, 10.4, 7.0, 2.4, 0.4, f"Presenta: {quien}", 11, False, MUTED, PP_ALIGN.RIGHT)
    sl.notes_slide.notes_text_frame.text = f"[{quien} · ~{minutos} min]\n\n{notas}"
    return sl

# 1 ---------------------------------------------------------------- portada
sl = prs.slides.add_slide(blank)
txt(sl, 0.9, 2.0, 11.5, 1.6, "Verificación formal de contratos inteligentes para préstamos inmobiliarios por etapas", 38, True)
txt(sl, 0.9, 4.0, 11, 0.5, "Josue David Angulo Frino y Santiago Elizondo Bello", 20, False, MUTED)
txt(sl, 0.9, 4.5, 11, 0.5, "FUN-03 Matemática Discreta I · Universidad CENFOTEC · Prof. Rebeca Chaves Morales", 16, False, MUTED)
sl.notes_slide.notes_text_frame.text = (f"[{SANTI} · ~0,5 min]\n\nSALUDO: nos presentamos y decimos el plan: 'En 15 minutos vamos a explicar qué problema resolvimos, qué matemática "
 "usamos, cómo funciona el programa y vamos a verlo funcionando.'\n\nREPARTO: Santiago explica el problema y la matemática (diapositivas 2 a 7). Josue explica el algoritmo, hace la demostración, "
 "cuenta las dificultades y cierra (diapositivas 8 a 12).")

# 2 ---------------------------------------------------------------- problema
sl = slide("El problema: pagar una obra por etapas", SANTI, 1.5,
 "FEYNMAN (explíquelo como a un niño): 'Imaginen que le pagan a un albañil por partes: cuando termina los cimientos le dan una parte, cuando termina las paredes otra. "
 "Hoy una persona decide si ya terminó. Eso es lento y alguien podría hacer trampa. Un contrato inteligente es un robot incorruptible que paga solo cuando se cumple la regla.'\n\n"
 "LA TRAMPA (la idea clave de todo el proyecto): 'Ese robot no se puede corregir después de encenderlo. Si la regla está mal escrita, por ejemplo pide dos cosas que no pueden pasar a la vez, "
 "el dinero queda encerrado para siempre. A eso le llamamos estado muerto.'\n\nCITAR: Szabo (1997) define el contrato inteligente; Atzei et al. (2017) muestran que un error no se corrige una vez desplegado; Hamledari y Fischer (2021) automatizan pagos de construcción.\n\n"
 "PREGUNTA PROBABLE: '¿Por qué no probarlo y ya?' Respuesta: porque una vez desplegado no hay segunda oportunidad, hay que demostrar que está bien antes.")
box_text(sl, 0.6, 1.9, 3.8, 2.2, ["Hoy", "Un perito decide si la etapa se cumplió", "Lento, subjetivo"], 18)
box_text(sl, 4.8, 1.9, 3.8, 2.2, ["Contrato inteligente", "Un programa paga solo si se cumple la regla", "Rápido, objetivo"], 18)
box_text(sl, 9.0, 1.9, 3.8, 2.2, ["El riesgo", "Si la regla es contradictoria, el dinero queda atrapado: estado muerto"], 18, RGBColor(0xFD,0xE8,0xE8), RED)
arrow(sl, 4.4, 3.0, 4.8, 3.0); arrow(sl, 8.6, 3.0, 9.0, 3.0)
txt(sl, 0.6, 4.6, 12, 1.5, ["Nuestra pregunta: ¿cómo demostramos, antes de desplegar el contrato, que no tiene contradicciones ni estados muertos?",
 "Nuestra respuesta: un evaluador en Python basado en lógica y matemática discreta."], 22, False, INK)

# 3 ---------------------------------------------------------------- qué hace
sl = slide("Qué hace el programa", SANTI, 1.0,
 "FEYNMAN: 'Es como un revisor de contratos que nunca se cansa. Usted le dice: quiero un préstamo de tanto, para una casa, en tantas etapas, y cada etapa paga cuando se cumple esto. "
 "El programa revisa la lógica y contesta una de tres cosas: aprobado, aprobado con ajustes, o rechazado con el motivo.'\n\n"
 "Mostrar con el dedo los tres resultados. Decir que más adelante lo vemos funcionando con tres ejemplos reales.\n\n"
 "DATO: 52 tipos de proyecto (casa, torre, hotel, hospital...). El usuario nunca ve la matemática, solo el resultado; la matemática es lo que pasa por dentro.")
box_text(sl, 0.6, 2.0, 3.6, 1.8, ["Entrada", "Tipo de proyecto, monto, plazo, garantía y etapas con su % y su condición"], 17)
box_text(sl, 4.9, 2.0, 3.6, 1.8, ["Verificación formal", "Tablas de verdad, equivalencias, inferencia, cuantificadores, autómata"], 17, RGBColor(0xE8,0xF0,0xFE), BLUE)
arrow(sl, 4.2, 2.9, 4.9, 2.9)
box_text(sl, 9.2, 1.4, 3.5, 1.1, ["Aprobado"], 20, RGBColor(0xE6,0xF4,0xEA), GREEN, True)
box_text(sl, 9.2, 2.7, 3.5, 1.1, ["Aprobado con ajustes"], 20, RGBColor(0xFF,0xF4,0xD6), AMBER, True)
box_text(sl, 9.2, 4.0, 3.5, 1.1, ["Rechazado + motivo"], 20, RGBColor(0xFD,0xE8,0xE8), RED, True)
arrow(sl, 8.5, 2.9, 9.2, 1.95); arrow(sl, 8.5, 2.9, 9.2, 3.25); arrow(sl, 8.5, 2.9, 9.2, 4.55)
txt(sl, 0.6, 4.3, 8, 1.2, "Lógica escrita en Python. La página web solo muestra lo que Python calcula.", 18, False, MUTED)

# 4 ---------------------------------------------------------------- variables
sl = slide("Las variables del proyecto", SANTI, 1.0,
 "FEYNMAN: 'Cada obra es distinta, así que el programa tiene perillas. Son cinco: cuántas etapas, qué porcentaje del dinero va en cada una, qué condición hay que cumplir para cobrar, "
 "cuántos días tiene cada etapa, y cuánto dinero es el préstamo y cuánta garantía deja el cliente.'\n\n"
 "Aclarar los símbolos: n = número de etapas, pct = porcentaje, G con subíndice i = la condición de la etapa i, M = monto, G = garantía. "
 "Reglas: los porcentajes suman 100 y la garantía cubre un mínimo del monto (30 % para una casa).\n\n"
 "Las letras P, R, O, C... son las 'preguntas' que contesta el contrato: P es 'hay saldo', R es 'la IA validó la evidencia', O es 'los oráculos coinciden', C es 'la garantía alcanza'.")
rows = [("n", "Número de etapas", "3 a 8 en una casa"), ("pctᵢ", "% de fondos de la etapa i", "suman 100 %"), ("Gᵢ", "Condición de desembolso", "fórmula lógica con P, R, O, C…"),
        ("días", "Plazo de cada etapa", "antes de penalizar"), ("M y garantía", "Monto y colateral", "cobertura mínima según riesgo")]
for i, (a, b, c) in enumerate(rows):
    y = 1.8 + i * 0.95
    box_text(sl, 0.6, y, 2.2, 0.8, a, 20, RGBColor(0xE8,0xF0,0xFE), BLUE, True); txt(sl, 3.0, y + 0.12, 5, 0.6, b, 20, True); txt(sl, 8.0, y + 0.15, 5, 0.6, c, 18, False, MUTED)

# 5 ---------------------------------------------------------------- tablas de verdad
sl = slide("Tabla de verdad: probar todas las posibilidades", SANTI, 1.5,
 "FEYNMAN: 'Una tabla de verdad es revisar todos los casos posibles, sin dejar ninguno. Si tengo dos preguntas, P (hay saldo) y R (hay evidencia), hay cuatro combinaciones. "
 "La regla P y R solo da verdadero en una: cuando las dos son verdaderas. Si hay k preguntas, son 2 elevado a k filas.'\n\n"
 "POR QUÉ SIRVE: 'No dependemos de probar algunos casos y esperar. La tabla revisa todos. Así sabemos con certeza si una regla es una tautología (siempre verdadera), "
 "una contingencia (a veces sí, a veces no, que es lo normal en un desembolso) o una contradicción (nunca verdadera).'\n\n"
 "CITAR: Rosen (2019).\n\nPREGUNTA PROBABLE: '¿No se vuelve enorme?' Respuesta: nuestro modelo usa a lo sumo 8 proposiciones, o sea 256 filas, instantáneo. "
 "Con decenas de variables habría que usar un solucionador SAT (lo ponemos como recomendación).")
tbl = sl.shapes.add_table(5, 3, Inches(0.8), Inches(2.0), Inches(5.6), Inches(3.2)).table
for j, h in enumerate(["P", "R", "P ∧ R"]): tbl.cell(0, j).text = h
for i, (p, r) in enumerate([("V","V"),("V","F"),("F","V"),("F","F")], 1):
    for j, v in enumerate([p, r, "V" if (p == "V" and r == "V") else "F"]): tbl.cell(i, j).text = v
for i in range(5):
    for j in range(3):
        c = tbl.cell(i, j); c.fill.solid(); c.fill.fore_color.rgb = SOFT if i else RGBColor(0xE8,0xF0,0xFE)
        for p in c.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs: r.font.size = Pt(22); r.font.bold = (i == 0); r.font.color.rgb = INK; r.font.name = "Calibri"
txt(sl, 7.0, 1.9, 5.8, 4.5, ["Tres tipos de fórmula", "Tautología: siempre verdadera", "Contingencia: a veces sí, a veces no (lo normal en un pago)", "Contradicción: siempre falsa, nunca paga",
 "Con k variables hay 2ᵏ filas. Nuestro modelo tiene a lo sumo 8, o sea 256 filas."], 20, head=True)

# 6 ---------------------------------------------------------------- estado muerto
sl = slide("Contradicción = estado muerto", SANTI, 1.5,
 "ESTE ES EL CORAZÓN DEL PROYECTO. FEYNMAN: 'Imaginen un candado que solo abre si la llave está y no está al mismo tiempo. Eso es imposible, entonces nunca abre. "
 "En el contrato: si la regla de los cimientos dice hay saldo Y NO hay saldo, nunca se cumple, y el dinero queda atrapado para siempre.'\n\n"
 "Mostrar la tabla: la columna final es F en todas las filas. Eso la delata como contradicción. El programa la detecta y rechaza el préstamo antes de que se despliegue nada.\n\n"
 "Conectar con la matemática: contradicción es una fórmula falsa en todas las filas; estado muerto es el nombre que le damos en el contrato al sitio donde el dinero nunca sale.")
tbl = sl.shapes.add_table(3, 2, Inches(0.8), Inches(2.0), Inches(4.2), Inches(2.4)).table
for j, h in enumerate(["P", "P ∧ ¬P"]): tbl.cell(0, j).text = h
for i, v in enumerate(["V", "F"], 1): tbl.cell(i, 0).text = v; tbl.cell(i, 1).text = "F"
for i in range(3):
    for j in range(2):
        c = tbl.cell(i, j); c.fill.solid(); c.fill.fore_color.rgb = (RGBColor(0xFD,0xE8,0xE8) if (j == 1 and i) else (SOFT if i else RGBColor(0xE8,0xF0,0xFE)))
        for p in c.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs: r.font.size = Pt(24); r.font.bold = (i == 0); r.font.color.rgb = INK; r.font.name = "Calibri"
txt(sl, 5.6, 1.9, 7.2, 4.8, ["La condición de los cimientos dice: hay saldo Y NO hay saldo.", "Es falsa en todas las filas: contradicción.",
 "Resultado: el contrato nunca paga esa etapa y el dinero queda atrapado.", "El programa la detecta y rechaza la solicitud con el motivo, antes de desplegar el contrato."], 22)

# 7 ---------------------------------------------------------------- equivalencias e inferencia
sl = slide("Equivalencias y reglas de inferencia", SANTI, 1.5,
 "TRANSICIÓN: Santiago termina aquí y pasa la palabra a Josue.\n\n"
 "FEYNMAN equivalencias: 'Dos fórmulas son equivalentes si dicen lo mismo con otras palabras. De Morgan: que NO se cumplan las cuatro condiciones juntas es lo mismo que decir que falla al menos una. "
 "El programa usa eso para calcular cuándo una etapa NO paga, y lo comprueba con una tabla de verdad.'\n\n"
 "FEYNMAN inferencia: 'Una regla de inferencia es un razonamiento que siempre funciona. Modus ponens: si la regla dice que con saldo y evidencia se paga, y hay saldo y evidencia, entonces se paga. "
 "Lo importante: el programa demuestra que toda etapa que paga necesariamente tiene saldo y evidencia. Y el silogismo hipotético encadena etapa 1 lleva a 2, 2 lleva a 3... hasta el final: demuestra que el contrato puede terminar.'\n\n"
 "CITAR: Rosen (2019), Epp (2019), Huth y Ryan (2004).")
box_text(sl, 0.6, 1.8, 6.0, 2.4, ["Equivalencia (De Morgan)", "¬(P ∧ R ∧ O ∧ C)  ≡  ¬P ∨ ¬R ∨ ¬O ∨ ¬C", "No paga = falla al menos una condición"], 19, RGBColor(0xE8,0xF0,0xFE), BLUE)
box_text(sl, 6.9, 1.8, 5.8, 2.4, ["Modus ponens", "Si (P ∧ R) → T  y  P ∧ R  entonces T", "Si se cumple la condición, se transfiere"], 19)
box_text(sl, 0.6, 4.5, 6.0, 2.0, ["Simplificación", "(P ∧ R ∧ O ∧ C) ⊨ P   y   ⊨ R", "Ninguna etapa paga sin saldo ni evidencia"], 19)
box_text(sl, 6.9, 4.5, 5.8, 2.0, ["Silogismo hipotético", "(E₁→E₂) ∧ … ∧ (E₅→E_F) ⟹ (E₁→E_F)", "El contrato puede llegar hasta el final"], 19)

# 8 ---------------------------------------------------------------- cuantificadores y autómata
sl = slide("Cuantificadores y autómata: el contrato como máquina de estados", JOSUE, 2.0,
 "FEYNMAN autómata: 'Piensen en un juego de mesa. Hay casillas (estados) y reglas para moverse de una a otra. Nuestro contrato empieza en E0 (aprobado), avanza etapa por etapa y termina en EF (finalizado). "
 "Si el cliente incumple gravemente, cae en EL: se ejecuta la garantía.'\n\n"
 "DETERMINISTA: 'En cada casilla, la situación siempre cae en exactamente una de cuatro: cumplió a tiempo, cumplió tarde, no cumplió o incumplió gravemente. Ni una más, ni dos a la vez. "
 "Eso es una partición de conjuntos, y por eso el contrato nunca se queda sin saber qué hacer.'\n\n"
 "ESTADO MUERTO en el autómata: una casilla de la que no se puede salir. El programa recorre el mapa con una búsqueda en anchura (BFS) y comprueba que desde E0 se llega a EF y que no hay casillas atrapadas.\n\n"
 "CUANTIFICADORES: 'Para todo i en las etapas, el porcentaje es al menos 5 por ciento. Existe una etapa de anticipo dentro del máximo. Son 14 verificaciones que deciden aprobar, ajustar o rechazar.'\n\n"
 "CITAR: Hopcroft et al. (2006) para autómatas y alcanzabilidad; Epp (2019) para particiones; Jurgelaitis et al. (2022) para modelar el contrato como máquina de estados.")
xs = [0.6, 2.35, 4.1, 5.85, 7.6, 9.35]; labs = ["E₀\nAprobado", "E₁\nEtapa 1", "E₂\nEtapa 2", "···", "Eₙ\nÚltima", "E_F\nFinalizado"]
for i, (x, l) in enumerate(zip(xs, labs)):
    fill = RGBColor(0xE6,0xF4,0xEA) if i == 5 else (RGBColor(0xE8,0xF0,0xFE) if i == 0 else SOFT)
    box_text(sl, x, 1.9, 1.5, 1.2, l.split("\n"), 15, fill, INK)
    if i < 5: arrow(sl, x + 1.5, 2.5, xs[i + 1], 2.5)
box_text(sl, 5.85, 4.0, 2.6, 1.0, ["E_L", "Garantía ejecutada"], 15, RGBColor(0xFD,0xE8,0xE8), RED)
arrow(sl, 5.0, 3.1, 6.2, 4.0, RED); txt(sl, 3.0, 3.6, 3, 0.4, "incumplimiento grave", 13, False, RED)
txt(sl, 0.6, 4.1, 5.0, 2.8, ["En cada estado, 4 situaciones posibles: a tiempo, tarde, no cumplida, incumplimiento grave: una partición.",
 "BFS: de E₀ se llega a E_F y no hay casillas atrapadas."], 17)
txt(sl, 9.0, 3.9, 3.9, 3, ["Cuantificadores", "∀ etapa: pct ≥ 5 %", "∀ etapa: Gᵢ no es contradicción", "14 verificaciones deciden aprobar, ajustar o rechazar"], 17, head=True)

# 9 ---------------------------------------------------------------- diagrama de flujo
sl = slide("El algoritmo: diagrama de flujo", JOSUE, 1.5,
 "FEYNMAN: 'Esto es la receta paso a paso. Primero leemos las condiciones. Si alguna está mal escrita, rechazamos. Después hacemos las tablas de verdad; si hay una contradicción, rechazamos. "
 "Luego revisamos monto, garantía y plazo. Si solo fallan cosas corregibles, como que los porcentajes no suman 100, armamos una contraoferta. Al final comprobamos el autómata y las inferencias. "
 "Si todo está bien, calculamos la tasa y la cuota.'\n\n"
 "Señalar los rombos: cada rombo es una pregunta de sí o no. A la derecha están todas las salidas de rechazo. El orden importa: primero lo más grave.\n\n"
 "El diagrama también está en la página /algoritmo de la aplicación, junto con el seudocódigo.")
sl.shapes.add_picture(os.path.join(RAIZ, "static", "diagrama_flujo.png"), Inches(4.2), Inches(1.15), height=Inches(5.8))
txt(sl, 0.6, 2.0, 3.4, 4, ["Cada rombo es una pregunta de sí o no.", "Las salidas a la derecha son rechazos con su motivo.", "El orden va de lo más grave a lo corregible."], 17)

# 10 --------------------------------------------------------------- casos
sl = slide("Demostración: tres casos de prueba", JOSUE, 3.0,
 f"DEMO EN VIVO (preparar antes: abrir {URL} o http://localhost:8000, y tener las capturas de esta diapositiva como respaldo si falla internet).\n\n"
 "CASO 1 (botón 'Caso 1'): casa de 150 000 USD, cinco etapas, condición P y R y O y C. Resultado: APROBADO, tasa 8,2 %, cuota 1 273,39 USD en 240 meses. "
 "Decir: 'Todas las condiciones son contingencias, el autómata es determinista y llega al final.'\n\n"
 "CASO 2 (botón 'Caso 2'): igual, pero la etapa de cimientos dice P y no P. Resultado: RECHAZADO por contradicción. Decir: 'Aquí el programa nos salva de un contrato donde el dinero queda atrapado.'\n\n"
 "CASO 3 (botón 'Caso 3'): tres etapas con 50, 30 y 30 por ciento. Suma 110 y el anticipo de 50 es demasiado. Resultado: APROBADO CON AJUSTES, 20, 40 y 40 por ciento. "
 "Decir: 'No es una contradicción, solo un error corregible; el programa propone la corrección.'\n\n"
 "Si algo falla en vivo: no entrar en pánico, mostrar las capturas de esta diapositiva y explicar el resultado.")
for i, (f, t, c) in enumerate([("caso1_resultado.png", "Caso 1: aprobado", GREEN), ("caso2_resultado.png", "Caso 2: rechazado", RED), ("caso3_resultado.png", "Caso 3: con ajustes", AMBER)]):
    x = 0.5 + i * 4.2
    sl.shapes.add_picture(os.path.join(IMG, f), Inches(x), Inches(1.9), width=Inches(4.0))
    txt(sl, x, 1.35, 4.0, 0.5, t, 20, True, c)

# 11 --------------------------------------------------------------- dificultades
sl = slide("Dificultades y modificaciones finales", JOSUE, 1.5,
 "SER HONESTOS (esto es lo que pide la consigna: retos y cambios). Contar con naturalidad:\n"
 "- Pasamos de un enfoque con 'ejecución del contrato' a uno solo de verificación, porque eso era lo que pedía la consigna (verificar, no simular).\n"
 "- Quitamos las criptomonedas como colateral: la garantía es un monto en dólares.\n"
 "- Ajustar porcentajes automáticamente fue difícil: hay que respetar el mínimo y el máximo por etapa y que siga sumando 100. Lo resolvimos fusionando o dividiendo etapas y repartiendo el exceso.\n"
 "- El diagrama de flujo del primer avance no coincidía con el código; lo rehicimos para que sea fiel.\n"
 "- Los datos de oráculos, IA e IoT son proposiciones lógicas, no servicios reales: lo decimos claramente.\n"
 "[Cada uno puede añadir una dificultad propia que sí vivió.]")
txt(sl, 0.6, 1.8, 6.0, 5, ["Dificultades", "Verificar sin simular: acotar el alcance a la consigna.", "Ajustar porcentajes sin romper el 100 %.", "Hacer que el diagrama de flujo coincida con el código.",
 "Decidir qué es rechazo y qué es ajuste."], 20, head=True)
txt(sl, 7.0, 1.8, 5.8, 5, ["Modificaciones finales", "Casos de prueba listos en la página.", "Diagrama de flujo y seudocódigo dentro de la aplicación.", "25 pruebas automáticas.",
 "Publicado en internet y en GitHub."], 20, head=True)

# 12 --------------------------------------------------------------- conclusiones
sl = slide("Conclusiones y recomendaciones", JOSUE, 1.5,
 "CIERRE GRUPAL. Decir con palabras propias:\n"
 "1) Cumplimos el objetivo: el programa distingue entre aprobar, ajustar y rechazar, y detecta el estado muerto antes de desplegar.\n"
 "2) Lo que aprendimos: la lógica no es abstracta; una contradicción en una fórmula es, literalmente, dinero atrapado.\n"
 "3) Limitaciones, con honestidad: las tablas de verdad crecen exponencialmente, y el programa supone que los datos de oráculos, IA y sensores son verdaderos.\n"
 "4) Mejoras: un solucionador SAT para muchas variables, conectar con oráculos reales y con un generador de código de la cadena de bloques, y calibrar las tasas con una entidad financiera.\n\n"
 "Terminar: 'Gracias. ¿Preguntas?'\n\n"
 "PREGUNTAS PROBABLES:\n"
 "- ¿Qué pasa con los datos que ingresa el usuario? No se guardan; se evalúan en memoria y se devuelve el resultado.\n"
 "- ¿Las tasas son reales? No, son ilustrativas.\n"
 "- ¿Por qué Python y no Solidity? Porque el proyecto verifica la lógica antes de desplegar; generar Solidity sería una mejora futura.")
txt(sl, 0.6, 1.8, 6.0, 5, ["Conclusiones", "Detecta contradicciones y estados muertos antes de desplegar.", "Una contradicción en la fórmula es dinero atrapado en el contrato.", "Verificación exhaustiva: revisa todos los casos, no algunos."], 20, head=True)
txt(sl, 7.0, 1.8, 5.8, 5, ["Limitaciones y mejoras", "Las tablas de verdad crecen como 2ᵏ: usar un solucionador SAT.", "Los datos de oráculos, IA e IoT se asumen ciertos.", "Conectar con oráculos reales y generar código para la cadena de bloques."], 20, head=True)

# 13 --------------------------------------------------------------- preguntas
sl = prs.slides.add_slide(blank)
txt(sl, 0.9, 2.6, 11.5, 1.2, "Gracias. ¿Preguntas?", 44, True)
txt(sl, 0.9, 4.0, 11.5, 1.5, [f"Aplicación: {URL}", "Código: github.com/elizondosanti/ProyectoMateDiscreta"], 18, False, MUTED)
sl.notes_slide.notes_text_frame.text = "Responder preguntas. Ver las preguntas probables en las notas de la diapositiva 12. Si no saben algo, decirlo con honestidad y explicar cómo lo averiguarían."

prs.save(os.path.join(RAIZ, "presentacion", "Presentacion.pptx")); print("OK 13 diapositivas")
