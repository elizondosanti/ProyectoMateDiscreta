"use strict";

const $ = (sel, raiz = document) => raiz.querySelector(sel);
const CONDICION_DEFECTO = "P ∧ R ∧ O ∧ C";
const usd = new Intl.NumberFormat("es", { style: "currency", currency: "USD", maximumFractionDigits: 0 });
const usd2 = new Intl.NumberFormat("es", { style: "currency", currency: "USD", minimumFractionDigits: 2 });
const num = new Intl.NumberFormat("es", { maximumFractionDigits: 2 });

function esc(texto) {
  return String(texto ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

async function api(url, cuerpo) {
  const r = await fetch(url, cuerpo === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo),
  });
  const datos = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(datos.error || `Error ${r.status}`);
  return datos;
}

const estado = { catalogo: null, tipos: [], tipo: null, etapas: [], etapasEditadas: false };

/* ------------------------------------------------------------ catálogo */

async function iniciar() {
  try {
    estado.catalogo = await api("/api/catalogo");
  } catch (e) {
    $("#error-formulario").textContent = "No se pudo cargar el catálogo: " + e.message;
    return;
  }
  const { categorias, nombres_etapa, proposiciones } = estado.catalogo;
  estado.tipos = categorias.flatMap((c) => c.tipos);
  $("#tipo").innerHTML = categorias.map(({ nombre: cat, tipos: lista }) =>
    `<optgroup label="${esc(cat)}">${lista.map((t) => `<option value="${t.id}">${esc(t.nombre)}</option>`).join("")}</optgroup>`).join("");
  $("#nombres-etapa").innerHTML = nombres_etapa.map((n) => `<option value="${esc(n)}">`).join("");
  $("#leyenda").innerHTML = `<ul>${Object.entries(proposiciones)
    .filter(([k]) => !["Q", "X"].includes(k))
    .map(([k, v]) => `<li><code>${k}</code> ${esc(v)}</li>`).join("")}</ul>
    <p class="tenue">Conectivas: <code>¬</code> (not), <code>∧</code> (and), <code>∨</code> (or), <code>→</code> (->), <code>↔</code> (&lt;->).
    Toda condición debe exigir <code>P</code> y <code>R</code> y no puede ser una contradicción.</p>`;
  $("#tipo").value = "casa";
  seleccionarTipo("casa");
}

function seleccionarTipo(id) {
  const t = estado.tipos.find((x) => x.id === id);
  if (!t) return;
  estado.tipo = t;
  $("#reglas-tipo").innerHTML = `<div class="propiedades">
    ${lectura("Perfil de riesgo", t.perfil)}
    ${lectura("Monto permitido", `${usd.format(t.monto_min)} – ${usd.format(t.monto_max)}`)}
    ${lectura("Número de etapas", `${t.etapas_min} a ${t.etapas_max}`)}
    ${lectura("Máximo por etapa", `${t.pct_max_etapa} %`)}
    ${lectura("Anticipo máximo (etapa 1)", `${t.pct_max_primera} %`)}
    ${lectura("Retención final mínima", `${t.retencion_final_min} %`)}
    ${lectura("Cobertura mínima de garantía", `${Math.round(t.cobertura_min * 100)} %`)}
    ${lectura("Plazo máximo", `${t.plazo_max_anios} años`)}
    ${lectura("Tasa base", `${t.tasa_base} %`)}</div>`;
  $("#ayuda-monto").textContent = `Entre ${usd.format(t.monto_min)} y ${usd.format(t.monto_max)}`;
  $("#ayuda-plazo").textContent = `En años, máximo ${t.plazo_max_anios}`;
  $("#plazo").max = t.plazo_max_anios;
  if (!estado.etapasEditadas) cargarPlantilla();
  actualizarGarantia();
}

const lectura = (nombre, valor) =>
  `<div class="propiedad propiedad--lectura"><span class="propiedad__nombre">${esc(nombre)}</span><span class="propiedad__valor">${esc(valor)}</span></div>`;

