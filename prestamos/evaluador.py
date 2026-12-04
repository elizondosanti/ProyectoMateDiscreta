"""Algoritmo Evaluador de Contratos Inteligentes.

Recibe la solicitud del usuario (tipo de proyecto, monto, garantía, plazo y
etapas propuestas con sus condiciones), la verifica con tablas de verdad,
equivalencias, reglas de inferencia y cuantificadores, decide si el préstamo
se aprueba, ajusta las etapas cuando la propuesta no cumple las reglas y
define las condiciones del contrato, comprobando que no tenga contradicciones
ni estados muertos.
"""

from __future__ import annotations

import math

from . import automata as A
from . import catalogo as K
from . import logica as L

CONDICION_POR_DEFECTO = "P ∧ R ∧ O ∧ C"
DIAS_MIN_ETAPA = 7
DIAS_GRACIA = 15
COMISION_APERTURA = 1.0  # % del monto
TOL = 1e-6


# Mensaje que ve el usuario cuando falla cada requisito no negociable.
MOTIVOS_RECHAZO = {
    "MONTO": "El monto está fuera del rango permitido para este tipo de proyecto",
    "GARANTIA": "La garantía no cubre el mínimo requerido",
    "PLAZO": "El plazo de pago no está permitido para este tipo de proyecto",
    "SINTAXIS": "Hay condiciones de desembolso mal escritas",
    "NO_CONTRADICCION": "Hay una condición que es una contradicción: el dinero de esa etapa jamás se liberaría",
    "EXIGE_SALDO": "Hay etapas que podrían desembolsar sin saldo suficiente (la condición no implica P)",
    "EXIGE_EVIDENCIA": "Hay etapas que podrían desembolsar sin evidencia validada (la condición no implica R)",
}


class SolicitudInvalida(ValueError):
    pass


# ------------------------------------------------------------ entrada


def _numero(valor, campo, minimo=None):
    try:
        x = float(valor)
    except (TypeError, ValueError):
        raise SolicitudInvalida(f"El campo «{campo}» debe ser numérico") from None
    if math.isnan(x) or math.isinf(x):
        raise SolicitudInvalida(f"El campo «{campo}» debe ser un número finito")
    if minimo is not None and x < minimo:
        raise SolicitudInvalida(f"El campo «{campo}» debe ser ≥ {minimo}")
    return x


def normalizar_solicitud(datos: dict) -> dict:
    if not isinstance(datos, dict):
        raise SolicitudInvalida("La solicitud debe ser un objeto JSON")
    tipo = datos.get("tipo")
    if tipo not in K.TIPOS:
        raise SolicitudInvalida("Seleccione un tipo de proyecto válido")
    etapas_in = datos.get("etapas")
    if not isinstance(etapas_in, list) or not etapas_in:
        raise SolicitudInvalida("Debe proponer al menos una etapa")
    if len(etapas_in) > 30:
        raise SolicitudInvalida("Se admiten como máximo 30 etapas en la propuesta")
    etapas = []
    for i, e in enumerate(etapas_in, start=1):
        if not isinstance(e, dict):
            raise SolicitudInvalida(f"Etapa {i} inválida")
        nombre = str(e.get("nombre") or f"Etapa {i}").strip()[:80] or f"Etapa {i}"
        etapas.append({
            "nombre": nombre,
            "porcentaje": _numero(e.get("porcentaje", 0), f"porcentaje de la etapa {i}", 0),
            "dias": int(_numero(e.get("dias", 30), f"días de la etapa {i}", 0)),
            "condicion": str(e.get("condicion") or CONDICION_POR_DEFECTO).strip()[:200],
        })
    return {
        "tipo": tipo,
        "monto": _numero(datos.get("monto"), "monto del préstamo", 0),
        "plazo_anios": int(_numero(datos.get("plazo_anios", 20), "plazo", 1)),
        "garantia": _numero(datos.get("garantia", 0), "garantía", 0),
        "etapas": etapas,
    }


# --------------------------------------------------- verificaciones formales


def _verif(codigo, formula, descripcion, cumple, detalle, tipo="ajustable"):
    return {"codigo": codigo, "formula": formula, "descripcion": descripcion,
            "cumple": bool(cumple), "detalle": detalle, "tipo": tipo}


