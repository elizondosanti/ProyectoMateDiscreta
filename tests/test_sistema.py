import unittest

from app import app
from prestamos import automata as A
from prestamos import catalogo as K
from prestamos import evaluador as E
from prestamos import logica as L


def solicitud(**cambios):
    base = {
        "tipo": "casa", "monto": 150_000, "plazo_anios": 20,
        "garantia": 60_000,
        "etapas": [dict(e) for e in K.plantilla_etapas("casa")],
    }
    base.update(cambios)
    return base


class TestLogica(unittest.TestCase):
    def test_clasificacion(self):
        self.assertEqual(L.clasificar(L.parsear("P or not P")), "tautología")
        self.assertEqual(L.clasificar(L.parsear("P ∧ ¬P")), "contradicción")
        self.assertEqual(L.clasificar(L.parsear("P ∧ R")), "contingencia")

    def test_sintaxis_alternativa_y_precedencia(self):
        f = L.parsear("p & r -> o | c")
        self.assertEqual(str(f), "P ∧ R → O ∨ C")
        self.assertTrue(L.equivalentes(f, L.parsear("(P ∧ R) → (O ∨ C)")))

    def test_equivalencias_clasicas(self):
        self.assertTrue(L.equivalentes(L.parsear("¬(P ∧ R)"), L.parsear("¬P ∨ ¬R")))  # De Morgan
        self.assertTrue(L.equivalentes(L.parsear("P → R"), L.parsear("¬R → ¬P")))  # contrapositiva
        self.assertFalse(L.equivalentes(L.parsear("P → R"), L.parsear("R → P")))

    def test_implicacion(self):
        self.assertTrue(L.implica(L.parsear("P ∧ R ∧ O"), L.Var("R")))
        self.assertFalse(L.implica(L.parsear("P ∨ R"), L.Var("R")))

    def test_errores(self):
        for mala in ["", "P ∧", "(P", "P R", "Z ∧ P", "P $ R"]:
            with self.assertRaises(L.ErrorFormula, msg=mala):
                L.parsear(mala)

    def test_de_morgan(self):
        for texto in ["P ∧ R ∧ O", "P → R", "(P ∨ R) ∧ ¬C", "P ↔ R", "¬¬P"]:
            f = L.No(L.parsear(texto))
            nnf = L.forma_normal_negativa(f)
            self.assertTrue(L.equivalentes(f, nnf), texto)
        self.assertEqual(str(L.forma_normal_negativa(L.parsear("¬(P ∧ R)"))), "¬P ∨ ¬R")

    def test_tabla_de_verdad(self):
        tv = L.tabla_de_verdad(L.parsear("P ∧ R"))
        self.assertEqual(len(tv["filas"]), 4)
        self.assertEqual(sum(f["resultado"] for f in tv["filas"]), 1)


class TestAutomata(unittest.TestCase):
    def test_guardas_forman_particion(self):
        p = L.es_particion(list(A.guardas_simbolos(L.parsear("P ∧ R ∧ (O ∨ H)")).values()))
        self.assertTrue(p["excluyentes"] and p["exhaustivas"])

    def test_contrato_sano_sin_estados_muertos(self):
        etapas = K.plantilla_etapas("casa")
        guardas = [L.parsear("P ∧ R")] * len(etapas)
        afd = A.construir_afd(etapas, guardas)
        v = A.verificar(afd, guardas)
        self.assertTrue(v["total"] and v["determinista"] and v["final_alcanzable"])
        self.assertEqual(v["estados_muertos"], [])
        self.assertEqual(len(v["camino_exito"]), len(etapas) + 1)

    def test_contradiccion_genera_estado_muerto(self):
        etapas = K.plantilla_etapas("casa")
        guardas = [L.parsear("P ∧ R")] * len(etapas)
        guardas[2] = L.parsear("P ∧ R ∧ ¬R")
        v = A.verificar(A.construir_afd(etapas, guardas), guardas)
        self.assertFalse(v["final_alcanzable"])
        self.assertIn("E3", v["estados_muertos"])


class TestCatalogo(unittest.TestCase):
    def test_hay_muchos_tipos(self):
        self.assertGreaterEqual(len(K.TIPOS), 45)

    def test_plantillas_cumplen_sus_propias_reglas(self):
        for tipo_id in K.TIPOS:
            with self.subTest(tipo=tipo_id):
                r = K.reglas_tipo(tipo_id)
                sol = solicitud(tipo=tipo_id, monto=r["monto_min"], plazo_anios=min(20, r["plazo_max_anios"]),
                                garantia=r["monto_min"],
                                etapas=K.plantilla_etapas(tipo_id))
                self.assertEqual(E.evaluar(sol)["estado"], "APROBADO")


