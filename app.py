"""Servidor web: landing page + API del evaluador de préstamos inteligentes."""

from __future__ import annotations

import os
import sys

from flask import Flask, jsonify, render_template, request

from prestamos import catalogo, evaluador, logica

app = Flask(__name__)


@app.get("/")
def inicio():
    return render_template("index.html")


@app.get("/algoritmo")
def algoritmo():
    ruta = os.path.join(os.path.dirname(__file__), "informe", "pseudocodigo.txt")
    with open(ruta, encoding="utf-8") as f:
        return render_template("algoritmo.html", seudocodigo=f.read())


@app.get("/api/catalogo")
def api_catalogo():
    return jsonify(catalogo.catalogo_publico())


@app.post("/api/evaluar")
def api_evaluar():
    try:
        resultado = evaluador.evaluar(request.get_json(silent=True))
    except evaluador.SolicitudInvalida as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(resultado)


@app.post("/api/formula")
def api_formula():
    """Analiza una condición suelta (para la vista previa del formulario)."""
    texto = (request.get_json(silent=True) or {}).get("formula", "")
    try:
        f = logica.parsear(str(texto)[:200])
    except logica.ErrorFormula as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({
        "normalizada": str(f),
        "clasificacion": logica.clasificar(f),
        "tabla": logica.tabla_de_verdad(f),
        "exige_saldo": logica.implica(f, logica.Var("P")),
        "exige_evidencia": logica.implica(f, logica.Var("R")),
    })


def _probar_puerto(puerto: int) -> str | None:
    """Intenta abrir el puerto; devuelve el motivo si no se puede."""
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", puerto))
        except PermissionError:
            # WinError 10013: Windows reservó el puerto (Hyper-V, WSL, Docker).
            return (f"Windows no permite usar el puerto {puerto} (está reservado por el sistema).\n"
                    f"Vea los rangos reservados con:  netsh interface ipv4 show excludedportrange protocol=tcp")
        except OSError:
            return f"El puerto {puerto} ya está en uso por otro programa."
    return None


if __name__ == "__main__":
    # Puerto: primer argumento (python app.py 8080), variable PORT o 8000 por defecto.
    puerto = int(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PORT", 8000))
    problema = _probar_puerto(puerto)
    if problema:
        raise SystemExit(f"\n  {problema}\n  Pruebe con otro puerto, por ejemplo:  python app.py 8080\n")
    print(f"\n  Servidor iniciado. Abra en el navegador: http://localhost:{puerto}\n"
          f"  (deje esta ventana abierta; Ctrl+C para detener)\n", flush=True)
    app.run(host="127.0.0.1", port=puerto, debug=os.environ.get("FLASK_DEBUG") == "1")
