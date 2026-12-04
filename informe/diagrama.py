"""Genera el diagrama de flujo del algoritmo evaluador (static/diagrama_flujo.png)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Ellipse

fig, ax = plt.subplots(figsize=(9.5, 15), dpi=170)
ax.set_xlim(0, 11.2); ax.set_ylim(0, 30.5); ax.axis("off")
AZ, GR, RJ, VD, AM = "#e8f0fe", "#f1f1ef", "#fde8e8", "#e6f4ea", "#fff4d6"

def caja(x, y, w, h, t, c=GR, fs=8):
    ax.add_patch(FancyBboxPatch((x - w/2, y - h/2), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=c, ec="#37352f", lw=1))
    ax.text(x, y, t, ha="center", va="center", fontsize=fs, linespacing=1.3)
def rombo(x, y, w, h, t, fs=7.5):
    ax.add_patch(Polygon([(x, y+h/2), (x+w/2, y), (x, y-h/2), (x-w/2, y)], fc=AM, ec="#37352f", lw=1))
    ax.text(x, y, t, ha="center", va="center", fontsize=fs, linespacing=1.25)
def ovalo(x, y, t, c=AZ):
    ax.add_patch(Ellipse((x, y), 2.4, 0.9, fc=c, ec="#37352f", lw=1)); ax.text(x, y, t, ha="center", va="center", fontsize=8.5, weight="bold")
def flecha(x1, y1, x2, y2, t=None, dx=0.12):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color="#37352f", lw=1))
    if t: ax.text((x1+x2)/2 + dx, (y1+y2)/2 + 0.12, t, fontsize=7.5, color="#37352f", weight="bold")
def linea(*p):
    ax.plot([a for a, _ in p], [b for _, b in p], color="#37352f", lw=1)

X = 4.2
ovalo(X, 29.8, "Inicio")
caja(X, 28.4, 6.2, 1.2, "Entrada: tipo de proyecto, monto M, plazo, garantía G,\netapas (nombre, % de fondos, días, condición Gᵢ)", AZ)
caja(X, 26.6, 6.2, 1.2, "Analizar sintácticamente cada condición Gᵢ\n(parser de descenso recursivo → árbol sintáctico)")
rombo(X, 24.9, 4.6, 1.5, "¿Todas las Gᵢ son\nfórmulas bien formadas?")
caja(X, 23.0, 6.2, 1.3, "Tabla de verdad de cada Gᵢ (2ⁿ filas) → clasificar:\ntautología / contingencia / contradicción", GR)
rombo(X, 21.2, 4.8, 1.6, "¿Alguna Gᵢ es contradicción?\n(estado muerto)")
caja(X, 19.4, 6.2, 1.2, "Verificar con inferencia: Gᵢ ⊨ P (saldo) y Gᵢ ⊨ R (evidencia)\nmediante la tautología Gᵢ → P  y  Gᵢ → R")
rombo(X, 17.7, 4.8, 1.5, "¿Monto, garantía, plazo y\nexigencias P, R cumplen?")
caja(X, 15.9, 6.2, 1.3, "Reglas ajustables con cuantificadores: ∀i pctᵢ ∈ [5, máx], Σ pctᵢ = 100,\nanticipo, retención final, plazos")
rombo(X, 14.2, 4.4, 1.5, "¿Cumple todas?")
caja(X, 12.4, 6.2, 1.3, "Construir contraoferta: fusionar/dividir etapas,\nproyectar porcentajes, ajustar plazos", AM)
caja(X, 10.6, 6.2, 1.3, "Equivalencias: ¬Gᵢ con De Morgan, doble negación y\neliminación de →; comprobar con tabla de verdad")
caja(X, 8.9, 6.2, 1.3, "Autómata (E0…En, EF, EL): determinismo (guardas = partición),\nalcanzabilidad por BFS, sin estados muertos")
caja(X, 7.2, 6.2, 1.3, "Reglas de inferencia: modus ponens, modus tollens, simplificación\ny silogismo hipotético E1 → … → EF (todas tautologías)")
rombo(X, 5.5, 4.6, 1.5, "¿Autómata e inferencias\nválidos?")
caja(X, 3.7, 6.2, 1.2, "Calcular tasa, cuota (sistema francés), plan de etapas\ny penalizaciones", VD)
ovalo(X, 2.2, "APROBADO /\nCON AJUSTES", VD)
ovalo(X, 0.9, "Fin")
# ramas de rechazo: un bus vertical a la derecha
BUS = 8.0
caja(9.9, 15.0, 2.0, 2.2, "RECHAZADO\ncon motivo\nconcreto", RJ, 8.5)
flecha(X, 29.35, X, 29.0); flecha(X, 27.8, X, 27.2); flecha(X, 26.0, X, 25.65)
flecha(X, 24.15, X, 23.65, "Sí"); flecha(X, 22.35, X, 22.0)
flecha(X, 20.4, X, 20.0, "No"); flecha(X, 18.8, X, 18.45); flecha(X, 16.95, X, 16.55, "Sí")
flecha(X, 15.25, X, 14.95); flecha(X, 13.45, X, 13.05, "No")
flecha(X, 11.75, X, 11.25); flecha(X, 9.95, X, 9.55); flecha(X, 8.25, X, 7.85); flecha(X, 6.55, X, 6.25)
flecha(X, 4.75, X, 4.3, "Sí"); flecha(X, 3.1, X, 2.65); flecha(X, 1.75, X, 1.35)
# Sí en "¿Cumple todas?": salta la contraoferta y entra a las equivalencias
linea((X+2.2, 14.2), (7.5, 14.2), (7.5, 10.6))
ax.annotate("", xy=(X+3.1, 10.6), xytext=(7.5, 10.6), arrowprops=dict(arrowstyle="-|>", color="#37352f", lw=1))
ax.text(6.5, 14.3, "Sí", fontsize=7.5, weight="bold")
# salidas de rechazo hacia el bus
for y, lab, dx in ((24.9, "No", X+2.3), (21.2, "Sí", X+2.4), (17.7, "No", X+2.4), (5.5, "No", X+2.3)):
    linea((dx, y), (BUS, y)); ax.text(dx+0.2, y+0.12, lab, fontsize=7.5, weight="bold")
linea((BUS, 24.9), (BUS, 5.5))
ax.annotate("", xy=(8.9, 15.0), xytext=(BUS, 15.0), arrowprops=dict(arrowstyle="-|>", color="#37352f", lw=1))
ax.set_title("Diagrama de flujo del algoritmo evaluador de contratos inteligentes", fontsize=10, weight="bold")
import sys, os
out = sys.argv[1] if len(sys.argv) > 1 else "static/diagrama_flujo.png"
fig.savefig(out, bbox_inches="tight", facecolor="white")
