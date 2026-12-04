"""Motor de lógica proposicional.

Permite escribir condiciones de desembolso como fórmulas (p. ej. ``P ∧ R ∧ O``),
generar su tabla de verdad, clasificarlas (tautología, contingencia o
contradicción), comprobar equivalencias, consecuencias lógicas y particiones.

Sintaxis aceptada (se pueden mezclar):
    negación      ¬  !  ~  not  no
    conjunción    ∧  &  and  y
    disyunción    ∨  |  or
    implicación   →  ->  =>
    bicondicional ↔  <->  <=>
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass

# Proposiciones atómicas que el contrato sabe evaluar (vienen de oráculos, IA, IoT).
PROPOSICIONES = {
    "P": "Saldo del contrato suficiente para el desembolso de la etapa",
    "R": "Evidencia de avance validada por IA (fotos, drones, planos)",
    "O": "Consenso de oráculos descentralizados (≥ 2 de 3 fuentes)",
    "C": "Garantía por encima del umbral de cobertura",
    "S": "Sensores IoT en el sitio reportan datos consistentes",
    "H": "Inspección humana de respaldo aprobada",
    "Q": "Etapa cumplida dentro del plazo estipulado",
    "X": "Retraso excede la tolerancia máxima",
}


class ErrorFormula(ValueError):
    pass


# ----------------------------------------------------------------- AST


@dataclass(frozen=True)
class Var:
    nombre: str

    def evaluar(self, v):
        return v[self.nombre]

    def __str__(self):
        return self.nombre


@dataclass(frozen=True)
class No:
    a: object

    def evaluar(self, v):
        return not self.a.evaluar(v)

    def __str__(self):
        return f"¬{_envolver(self.a, No)}"


@dataclass(frozen=True)
class Binaria:
    op: str
    a: object
    b: object

    def evaluar(self, v):
        x, y = self.a.evaluar(v), self.b.evaluar(v)
        if self.op == "∧":
            return x and y
        if self.op == "∨":
            return x or y
        if self.op == "→":
            return (not x) or y
        return x == y  # ↔

    def __str__(self):
        return f"{_envolver(self.a, self)} {self.op} {_envolver(self.b, self)}"


@dataclass(frozen=True)
class Constante:
    valor: bool

    def evaluar(self, v):
        return self.valor

    def __str__(self):
        return "⊤" if self.valor else "⊥"


_PRECEDENCIA = {"↔": 1, "→": 2, "∨": 3, "∧": 4}


def _envolver(hijo, padre):
    if isinstance(hijo, Binaria):
        p_padre = 5 if padre is No else _PRECEDENCIA[padre.op]
        asociativa = padre is not No and hijo.op == padre.op and hijo.op in ("∧", "∨")
        if _PRECEDENCIA[hijo.op] <= p_padre and not asociativa:
            return f"({hijo})"
    return str(hijo)


def variables(formula) -> list[str]:
    encontradas = set()

    def visitar(n):
        if isinstance(n, Var):
            encontradas.add(n.nombre)
        elif isinstance(n, No):
            visitar(n.a)
        elif isinstance(n, Binaria):
            visitar(n.a)
            visitar(n.b)

    visitar(formula)
    orden = list(PROPOSICIONES)
    return sorted(encontradas, key=lambda x: (orden.index(x) if x in orden else 99, x))


# -------------------------------------------------------------- parser

_SINONIMOS = [
    (r"<->|<=>|↔", "↔"),
    (r"->|=>|→", "→"),
    (r"&&|&|∧|\band\b|\by\b", "∧"),
    (r"\|\||\||∨|\bor\b", "∨"),  # "o" no se acepta: chocaría con la proposición O
    (r"!|~|¬|\bnot\b|\bno\b", "¬"),
    (r"\bverdadero\b|\btrue\b|⊤", "⊤"),
    (r"\bfalso\b|\bfalse\b|⊥", "⊥"),
]


def _tokenizar(texto: str) -> list[str]:
    t = texto
    for patron, simbolo in _SINONIMOS:
        t = re.sub(patron, f" {simbolo} ", t, flags=re.IGNORECASE)
    t = t.replace("(", " ( ").replace(")", " ) ")
    tokens = t.split()
    for tok in tokens:
        if tok not in {"↔", "→", "∧", "∨", "¬", "(", ")", "⊤", "⊥"} and not re.fullmatch(r"[A-Za-z]\w*", tok):
            raise ErrorFormula(f"Símbolo no reconocido: '{tok}'")
    return tokens


class _Parser:
    def __init__(self, tokens, permitidas):
        self.t = tokens
        self.i = 0
        self.permitidas = permitidas

    def ver(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def tomar(self, esperado=None):
        tok = self.ver()
        if tok is None:
            raise ErrorFormula("La fórmula termina de forma inesperada")
        if esperado and tok != esperado:
            raise ErrorFormula(f"Se esperaba '{esperado}' y se encontró '{tok}'")
        self.i += 1
        return tok

    # Precedencia: ↔ < → (asociativa a la derecha) < ∨ < ∧ < ¬
    def bicondicional(self):
        n = self.implicacion()
        while self.ver() == "↔":
            self.tomar()
            n = Binaria("↔", n, self.implicacion())
        return n

    def implicacion(self):
        n = self.disyuncion()
        if self.ver() == "→":
            self.tomar()
            return Binaria("→", n, self.implicacion())
        return n

    def disyuncion(self):
        n = self.conjuncion()
        while self.ver() == "∨":
            self.tomar()
            n = Binaria("∨", n, self.conjuncion())
        return n

    def conjuncion(self):
        n = self.negacion()
        while self.ver() == "∧":
            self.tomar()
            n = Binaria("∧", n, self.negacion())
        return n

    def negacion(self):
        if self.ver() == "¬":
            self.tomar()
            return No(self.negacion())
        return self.atomo()

    def atomo(self):
        tok = self.tomar()
        if tok == "(":
            n = self.bicondicional()
            self.tomar(")")
            return n
        if tok in ("⊤", "⊥"):
            return Constante(tok == "⊤")
        if tok in {"↔", "→", "∧", "∨", ")"}:
            raise ErrorFormula(f"Operador '{tok}' fuera de lugar")
        nombre = tok.upper()
        if self.permitidas is not None and nombre not in self.permitidas:
            raise ErrorFormula(
                f"Proposición desconocida '{tok}'. Use: {', '.join(sorted(self.permitidas))}"
            )
        return Var(nombre)


def parsear(texto: str, permitidas=PROPOSICIONES):
    if not texto or not texto.strip():
        raise ErrorFormula("La fórmula está vacía")
    p = _Parser(_tokenizar(texto), permitidas)
    arbol = p.bicondicional()
    if p.ver() is not None:
        raise ErrorFormula(f"Sobra texto a partir de '{p.ver()}'")
    return arbol


# ------------------------------------------------------- tablas de verdad


def asignaciones(nombres):
    for valores in itertools.product([True, False], repeat=len(nombres)):
        yield dict(zip(nombres, valores))


def tabla_de_verdad(formula, nombres=None):
    nombres = nombres or variables(formula)
    filas = [{"valores": a, "resultado": formula.evaluar(a)} for a in asignaciones(nombres)]
    return {"variables": nombres, "filas": filas}


def clasificar(formula, nombres=None) -> str:
    resultados = [f["resultado"] for f in tabla_de_verdad(formula, nombres)["filas"]]
    if all(resultados):
        return "tautología"
    if not any(resultados):
        return "contradicción"
    return "contingencia"


def _union_vars(*formulas):
    nombres = []
    for f in formulas:
        for v in variables(f):
            if v not in nombres:
                nombres.append(v)
    return nombres


def equivalentes(f, g) -> bool:
    """f ≡ g  ⇔  (f ↔ g) es tautología."""
    return clasificar(Binaria("↔", f, g), _union_vars(f, g)) == "tautología"


def implica(f, g) -> bool:
    """f ⊨ g  ⇔  (f → g) es tautología."""
    return clasificar(Binaria("→", f, g), _union_vars(f, g)) == "tautología"


def es_particion(formulas) -> dict:
    """Comprueba que en toda asignación exactamente una fórmula sea verdadera.

    Es la condición para que las transiciones de un estado del autómata sean
    deterministas (mutuamente excluyentes) y completas (exhaustivas).
    """
    nombres = _union_vars(*formulas)
    solapes, huecos = [], []
    for a in asignaciones(nombres):
        n = sum(1 for f in formulas if f.evaluar(a))
        if n > 1:
            solapes.append(a)
        elif n == 0:
            huecos.append(a)
    return {"excluyentes": not solapes, "exhaustivas": not huecos, "solapes": solapes, "huecos": huecos}


def y(*formulas):
    r = formulas[0]
    for f in formulas[1:]:
        r = Binaria("∧", r, f)
    return r


# ------------------------------------------------- equivalencias e inferencia


def forma_normal_negativa(f):
    """Reescribe f sólo con ¬ sobre átomos, aplicando equivalencias lógicas:

    eliminación de → y ↔, doble negación y leyes de De Morgan.
    """
    if isinstance(f, (Var, Constante)):
        return f
    if isinstance(f, Binaria):
        a, b = f.a, f.b
        if f.op == "→":  # A → B ≡ ¬A ∨ B
            return forma_normal_negativa(Binaria("∨", No(a), b))
        if f.op == "↔":  # A ↔ B ≡ (A → B) ∧ (B → A)
            return forma_normal_negativa(Binaria("∧", Binaria("→", a, b), Binaria("→", b, a)))
        return Binaria(f.op, forma_normal_negativa(a), forma_normal_negativa(b))
    g = f.a  # f = ¬g
    if isinstance(g, Var):
        return f
    if isinstance(g, Constante):
        return Constante(not g.valor)
    if isinstance(g, No):  # ¬¬A ≡ A
        return forma_normal_negativa(g.a)
    if g.op == "∧":  # ¬(A ∧ B) ≡ ¬A ∨ ¬B
        return Binaria("∨", forma_normal_negativa(No(g.a)), forma_normal_negativa(No(g.b)))
    if g.op == "∨":  # ¬(A ∨ B) ≡ ¬A ∧ ¬B
        return Binaria("∧", forma_normal_negativa(No(g.a)), forma_normal_negativa(No(g.b)))
    return forma_normal_negativa(No(forma_normal_negativa(g)))


def verificar_tautologia(nombre, formula, explicacion=""):
    """Comprueba con tabla de verdad que la fórmula de una regla es tautología."""
    nombres = variables(formula)
    tabla = tabla_de_verdad(formula, nombres)
    return {
        "regla": nombre,
        "formula": str(formula),
        "explicacion": explicacion,
        "tautologia": all(fila["resultado"] for fila in tabla["filas"]),
        "filas": len(tabla["filas"]),
    }