def _fmt(x):
    return f"{x:,.2f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x)


def analizar_condiciones(etapas):
    """Parsea y analiza con tablas de verdad la guarda de cada etapa."""
    P, R = L.Var("P"), L.Var("R")
    resultado = []
    for e in etapas:
        info = {"texto": e["condicion"], "error": None}
        try:
            f = L.parsear(e["condicion"])
        except L.ErrorFormula as err:
            info["error"] = str(err)
            resultado.append(info)
            continue
        info.update({
            "formula": f,
            "normalizada": str(f),
            "clasificacion": L.clasificar(f),
            "tabla": L.tabla_de_verdad(f),
            "exige_saldo": L.implica(f, P),
            "exige_evidencia": L.implica(f, R),
            "equivale_por_defecto": L.equivalentes(f, L.parsear(CONDICION_POR_DEFECTO)),
        })
        resultado.append(info)
    return resultado


def verificar_propuesta(sol: dict, reglas: dict, condiciones) -> list[dict]:
    et = sol["etapas"]
    n = len(et)
    pcts = [e["porcentaje"] for e in et]
    total = sum(pcts)
    monto = sol["monto"]
    cobertura = sol["garantia"] / monto if monto else 0
    hi = reglas["pct_max_etapa"]
    duracion_max = _duracion_max(sol["tipo"])
    v = []

    # --- Requisitos no negociables (rechazo) ---
    v.append(_verif(
        "MONTO", f"{_fmt(reglas['monto_min'])} ≤ M ≤ {_fmt(reglas['monto_max'])}",
        "El monto solicitado está dentro del rango para el tipo de proyecto",
        reglas["monto_min"] <= monto <= reglas["monto_max"], f"M = {_fmt(monto)} USD", "requisito"))
    v.append(_verif(
        "GARANTIA", f"Garantía / M ≥ {reglas['cobertura_min']:.0%}",
        "Los fondos bloqueados como garantía cubren el riesgo mínimo",
        cobertura + TOL >= reglas["cobertura_min"], f"Cobertura = {cobertura:.1%}", "requisito"))
    v.append(_verif(
        "PLAZO", f"1 ≤ plazo ≤ {reglas['plazo_max_anios']} años",
        "El plazo de pago está permitido para este tipo de proyecto",
        1 <= sol["plazo_anios"] <= reglas["plazo_max_anios"], f"plazo = {sol['plazo_anios']} años", "requisito"))

    errores = [f"Etapa {i}: {c['error']}" for i, c in enumerate(condiciones, 1) if c["error"]]
    v.append(_verif("SINTAXIS", "∀e ∈ Etapas: cond(e) es una fórmula bien formada",
                    "Las condiciones de desembolso están bien escritas", not errores,
                    "; ".join(errores) or "Todas las fórmulas son válidas", "requisito"))
    validas = [(i, c) for i, c in enumerate(condiciones, 1) if not c["error"]]
    contradicciones = [i for i, c in validas if c["clasificacion"] == "contradicción"]
    v.append(_verif("NO_CONTRADICCION", "∀e: cond(e) ≢ ⊥",
                    "Ninguna condición es una contradicción (estado muerto: el dinero jamás se liberaría)",
                    not contradicciones,
                    f"Contradicción en etapa(s) {contradicciones}" if contradicciones else "Todas son satisfacibles",
                    "requisito"))
    sin_saldo = [i for i, c in validas if not c["exige_saldo"]]
    v.append(_verif("EXIGE_SALDO", "∀e: cond(e) ⊨ P",
                    "Ninguna etapa puede desembolsar sin saldo suficiente en el contrato", not sin_saldo,
                    f"La(s) etapa(s) {sin_saldo} no exigen P" if sin_saldo else "Todas exigen P", "requisito"))
    sin_evid = [i for i, c in validas if not c["exige_evidencia"]]
    v.append(_verif("EXIGE_EVIDENCIA", "∀e: cond(e) ⊨ R",
                    "Ninguna etapa puede desembolsar sin evidencia validada del avance", not sin_evid,
                    f"La(s) etapa(s) {sin_evid} no exigen R" if sin_evid else "Todas exigen R", "requisito"))

    # --- Condiciones de la propuesta que el sistema puede ajustar ---
    v.append(_verif("N_ETAPAS", f"{reglas['etapas_min']} ≤ |Etapas| ≤ {reglas['etapas_max']}",
                    "Número de etapas permitido", reglas["etapas_min"] <= n <= reglas["etapas_max"], f"|Etapas| = {n}"))
    v.append(_verif("SUMA_100", "Σ pct(e) = 100 %", "La distribución de fondos suma exactamente 100 %",
                    abs(total - 100) < 0.01, f"Σ = {_fmt(total)} %"))
    fuera = [i for i, p in enumerate(pcts, 1) if not (K.PCT_MIN_ETAPA - TOL <= p <= hi + TOL)]
    v.append(_verif("RANGO_PCT", f"∀e: {K.PCT_MIN_ETAPA} % ≤ pct(e) ≤ {hi} %",
                    "Ninguna etapa concentra demasiados fondos ni es insignificante", not fuera,
                    f"Fuera de rango: etapa(s) {fuera}" if fuera else "Todas dentro del rango"))
    v.append(_verif("ANTICIPO", f"pct(e₁) ≤ {reglas['pct_max_primera']} %",
                    "El primer desembolso (antes de ver obra física) es limitado",
                    pcts[0] <= reglas["pct_max_primera"] + TOL, f"pct(e₁) = {_fmt(pcts[0])} %"))
    v.append(_verif("RETENCION", f"∃e = eₙ: pct(eₙ) ≥ {reglas['retencion_final_min']} %",
                    "Existe una retención final que se libera sólo con la entrega",
                    pcts[-1] + TOL >= reglas["retencion_final_min"], f"pct(eₙ) = {_fmt(pcts[-1])} %"))

    saldo, sin_fondos = 100.0, []
    for i, p in enumerate(pcts, 1):
        if p > saldo + TOL:
            sin_fondos.append(i)
        saldo -= p
    v.append(_verif("SALDO", "∀i: saldoᵢ ≥ desembolsoᵢ",
                    "El contrato siempre tiene fondos para la siguiente etapa (sin estados muertos por saldo)",
                    not sin_fondos,
                    f"Saldo insuficiente en etapa(s) {sin_fondos}" if sin_fondos else "Saldo suficiente en todas"))
    dias = [e["dias"] for e in et]
    v.append(_verif("PLAZOS", f"∀e: plazo(e) ≥ {DIAS_MIN_ETAPA} días ∧ Σ plazo(e) ≤ {duracion_max} días",
                    "Cada etapa tiene una fecha límite realista",
                    all(d >= DIAS_MIN_ETAPA for d in dias) and sum(dias) <= duracion_max,
                    f"Σ = {sum(dias)} días; mínimo por etapa = {min(dias)}"))
    return v