/* -------------------------------------------------------------- etapas */

function cargarPlantilla() {
  estado.etapas = estado.tipo.plantilla.map((e) => ({ ...e, condicion: CONDICION_DEFECTO }));
  estado.etapasEditadas = false;
  pintarEtapas();
}

function ajustarCantidad(n) {
  n = Math.max(1, Math.min(30, n | 0));
  if (n === estado.etapas.length) return;
  while (estado.etapas.length < n) {
    estado.etapas.push({ nombre: `Etapa ${estado.etapas.length + 1}`, porcentaje: 0, dias: 30, condicion: CONDICION_DEFECTO });
  }
  estado.etapas.length = n;
  estado.etapasEditadas = true;
  pintarEtapas();
}

function pintarEtapas() {
  const lista = $("#lista-etapas");
  const tpl = $("#tpl-etapa");
  lista.innerHTML = "";
  estado.etapas.forEach((e, i) => {
    const nodo = tpl.content.firstElementChild.cloneNode(true);
    nodo.dataset.i = i;
    $(".etapa__num", nodo).textContent = i + 1;
    $(".e-nombre", nodo).value = e.nombre;
    $(".e-pct", nodo).value = e.porcentaje;
    $(".e-pct", nodo).placeholder = "%";
    $(".e-dias", nodo).value = e.dias;
    $(".e-dias", nodo).placeholder = "días";
    $(".e-cond", nodo).value = e.condicion;
    lista.appendChild(nodo);
  });
  $("#num-etapas").value = estado.etapas.length;
  pintarTotal();
}

function pintarTotal() {
  const total = estado.etapas.reduce((s, e) => s + (Number(e.porcentaje) || 0), 0);
  const dias = estado.etapas.reduce((s, e) => s + (Number(e.dias) || 0), 0);
  const ok = Math.abs(total - 100) < 0.01;
  const escala = Math.max(100, total);
  $("#total-etapas").innerHTML = `Total <b>${num.format(total)} %</b>
    <span class="${ok ? "bien" : "mal"}">${ok ? "suma 100 %" : `faltan ${num.format(100 - total)} %`}</span>
    · Duración <b>${dias} días</b> (≈ ${Math.ceil(dias / 30)} meses)
    <div class="barra-dist">${estado.etapas.map((e) => `<span style="width:${((Number(e.porcentaje) || 0) / escala) * 100}%"></span>`).join("")}</div>`;
}

const temporizadores = new WeakMap();
function previsualizarCondicion(nodo, texto) {
  const info = $(".e-cond-info", nodo);
  clearTimeout(temporizadores.get(nodo));
  temporizadores.set(nodo, setTimeout(async () => {
    try {
      const r = await api("/api/formula", { formula: texto });
      const problemas = [];
      if (r.clasificacion === "contradicción") problemas.push("contradicción: los fondos nunca se liberarían");
      if (!r.exige_saldo) problemas.push("no exige P");
      if (!r.exige_evidencia) problemas.push("no exige R");
      info.innerHTML = `${esc(r.clasificacion)}` + (problemas.length ? ` · <span class="mal">${esc(problemas.join("; "))}</span>` : "");
    } catch (e) {
      info.innerHTML = `<span class="mal">${esc(e.message)}</span>`;
    }
  }, 300));
}

function actualizarGarantia() {
  if (!estado.tipo) return;
  const monto = Number($("#monto").value);
  const garantia = Number($("#garantia").value);
  const minimo = estado.tipo.cobertura_min;
  const salida = $("#ayuda-garantia");
  if (!monto || !garantia) {
    salida.textContent = `Debe cubrir al menos el ${Math.round(minimo * 100)} % del monto`;
    return;
  }
  const cobertura = garantia / monto;
  salida.innerHTML = `Cobertura <span class="${cobertura >= minimo ? "bien" : "mal"}">${num.format(cobertura * 100)} %</span> · mínimo ${Math.round(minimo * 100)} %`;
}

/* ------------------------------------------------------------- envío */