class TestEvaluador(unittest.TestCase):
    def test_aprobado(self):
        r = E.evaluar(solicitud())
        self.assertEqual(r["estado"], "APROBADO")
        c = r["contrato"]
        self.assertAlmostEqual(sum(e["monto"] for e in c["etapas"]), 150_000, places=2)
        self.assertTrue(K.TASA_MIN <= c["tasa_anual"] <= K.TASA_MAX)
        self.assertGreater(c["pagos"]["cuota_mensual"], 0)

    def test_rechazo_por_monto_y_colateral(self):
        r = E.evaluar(solicitud(monto=10_000_000, garantia=1000))
        self.assertEqual(r["estado"], "RECHAZADO")
        self.assertEqual(len(r["razones"]), 2)
        self.assertIsNone(r["contrato"])

    def test_rechazo_por_contradiccion(self):
        etapas = K.plantilla_etapas("casa")
        etapas[1]["condicion"] = "P ∧ R ∧ ¬P"
        r = E.evaluar(solicitud(etapas=etapas))
        self.assertEqual(r["estado"], "RECHAZADO")
        self.assertTrue(any("contradicción" in x for x in r["razones"]))

    def test_rechazo_si_no_exige_evidencia(self):
        etapas = K.plantilla_etapas("casa")
        etapas[0]["condicion"] = "P ∨ R"
        self.assertEqual(E.evaluar(solicitud(etapas=etapas))["estado"], "RECHAZADO")

    def test_ajuste_de_distribucion(self):
        etapas = [
            {"nombre": "Permisos", "porcentaje": 50, "dias": 30},
            {"nombre": "Obra gris", "porcentaje": 50, "dias": 90},
            {"nombre": "Acabados", "porcentaje": 30, "dias": 3},
        ]
        r = E.evaluar(solicitud(etapas=etapas))
        self.assertEqual(r["estado"], "APROBADO_CON_AJUSTES")
        reglas = K.reglas_tipo("casa")
        pcts = [e["porcentaje"] for e in r["contrato"]["etapas"]]
        self.assertAlmostEqual(sum(pcts), 100, places=6)
        self.assertLessEqual(pcts[0], reglas["pct_max_primera"])
        self.assertGreaterEqual(pcts[-1], reglas["retencion_final_min"])
        self.assertTrue(all(K.PCT_MIN_ETAPA <= p <= reglas["pct_max_etapa"] for p in pcts))
        self.assertTrue(all(e["dias"] >= E.DIAS_MIN_ETAPA for e in r["contrato"]["etapas"]))

    def test_demasiadas_y_pocas_etapas(self):
        muchas = [{"nombre": f"E{i}", "porcentaje": 100 / 15, "dias": 10} for i in range(15)]
        r = E.evaluar(solicitud(etapas=muchas))
        self.assertEqual(len(r["contrato"]["etapas"]), K.reglas_tipo("casa")["etapas_max"])
        una = [{"nombre": "Todo", "porcentaje": 100, "dias": 200}]
        r = E.evaluar(solicitud(tipo="torre_apartamentos", monto=5_000_000,
                                garantia=4_000_000, etapas=una))
        reglas = K.reglas_tipo("torre_apartamentos")
        self.assertGreaterEqual(len(r["contrato"]["etapas"]), reglas["etapas_min"])
        self.assertTrue(all(e["porcentaje"] <= reglas["pct_max_etapa"] for e in r["contrato"]["etapas"]))

    def test_solicitud_invalida(self):
        with self.assertRaises(E.SolicitudInvalida):
            E.evaluar({"tipo": "nave_espacial"})
        with self.assertRaises(E.SolicitudInvalida):
            E.evaluar(solicitud(monto="mucho"))


class TestInferencia(unittest.TestCase):
    def test_reglas_de_cada_etapa_son_tautologias(self):
        c = E.evaluar(solicitud())["contrato"]
        for e in c["etapas"]:
            nombres = [x["regla"] for x in e["inferencias"]]
            self.assertIn("Modus ponens", nombres)
            self.assertIn("Modus tollens", nombres)
            self.assertTrue(all(x["tautologia"] for x in e["inferencias"]), e["nombre"])
        self.assertTrue(c["inferencia_contrato"]["concluye"])

    def test_simplificacion_falla_si_la_guarda_no_exige_evidencia(self):
        reglas = {x["regla"]: x["tautologia"] for x in E.inferencias_etapa(L.parsear("P ∧ (R ∨ H)"))}
        self.assertTrue(reglas["Simplificación (saldo)"])
        self.assertFalse(reglas["Simplificación (evidencia)"])

    def test_silogismo_se_rompe_con_contradiccion(self):
        guardas = [L.parsear("P ∧ R"), L.parsear("P ∧ R ∧ ¬R"), L.parsear("P ∧ R")]
        s = E.silogismo_contrato(guardas)
        self.assertTrue(s["tautologia"])
        self.assertFalse(s["concluye"])


class TestApi(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()

    def test_evaluar_y_errores(self):
        r = self.c.post("/api/evaluar", json=solicitud())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["estado"], "APROBADO")
        self.assertEqual(self.c.post("/api/evaluar", json={"tipo": "x"}).status_code, 400)
        self.assertEqual(self.c.post("/api/formula", json={"formula": "P ∧"}).status_code, 400)

    def test_pagina_y_catalogo(self):
        self.assertEqual(self.c.get("/").status_code, 200)
        self.assertEqual(self.c.get("/api/catalogo").get_json()["categorias"][0]["nombre"], "Residencial")


if __name__ == "__main__":
    unittest.main()


class PaginasWeb(unittest.TestCase):
    def test_pagina_algoritmo_y_diagrama(self):
        from app import app
        c = app.test_client()
        r = c.get("/algoritmo")
        self.assertEqual(r.status_code, 200)
        self.assertIn("ALGORITMO EvaluarContrato", r.get_data(as_text=True))
        self.assertEqual(c.get("/static/diagrama_flujo.png").status_code, 200)
        self.assertEqual(c.get("/").status_code, 200)


if __name__ == "__main__" and False:
    unittest.main()