def _duracion_max(tipo_id):
    return round(1.5 * sum(e["dias"] for e in K.plantilla_etapas(tipo_id)))


# ------------------------------------------------------------ ajustes


def _limites(n, reglas):
    lo = [float(K.PCT_MIN_ETAPA)] * n
    hi = [float(reglas["pct_max_etapa"])] * n
    hi[0] = min(hi[0], reglas["pct_max_primera"])
    lo[-1] = max(lo[-1], reglas["retencion_final_min"])
    return lo, hi


def _dividir_mayor(etapas):
    i = max(range(len(etapas)), key=lambda k: etapas[k]["porcentaje"])
    e = etapas[i]
    a = {**e, "nombre": f"{e['nombre']} (parte 1)", "porcentaje": e["porcentaje"] / 2, "dias": max(1, e["dias"] // 2)}
    b = {**e, "nombre": f"{e['nombre']} (parte 2)", "porcentaje": e["porcentaje"] / 2, "dias": max(1, e["dias"] - e["dias"] // 2)}
    return etapas[:i] + [a, b] + etapas[i + 1:], e["nombre"]


def _fusionar_menores(etapas):
    i = min(range(len(etapas) - 1), key=lambda k: etapas[k]["porcentaje"] + etapas[k + 1]["porcentaje"])
    a, b = etapas[i], etapas[i + 1]
    c = {**a, "nombre": f"{a['nombre']} + {b['nombre']}", "porcentaje": a["porcentaje"] + b["porcentaje"],
         "dias": a["dias"] + b["dias"]}
    if a["condicion"] != b["condicion"]:
        c["condicion"] = f"({a['condicion']}) ∧ ({b['condicion']})"
    return etapas[:i] + [c] + etapas[i + 2:], f"«{a['nombre']}» y «{b['nombre']}»"


def proyectar(pcts, lo, hi, total=100.0):
    """Proyecta la distribución dentro de [lo, hi] manteniendo Σ = total."""
    s = sum(pcts)
    x = [p * total / s for p in pcts] if s > 0 else [total / len(pcts)] * len(pcts)
    for _ in range(200):
        x = [min(max(v, l), h) for v, l, h in zip(x, lo, hi)]
        exceso = total - sum(x)
        if abs(exceso) < 1e-9:
            break
        libres = [i for i in range(len(x)) if (exceso > 0 and x[i] < hi[i] - 1e-12) or (exceso < 0 and x[i] > lo[i] + 1e-12)]
        if not libres:
            break
        # Reparte el exceso en proporción a la holgura de cada etapa.
        holgura = {i: (hi[i] - x[i]) if exceso > 0 else (x[i] - lo[i]) for i in libres}
        total_holgura = sum(holgura.values())
        for i in libres:
            x[i] += exceso * holgura[i] / total_holgura
    # Redondeo a 2 decimales conservando la suma exacta.
    r = [round(v, 2) for v in x]
    residuo = round(total - sum(r), 2)
    orden = sorted(range(len(r)), key=lambda i: -r[i])
    paso = 0.01 if residuo > 0 else -0.01
    while abs(residuo) >= 0.005:
        for i in orden:
            if lo[i] - TOL <= r[i] + paso <= hi[i] + TOL:
                r[i] = round(r[i] + paso, 2)
                residuo = round(residuo - paso, 2)
                break
        else:
            break
    return r


def ajustar(sol: dict, reglas: dict) -> tuple[list[dict], list[str]]:
    etapas = [dict(e) for e in sol["etapas"]]
    cambios = []
    while len(etapas) > reglas["etapas_max"]:
        etapas, cuales = _fusionar_menores(etapas)
        cambios.append(f"Se fusionaron las etapas {cuales} (máximo {reglas['etapas_max']} etapas).")
    while len(etapas) < reglas["etapas_min"]:
        etapas, cual = _dividir_mayor(etapas)
        cambios.append(f"Se dividió la etapa «{cual}» en dos (mínimo {reglas['etapas_min']} etapas).")
    while True:
        lo, hi = _limites(len(etapas), reglas)
        if sum(hi) >= 100 - TOL or len(etapas) >= reglas["etapas_max"]:
            break
        etapas, cual = _dividir_mayor(etapas)
        cambios.append(f"Se dividió la etapa «{cual}» porque ninguna etapa puede superar {reglas['pct_max_etapa']} %.")

    lo, hi = _limites(len(etapas), reglas)
    antes = [e["porcentaje"] for e in etapas]
    nuevos = proyectar(antes, lo, hi)
    for e, a, b in zip(etapas, antes, nuevos):
        if abs(a - b) >= 0.005:
            cambios.append(f"«{e['nombre']}»: {_fmt(float(a))} % → {_fmt(b)} %.")
        e["porcentaje"] = b

    for e in etapas:
        if e["dias"] < DIAS_MIN_ETAPA:
            cambios.append(f"«{e['nombre']}»: plazo ampliado de {e['dias']} a {DIAS_MIN_ETAPA} días.")
            e["dias"] = DIAS_MIN_ETAPA
    dmax, total = _duracion_max(sol["tipo"]), sum(e["dias"] for e in etapas)
    if total > dmax:
        factor = dmax / total
        for e in etapas:
            e["dias"] = max(DIAS_MIN_ETAPA, math.floor(e["dias"] * factor))
        cambios.append(f"Cronograma comprimido de {total} a {sum(e['dias'] for e in etapas)} días "
                       f"(máximo {dmax} días para este tipo de obra).")
    return etapas, cambios


# ----------------------------------------------------------- condiciones


def calcular_tasa(sol, reglas, etapas, cobertura):
    desglose = [("Tasa base (riesgo " + reglas["perfil_nombre"].lower() + ")", reglas["tasa_base"])]
    razon = cobertura / reglas["cobertura_min"]
    if razon >= 2:
        desglose.append(("Cobertura ≥ 2× el mínimo", -1.0))
    elif razon >= 1.5:
        desglose.append(("Cobertura ≥ 1.5× el mínimo", -0.6))
    elif razon >= 1.2:
        desglose.append(("Cobertura ≥ 1.2× el mínimo", -0.3))
    else:
        desglose.append(("Cobertura cercana al mínimo", 0.4))
    n = len(etapas)
    if n >= 8:
        desglose.append(("Control granular: ≥ 8 hitos verificables", -0.5))
    elif n >= 6:
        desglose.append(("Control granular: ≥ 6 hitos verificables", -0.3))
    if etapas[0]["porcentaje"] > 0.8 * reglas["pct_max_primera"]:
        desglose.append(("Anticipo inicial elevado", 0.2))
    if sol["plazo_anios"] <= 10:
        desglose.append(("Plazo corto (≤ 10 años)", -0.25))
    elif sol["plazo_anios"] > 20:
        desglose.append(("Plazo largo (> 20 años)", 0.5))
    if sol["monto"] > 0.75 * reglas["monto_max"]:
        desglose.append(("Monto cercano al máximo del tipo", 0.3))
    tasa = min(max(sum(p for _, p in desglose), K.TASA_MIN), K.TASA_MAX)
    return round(tasa, 2), [{"concepto": c, "puntos": round(p, 2)} for c, p in desglose]


def plan_de_pagos(monto, tasa, plazo_anios, etapas):
    r = tasa / 100 / 12
    n = plazo_anios * 12
    cuota = monto * r / (1 - (1 + r) ** -n) if r else monto / n
    total_dias = sum(e["dias"] for e in etapas)
    t, intereses_obra = 0, 0.0
    for e in etapas:
        t += e["dias"]
        intereses_obra += e["monto"] * r * (total_dias - t) / 30
    return {
        "cuota_mensual": round(cuota, 2),
        "numero_cuotas": n,
        "meses_construccion": math.ceil(total_dias / 30),
        "intereses_construccion": round(intereses_obra, 2),
        "intereses_amortizacion": round(cuota * n - monto, 2),
        "comision_apertura": round(monto * COMISION_APERTURA / 100, 2),
        "costo_total": round(cuota * n + intereses_obra + monto * COMISION_APERTURA / 100, 2),
    }


def _penalizaciones(tasa, etapas):
    mora_diaria = tasa * 1.5 / 365
    return {
        "dias_gracia": DIAS_GRACIA,
        "mora_diaria_pct": round(mora_diaria, 4),
        "descripcion": [
            f"Si una etapa se valida después de su fecha límite (Q falso), se cobra una mora de "
            f"{mora_diaria:.4f} % diario sobre el monto de la etapa por cada día de retraso.",
            f"Los primeros {DIAS_GRACIA} días de retraso no generan mora (periodo de gracia).",
            "Si la etapa no se valida y el retraso supera la tolerancia máxima (X verdadero), "
            "el contrato pasa al estado EL y ejecuta la garantía bloqueada.",
            "Si la garantía cae por debajo del umbral de cobertura (C falso), se congelan los desembolsos "
            "hasta que el prestatario la reponga.",
        ],
    }


def tolerancia_max(dias):
    return max(30, round(dias * 0.5))


# --------------------------------------------------------------- principal


def evaluar(datos: dict) -> dict:
    sol = normalizar_solicitud(datos)
    reglas = K.reglas_tipo(sol["tipo"])
    cobertura = sol["garantia"] / sol["monto"] if sol["monto"] else 0

    condiciones = analizar_condiciones(sol["etapas"])
    verificaciones = verificar_propuesta(sol, reglas, condiciones)
    razones = [f"{MOTIVOS_RECHAZO[x['codigo']]} ({x['detalle']})."
               for x in verificaciones if x["tipo"] == "requisito" and not x["cumple"]]

    respuesta = {
        "solicitud": sol,
        "tipo": {k: reglas[k] for k in ("id", "nombre", "categoria", "perfil_nombre", "monto_min",
                                        "monto_max", "etapas_min", "etapas_max", "pct_max_etapa",
                                        "pct_max_primera", "retencion_final_min", "cobertura_min",
                                        "plazo_max_anios", "tasa_base")},
        "verificaciones": verificaciones,
        "condiciones_propuestas": [_condicion_publica(c) for c in condiciones],
        "cobertura": round(cobertura, 4),
    }
    if razones:
        return {**respuesta, "estado": "RECHAZADO", "razones": razones, "ajustes": [], "contrato": None}

    necesita_ajuste = any(not x["cumple"] for x in verificaciones if x["tipo"] == "ajustable")
    etapas, ajustes = ajustar(sol, reglas) if necesita_ajuste else ([dict(e) for e in sol["etapas"]], [])

    contrato = generar_contrato(sol, reglas, etapas, cobertura)
    # Última barrera: el contrato final debe superar las reglas de inferencia y el autómata.
    v = contrato["verificacion_afd"]
    if v["estados_muertos"] or not v["final_alcanzable"] or not v["determinista"]:
        razones.append(f"El autómata del contrato tiene estados muertos: {v['estados_muertos']}.")
    for e in contrato["etapas"]:
        razones += [f"Etapa {e['numero']}: la regla «{x['regla']}» no es tautología."
                    for x in e["inferencias"] if not x["tautologia"]]
    if not contrato["inferencia_contrato"]["concluye"]:
        razones.append("Por silogismo hipotético no se puede concluir que el contrato llegue a su fin.")
    if razones:
        return {**respuesta, "estado": "RECHAZADO", "razones": razones, "ajustes": ajustes, "contrato": None}

    estado = "APROBADO_CON_AJUSTES" if ajustes else "APROBADO"
    return {**respuesta, "estado": estado, "razones": [], "ajustes": ajustes, "contrato": contrato}


def _condicion_publica(c):
    if c["error"]:
        return {"texto": c["texto"], "error": c["error"]}
    return {k: c[k] for k in ("texto", "normalizada", "clasificacion", "tabla", "exige_saldo",
                              "exige_evidencia", "equivale_por_defecto")} | {"error": None}


_T = L.Var("T")  # T: «se transfieren los fondos de la etapa»


def inferencias_etapa(g) -> list[dict]:
    """Reglas de inferencia aplicadas a la regla del contrato  Gᵢ → T.

    Cada regla se verifica como tautología con su tabla de verdad, usando la
    guarda real de la etapa en lugar de una variable abstracta.
    """
    regla = L.Binaria("→", g, _T)
    no_g = L.No(g)
    de_morgan = L.forma_normal_negativa(no_g)
    return [
        L.verificar_tautologia("Modus ponens", L.Binaria("→", L.y(regla, g), _T),
                               "Si se cumple la guarda, el contrato transfiere."),
        L.verificar_tautologia("Modus tollens", L.Binaria("→", L.y(regla, L.No(_T)), no_g),
                               "Si no hubo transferencia, la guarda no se cumplió."),
        L.verificar_tautologia("Simplificación (saldo)", L.Binaria("→", g, L.Var("P")),
                               "Toda transferencia exige saldo suficiente."),
        L.verificar_tautologia("Simplificación (evidencia)", L.Binaria("→", g, L.Var("R")),
                               "Toda transferencia exige evidencia validada."),
        L.verificar_tautologia("Equivalencia (De Morgan)", L.Binaria("↔", no_g, de_morgan),
                               "Condición de no desembolso reescrita por equivalencias."),
    ]


def silogismo_contrato(guardas) -> dict:
    """Silogismo hipotético sobre la cadena de etapas E1 → E2 → … → EF.

    La premisa Eᵢ → Eᵢ₊₁ sólo es válida si la guarda Gᵢ es satisfacible
    (∃ asignación con Gᵢ = V); una contradicción rompe la cadena.
    """
    n = len(guardas)
    nombres = [f"E{i}" for i in range(1, n + 1)] + ["EF"]
    premisas = [L.Binaria("→", L.Var(a), L.Var(b)) for a, b in zip(nombres, nombres[1:])]
    conclusion = L.Binaria("→", L.Var(nombres[0]), L.Var("EF"))
    regla = L.verificar_tautologia("Silogismo hipotético", L.Binaria("→", L.y(*premisas), conclusion),
                                   "Encadenando las etapas se llega del inicio al final del contrato.")
    validas = [L.clasificar(g) != "contradicción" for g in guardas]
    return {**regla, "premisas": [{"formula": str(p), "valida": v} for p, v in zip(premisas, validas)],
            "conclusion": str(conclusion), "concluye": regla["tautologia"] and all(validas)}


def generar_contrato(sol, reglas, etapas, cobertura):
    monto = sol["monto"]
    tasa, desglose = calcular_tasa(sol, reglas, etapas, cobertura)

    # Montos en centavos para que Σ desembolsos = monto exactamente.
    centavos = round(monto * 100)
    montos = [math.floor(centavos * e["porcentaje"] / 100) for e in etapas]
    montos[-1] += centavos - sum(montos)

    guardas, salida, dia, acumulado, saldo = [], [], 0, 0.0, centavos
    for i, (e, m) in enumerate(zip(etapas, montos), start=1):
        g = L.parsear(e["condicion"])
        guardas.append(g)
        dia += e["dias"]
        acumulado += e["porcentaje"]
        hito = K.hito_para(e["nombre"])
        predicados = {
            "P": f"saldo del contrato ≥ {m / 100:,.2f} USD (saldo disponible: {saldo / 100:,.2f} USD)",
            "Q": f"fecha de validación ≤ día {dia} del cronograma",
            "X": f"retraso > {tolerancia_max(e['dias'])} días después del día {dia}",
            "C": f"garantía ≥ {reglas['cobertura_min']:.0%} del monto ({monto * reglas['cobertura_min']:,.2f} USD)",
        }
        salida.append({
            "numero": i, "estado": f"E{i}", "nombre": e["nombre"], "porcentaje": e["porcentaje"],
            "monto": m / 100, "dias": e["dias"], "dia_limite": dia, "tolerancia_max": tolerancia_max(e["dias"]),
            "acumulado_pct": round(acumulado, 2), "saldo_antes": saldo / 100,
            "condicion": str(g), "clasificacion": L.clasificar(g), "tabla_verdad": L.tabla_de_verdad(g),
            "variables": L.variables(g),
            "guardas_simbolos": {s: str(f) for s, f in A.guardas_simbolos(g).items()},
            "hito": hito["hito"], "evidencias": hito["evidencias"],
            "predicados": {v: predicados.get(v, L.PROPOSICIONES[v]) for v in [*L.variables(g), "Q", "X"]},
            "regla": f"Si {str(g)} entonces transferir {m / 100:,.2f} USD",
            "no_desembolso": str(L.forma_normal_negativa(L.No(g))),
            "inferencias": inferencias_etapa(g),
        })
        saldo -= m
    for e, s in zip(etapas, salida):
        e["monto"] = s["monto"]

    afd = A.construir_afd(etapas, guardas)
    return {
        "tipo": reglas["nombre"],
        "monto": monto,
        "tasa_anual": tasa,
        "desglose_tasa": desglose,
        "plazo_anios": sol["plazo_anios"],
        "etapas": salida,
        "pagos": plan_de_pagos(monto, tasa, sol["plazo_anios"], etapas),
        "penalizaciones": _penalizaciones(tasa, etapas),
        "garantia": {"valor": sol["garantia"], "cobertura": round(cobertura, 4),
                     "cobertura_min": reglas["cobertura_min"]},
        "proposiciones": dict(L.PROPOSICIONES),
        "inferencia_contrato": silogismo_contrato(guardas),
        "afd": afd.como_dict(),
        "verificacion_afd": A.verificar(afd, guardas),
    }