async function enviar(ev) {
  ev.preventDefault();
  const error = $("#error-formulario");
  error.textContent = "";
  const monto = Number($("#monto").value);
  if (!monto) {
    $("#monto").classList.add("invalido");
    $("#monto").focus();
    error.textContent = "Ingrese el monto del préstamo.";
    return;
  }
  const solicitud = {
    tipo: estado.tipo.id,
    monto,
    plazo_anios: Number($("#plazo").value) || 1,
    garantia: Number($("#garantia").value) || 0,
    etapas: estado.etapas.map((e) => ({ ...e, porcentaje: Number(e.porcentaje) || 0, dias: Number(e.dias) || 0 })),
  };
  const boton = $("#boton-evaluar");
  boton.disabled = true;
  boton.textContent = "Evaluando…";
  try {
    pintarResultado(await api("/api/evaluar", solicitud));
    $("#resultado").scrollIntoView({ behavior: "smooth" });
  } catch (e) {
    error.textContent = e.message;
  } finally {
    boton.disabled = false;
    boton.textContent = "Evaluar solicitud";
  }
}

/* --------------------------------------------------------- resultado */

const VEREDICTOS = {
  APROBADO: ["verde", "Préstamo aprobado", "La propuesta cumple todas las reglas. Estas son las condiciones del contrato."],
  APROBADO_CON_AJUSTES: ["amarillo", "Préstamo aprobado con ajustes", "La propuesta no cumplía algunas reglas ajustables; se aprueba con las etapas que se muestran abajo."],
  RECHAZADO: ["rojo", "Préstamo rechazado", "La solicitud incumple requisitos no negociables:"],
};

const tabla = (cabecera, filas) => `<div class="envoltura-tabla"><table><thead><tr>${cabecera.map((c) =>
  `<th${c.startsWith(">") ? ' class="num"' : ""}>${esc(c.replace(/^>/, ""))}</th>`).join("")}</tr></thead><tbody>${filas.join("")}</tbody></table></div>`;

function pintarResultado(r) {
  const [color, titulo, texto] = VEREDICTOS[r.estado];
  const c = r.contrato;
  let html = `<h2>Resultado</h2><div class="callout callout--${color}"><div><span class="callout__titulo">${titulo}</span><p>${texto}</p>`;
  if (r.razones.length) html += `<ul>${r.razones.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`;
  if (r.ajustes.length) html += `<p><b>Ajustes aplicados</b></p><ul>${r.ajustes.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`;
  html += `</div></div>`;

  if (c) {
    html += `<div class="propiedades">
      ${lectura("Tasa de interés anual", num.format(c.tasa_anual) + " %")}
      ${lectura("Cuota mensual", `${usd2.format(c.pagos.cuota_mensual)} · ${c.pagos.numero_cuotas} cuotas`)}
      ${lectura("Etapas aprobadas", c.etapas.length)}
    </div>`;
    html += `<h3>Etapas del contrato</h3>` + bloqueComparacion(r);
  }
  $("#resultado").innerHTML = html;
  $("#resultado").hidden = false;
}

function bloqueComparacion(r) {
  const p = r.solicitud.etapas, a = r.contrato.etapas;
  const filas = a.map((y, i) => `<tr><td>${i + 1}</td><td>${esc(y.nombre)}</td>
    <td class="num">${p[i] ? num.format(p[i].porcentaje) + " %" : "—"}</td>
    <td class="num">${num.format(y.porcentaje)} %</td><td class="num">${usd2.format(y.monto)}</td></tr>`);
  return tabla(["#", "Etapa", ">% propuesto", ">% aprobado", ">Desembolso"], filas);
}

/* ------------------------------------------------------------ eventos */

