# Sistema de verificación formal para contratos inteligentes de préstamos por etapas

Proyecto del curso FUN-03 Matemática Discreta I (Universidad CENFOTEC). Temática: *Sistema de Verificación
Formal para Smart Contracts (Blockchain)*.

## Ejecutar

```bash
pip install -r requirements.txt
python app.py            # http://localhost:8000  (otro puerto: python app.py 8080)
python -m unittest discover -s tests -t .
```

## Qué hace

El usuario selecciona el tipo de proyecto (52 tipos en un menú desplegable), ingresa el monto, el plazo y la
garantía, y propone las etapas con su porcentaje de fondos, sus días y su condición de desembolso. El algoritmo
recibe esas condiciones (por ejemplo, «si saldo ≥ X y evidencia validada, entonces transferir») y:

1. **Valida** la propuesta con predicados cuantificados (∀, ∃). Los requisitos no negociables causan el
   rechazo; las reglas ajustables (suma 100 %, rango por etapa, anticipo, retención final, plazos) se corrigen en
   una contraoferta.
2. **Usa tablas de verdad** para clasificar cada condición como tautología, contingencia o contradicción. Una
   contradicción es un estado muerto: los fondos jamás se liberarían.
3. **Aplica reglas de inferencia** sobre la regla `Gᵢ → T` de cada etapa y verifica que cada una sea tautología:
   modus ponens, modus tollens, simplificación (`Gᵢ ⊨ P`, `Gᵢ ⊨ R`) y silogismo hipotético sobre la cadena de
   etapas `E1 → … → EF`.
4. **Aplica equivalencias lógicas**: obtiene la condición de no desembolso `¬Gᵢ` con De Morgan, doble
   negación y eliminación de la implicación, y comprueba la equivalencia con su tabla de verdad.
5. **Verifica la máquina de estados**: comprueba que el autómata sea determinista (las guardas forman una
   partición), que el estado final sea alcanzable y que no haya estados muertos ni inalcanzables.
6. **Define las condiciones** del contrato: etapas aprobadas, tasa de interés con su desglose, plan de pagos y
   penalizaciones.

## Estructura

| Archivo | Contenido |
|---|---|
| `prestamos/logica.py` | Parser de fórmulas, tablas de verdad, clasificación, equivalencias, De Morgan, inferencia |
| `prestamos/automata.py` | Autómata finito determinista del contrato y detección de estados muertos |
| `prestamos/evaluador.py` | Algoritmo evaluador: verificaciones, ajustes, tasa, pagos e inferencias |
| `prestamos/catalogo.py` | Tipos de proyecto, perfiles de riesgo, plantillas de etapas e hitos |
| `app.py`, `templates/`, `static/` | Servidor Flask e interfaz web |
| `tests/` | Pruebas automáticas |

Las tasas, los rangos y los porcentajes del catálogo son ilustrativos y se pueden editar.
