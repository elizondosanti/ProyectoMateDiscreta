# Verificación formal de contratos inteligentes para préstamos por etapas

Proyecto del curso FUN-03 Matemática Discreta I (Universidad CENFOTEC), temática *Sistema de Verificación
Formal para Smart Contracts*. Josue David Angulo Frino y Santiago Elizondo Bello.

El programa recibe una solicitud de préstamo (tipo de proyecto, monto, plazo, garantía y etapas con su
porcentaje, días y condición de desembolso) y decide si se aprueba, se aprueba con ajustes o se rechaza.

## Cómo ejecutarlo

```bash
pip install -r requirements.txt
python app.py              # http://localhost:8000  (otro puerto: python app.py 8080)
python -m unittest discover -s tests -t .
```

En la página principal hay tres botones de casos de prueba. La ruta `/algoritmo` muestra el diagrama de flujo
y el seudocódigo.

## Qué matemática discreta usa

- **Tablas de verdad**: clasifican cada condición como tautología, contingencia o contradicción (estado muerto).
- **Equivalencias lógicas**: De Morgan, doble negación y eliminación del condicional.
- **Reglas de inferencia**: modus ponens, modus tollens, simplificación y silogismo hipotético.
- **Cuantificadores**: verificaciones ∀ y ∃ sobre el conjunto de etapas.
- **Conjuntos y autómata finito determinista**: las guardas de cada estado forman una partición; se comprueba
  con búsqueda en anchura que el estado final sea alcanzable y que no haya estados muertos.

## Estructura

| Ruta | Contenido |
|---|---|
| `prestamos/logica.py` | Parser de fórmulas, tablas de verdad, equivalencias e inferencia |
| `prestamos/automata.py` | Autómata del contrato y detección de estados muertos |
| `prestamos/evaluador.py` | Algoritmo que valida, ajusta y aprueba o rechaza |
| `prestamos/catalogo.py` | Tipos de proyecto, perfiles de riesgo y plantillas de etapas |
| `app.py`, `templates/`, `static/` | Servidor Flask e interfaz web |
| `tests/` | Pruebas automáticas |
| `docs/` | Informe técnico, presentación, seudocódigo y guía de exposición |

Las tasas, los rangos y los porcentajes del catálogo son ilustrativos. Los oráculos, la IA y los sensores se
modelan como proposiciones lógicas (P, R, O, C, S, H, Q, X); el programa no consulta servicios reales.
