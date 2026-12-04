"""Autómata finito determinista (máquina de estados) del contrato inteligente.

Estados:
    E0          Contrato aprobado (aún no desplegado)
    E1 … En     Etapa i en ejecución, esperando validación del hito
    EF          Contrato finalizado: se liberó el 100 % de los fondos
    EL          Incumplimiento grave: se ejecuta la garantía (terminal)

Alfabeto (cada símbolo es una fórmula sobre la guarda Gi de la etapa):
    desplegar   el contrato se publica en la blockchain
    σ_ok        Gi ∧ Q      cumple el hito dentro del plazo  -> libera fondos
    σ_tarde     Gi ∧ ¬Q     cumple el hito fuera de plazo   -> libera fondos + penalización
    σ_no        ¬Gi ∧ ¬X    no cumple, dentro de tolerancia -> no libera fondos
    σ_grave     ¬Gi ∧ X     no cumple y excede la tolerancia -> ejecuta la garantía
"""

from __future__ import annotations

from collections import deque

from . import logica as L

INICIAL, FINAL, LIQUIDADO = "E0", "EF", "EL"
ALFABETO = ["desplegar", "σ_ok", "σ_tarde", "σ_no", "σ_grave"]

_Q, _X = L.Var("Q"), L.Var("X")


def guardas_simbolos(guarda):
    """Fórmula que habilita cada símbolo dentro de un estado de etapa."""
    return {
        "σ_ok": L.y(guarda, _Q),
        "σ_tarde": L.y(guarda, L.No(_Q)),
        "σ_no": L.y(L.No(guarda), L.No(_X)),
        "σ_grave": L.y(L.No(guarda), _X),
    }


class AFD:
    def __init__(self, estados, alfabeto, delta, inicial, finales, etiquetas=None):
        self.estados = list(estados)
        self.alfabeto = list(alfabeto)
        self.delta = dict(delta)  # (estado, símbolo) -> estado
        self.inicial = inicial
        self.finales = set(finales)
        self.etiquetas = etiquetas or {}
        # Aristas que nunca pueden dispararse porque su guarda es una contradicción.
        self.deshabilitadas: set[tuple[str, str]] = set()

    def es_total(self) -> bool:
        return all((q, a) in self.delta for q in self.estados for a in self.alfabeto)

    def transitar(self, estado, simbolo):
        return self.delta[(estado, simbolo)]

    def sucesores(self, q):
        return {
            self.delta[(q, a)] for a in self.alfabeto
            if (q, a) in self.delta and (q, a) not in self.deshabilitadas
        }

    def alcanzables(self, desde=None) -> set[str]:
        inicio = desde or self.inicial
        vistos, cola = {inicio}, deque([inicio])
        while cola:
            for s in self.sucesores(cola.popleft()):
                if s not in vistos:
                    vistos.add(s)
                    cola.append(s)
        return vistos

    def estados_muertos(self, objetivo) -> list[str]:
        """Estados alcanzables desde los que nunca se llega a `objetivo`.

        Los estados terminales de diseño (p. ej. liquidación) no cuentan como
        muertos: son salidas previstas del contrato, no trampas.
        """
        return [
            q for q in self.estados
            if q in self.alcanzables() and q not in self.finales and objetivo not in self.alcanzables(q)
        ]

    def camino(self, origen, destino):
        """Camino más corto (lista de (estado, símbolo, estado))."""
        previo = {origen: None}
        cola = deque([origen])
        while cola:
            q = cola.popleft()
            if q == destino:
                break
            for a in self.alfabeto:
                if (q, a) in self.deshabilitadas or (q, a) not in self.delta:
                    continue
                s = self.delta[(q, a)]
                if s not in previo:
                    previo[s] = (q, a)
                    cola.append(s)
        if destino not in previo:
            return None
        pasos, q = [], destino
        while previo[q] is not None:
            p, a = previo[q]
            pasos.append((p, a, q))
            q = p
        return list(reversed(pasos))

    def como_dict(self):
        return {
            "estados": [{"id": q, "etiqueta": self.etiquetas.get(q, q), "final": q in self.finales} for q in self.estados],
            "alfabeto": self.alfabeto,
            "inicial": self.inicial,
            "transiciones": [
                {"desde": q, "simbolo": a, "hacia": s, "habilitada": (q, a) not in self.deshabilitadas}
                for (q, a), s in self.delta.items()
                if not (q == s and a == "desplegar" and q != INICIAL) and not (q in self.finales)
            ],
        }


def construir_afd(etapas: list[dict], guardas: list) -> AFD:
    n = len(etapas)
    etapa_ids = [f"E{i}" for i in range(1, n + 1)]
    estados = [INICIAL, *etapa_ids, FINAL, LIQUIDADO]
    etiquetas = {INICIAL: "Aprobado", FINAL: "Finalizado", LIQUIDADO: "Garantía ejecutada"}
    delta = {}
    for a in ALFABETO:
        delta[(INICIAL, a)] = etapa_ids[0] if a == "desplegar" and n else INICIAL
        delta[(FINAL, a)] = FINAL
        delta[(LIQUIDADO, a)] = LIQUIDADO
    for i, q in enumerate(etapa_ids):
        etiquetas[q] = etapas[i]["nombre"]
        siguiente = etapa_ids[i + 1] if i + 1 < n else FINAL
        delta[(q, "desplegar")] = q
        delta[(q, "σ_ok")] = siguiente
        delta[(q, "σ_tarde")] = siguiente
        delta[(q, "σ_no")] = q
        delta[(q, "σ_grave")] = LIQUIDADO

    afd = AFD(estados, ALFABETO, delta, INICIAL, {FINAL, LIQUIDADO}, etiquetas)
    for q, g in zip(etapa_ids, guardas):
        for simbolo, formula in guardas_simbolos(g).items():
            if L.clasificar(formula) == "contradicción":
                afd.deshabilitadas.add((q, simbolo))
    return afd


def verificar(afd: AFD, guardas: list) -> dict:
    """Verificación formal: determinismo, alcanzabilidad y estados muertos."""
    particiones = []
    for i, g in enumerate(guardas, start=1):
        p = L.es_particion(list(guardas_simbolos(g).values()))
        particiones.append({"estado": f"E{i}", "excluyentes": p["excluyentes"], "exhaustivas": p["exhaustivas"]})

    alcanzables = afd.alcanzables()
    inalcanzables = [q for q in afd.estados if q not in alcanzables]
    muertos = afd.estados_muertos(FINAL)
    camino = afd.camino(INICIAL, FINAL)
    return {
        "total": afd.es_total(),
        "determinista": all(p["excluyentes"] and p["exhaustivas"] for p in particiones),
        "particiones": particiones,
        "alcanzables": sorted(alcanzables, key=afd.estados.index),
        "inalcanzables": inalcanzables,
        "estados_muertos": muertos,
        "final_alcanzable": camino is not None,
        "camino_exito": [{"desde": a, "simbolo": s, "hacia": b} for a, s, b in (camino or [])],
    }