document.addEventListener("DOMContentLoaded", () => {
  iniciar();
  $("#tipo").addEventListener("change", (e) => seleccionarTipo(e.target.value));
  $("#num-etapas").addEventListener("change", (e) => ajustarCantidad(Number(e.target.value)));
  $("#usar-plantilla").addEventListener("click", cargarPlantilla);
  $("#repartir").addEventListener("click", () => {
    const n = estado.etapas.length;
    const base = Math.floor((100 / n) * 100) / 100;
    estado.etapas.forEach((e, i) => (e.porcentaje = i === n - 1 ? Math.round((100 - base * (n - 1)) * 100) / 100 : base));
    estado.etapasEditadas = true;
    pintarEtapas();
  });
  $("#lista-etapas").addEventListener("input", (e) => {
    const nodo = e.target.closest(".etapa");
    if (!nodo) return;
    const etapa = estado.etapas[nodo.dataset.i];
    estado.etapasEditadas = true;
    if (e.target.matches(".e-nombre")) etapa.nombre = e.target.value;
    if (e.target.matches(".e-pct")) etapa.porcentaje = e.target.value;
    if (e.target.matches(".e-dias")) etapa.dias = e.target.value;
    if (e.target.matches(".e-cond")) {
      etapa.condicion = e.target.value;
      previsualizarCondicion(nodo, e.target.value);
    }
    pintarTotal();
  });
  $("#lista-etapas").addEventListener("click", (e) => {
    const b = e.target.closest(".e-quitar");
    if (!b || estado.etapas.length <= 1) return;
    estado.etapas.splice(Number(b.closest(".etapa").dataset.i), 1);
    estado.etapasEditadas = true;
    pintarEtapas();
  });
  ["#monto", "#garantia"].forEach((s) => $(s).addEventListener("input", () => {
    $("#monto").classList.remove("invalido");
    actualizarGarantia();
  }));
  $("#formulario").addEventListener("submit", enviar);
});


/* --------------------------------------------------- casos de prueba */

const CASOS = {
  1: { tipo: "casa", monto: 150000, plazo: 20, garantia: 60000, etapas: [
    ["Permisos y diseño", 10, 45], ["Cimientos", 20, 40], ["Obra gris", 30, 90],
    ["Techos e instalaciones", 20, 60], ["Obra fina y acabados", 20, 60]].map((e) => ({ nombre: e[0], porcentaje: e[1], dias: e[2], condicion: CONDICION_DEFECTO })) },
  2: { tipo: "casa", monto: 150000, plazo: 20, garantia: 60000, etapas: [
    ["Permisos y diseño", 10, 45, CONDICION_DEFECTO], ["Cimientos", 20, 40, "P ∧ R ∧ ¬P"], ["Obra gris", 30, 90, CONDICION_DEFECTO],
    ["Techos e instalaciones", 20, 60, CONDICION_DEFECTO], ["Obra fina y acabados", 20, 60, CONDICION_DEFECTO]].map((e) => ({ nombre: e[0], porcentaje: e[1], dias: e[2], condicion: e[3] })) },
  3: { tipo: "casa", monto: 150000, plazo: 20, garantia: 60000, etapas: [
    ["Permisos y diseño", 50, 45], ["Cimientos", 30, 40], ["Obra fina y acabados", 30, 60]].map((e) => ({ nombre: e[0], porcentaje: e[1], dias: e[2], condicion: CONDICION_DEFECTO })) },
};

function cargarCaso(n) {
  const c = CASOS[n];
  if (!c) return;
  $("#tipo").value = c.tipo;
  seleccionarTipo(c.tipo);
  $("#monto").value = c.monto;
  $("#plazo").value = c.plazo;
  $("#garantia").value = c.garantia;
  estado.etapas = c.etapas.map((e) => ({ ...e }));
  estado.etapasEditadas = true;
  pintarEtapas();
  $("#lista-etapas").querySelectorAll(".etapa").forEach((nodo) =>
    previsualizarCondicion(nodo, $(".e-cond", nodo).value));
  actualizarGarantia();
  $("#resultado").hidden = true;
}

document.querySelectorAll("[data-caso]").forEach((b) =>
  b.addEventListener("click", () => { cargarCaso(b.dataset.caso); $("#formulario").requestSubmit(); }));
