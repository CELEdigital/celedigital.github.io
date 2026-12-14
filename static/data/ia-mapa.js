/* Mapeo temático «IA y libertad de expresión» (layouts/partials/ia-mapa.html).
 *
 * El mapa ya viene dibujado del servidor. Esto agrega:
 * - clic (o Enter) en una caja con número: la resalta junto con las cajas
 *   conectadas, apaga el resto y dibuja conectores punteados en el <svg>;
 * - clic en una conexión de la leyenda: resalta a todos sus miembros y los
 *   encadena en el orden de data/mapa_ia.yaml;
 * - hover sin nada elegido: vista previa del resaltado, sin apagar el resto;
 * - Esc, un segundo clic o un clic en el fondo limpian la selección.
 * Los conectores se recalculan con un ResizeObserver porque las columnas
 * se reacomodan con el ancho. */
(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";

  function iniciar(mapa) {
    const lienzo = mapa.querySelector("[data-ia-lienzo]");
    const svg = mapa.querySelector("[data-ia-lineas]");
    const estado = mapa.querySelector("[data-ia-estado]");
    if (!lienzo || !svg) return;
    // Frase del estado en el idioma de la página (la pone el partial).
    const conecta = mapa.dataset.txtConecta || " se conecta con: ";

    const nodos = new Map();
    mapa.querySelectorAll("[data-node]").forEach((el) => nodos.set(el.dataset.node, el));

    const conexiones = new Map();
    const chips = Array.from(mapa.querySelectorAll("[data-conexion]"));
    chips.forEach((chip) => {
      conexiones.set(chip.dataset.conexion, {
        nombre: chip.textContent.trim(),
        nodos: chip.dataset.nodos.split(/\s+/).filter((id) => nodos.has(id)),
        chip,
      });
    });

    const titulo = (id) => {
      const boton = nodos.get(id).querySelector("[data-ia-titulo]");
      return boton ? boton.dataset.iaTitulo : id;
    };

    // Lo que está dibujado ahora: null, o { tipo, id, pares, previa }.
    let actual = null;

    /* ── Resaltado ─────────────────────────────────────────────────── */

    function limpiarClases() {
      mapa.classList.remove("ia-mapa--foco", "ia-mapa--previa");
      nodos.forEach((el) => el.classList.remove("is-activo", "is-vinculado"));
      chips.forEach((chip) => chip.setAttribute("aria-pressed", "false"));
    }

    function aplicar(sel) {
      limpiarClases();
      actual = sel;
      if (!sel) {
        svg.replaceChildren();
        if (estado) estado.textContent = "";
        return;
      }
      mapa.classList.add(sel.previa ? "ia-mapa--previa" : "ia-mapa--foco");
      sel.activos.forEach((id) => nodos.get(id).classList.add("is-activo"));
      sel.vinculados.forEach((id) => nodos.get(id).classList.add("is-vinculado"));
      if (sel.tipo === "conexion") {
        conexiones.get(sel.id).chip.setAttribute("aria-pressed", "true");
      }
      if (estado && !sel.previa) {
        estado.replaceChildren();
        const fuerte = document.createElement("strong");
        fuerte.textContent = sel.etiqueta;
        estado.append(fuerte, sel.tipo === "nodo" ? conecta : ": ", sel.lista.map(titulo).join(" · "));
      }
      dibujar();
    }

    function porNodo(id, previa) {
      const el = nodos.get(id);
      const vinculados = [];
      el.dataset.conexiones.split(/\s+/).forEach((cid) => {
        const c = conexiones.get(cid);
        if (!c) return;
        c.nodos.forEach((otro) => {
          if (otro !== id && !vinculados.includes(otro)) vinculados.push(otro);
        });
      });
      return {
        tipo: "nodo",
        id,
        previa,
        etiqueta: titulo(id),
        activos: [id],
        vinculados,
        lista: vinculados,
        pares: vinculados.map((otro) => [id, otro]),
      };
    }

    function porConexion(cid) {
      const c = conexiones.get(cid);
      const pares = [];
      for (let i = 1; i < c.nodos.length; i += 1) pares.push([c.nodos[i - 1], c.nodos[i]]);
      return {
        tipo: "conexion",
        id: cid,
        previa: false,
        etiqueta: c.nombre,
        activos: [],
        vinculados: c.nodos,
        lista: c.nodos,
        pares,
      };
    }

    /* ── Conectores ────────────────────────────────────────────────── */

    function caja(el, base) {
      const r = el.getBoundingClientRect();
      return {
        left: r.left - base.left,
        right: r.right - base.left,
        top: r.top - base.top,
        bottom: r.bottom - base.top,
        cx: r.left - base.left + r.width / 2,
        cy: r.top - base.top + Math.min(r.height / 2, 14),
      };
    }

    function trazo(a, b, ancho, i) {
      const solapan = a.left < b.right && b.left < a.right;
      if (solapan) {
        // Misma columna: el conector sale por un costado y vuelve, como los
        // buses del PDF. Por la derecha, salvo en la última columna.
        const porDerecha = Math.max(a.right, b.right) + 40 < ancho;
        const x1 = porDerecha ? a.right : a.left;
        const x2 = porDerecha ? b.right : b.left;
        const desvio = (porDerecha ? 1 : -1) * (22 + 6 * i);
        const xc = (porDerecha ? Math.max(x1, x2) : Math.min(x1, x2)) + desvio;
        return { d: `M${x1},${a.cy} C${xc},${a.cy} ${xc},${b.cy} ${x2},${b.cy}`, x1, y1: a.cy, x2, y2: b.cy };
      }
      const haciaDerecha = a.cx < b.cx;
      const x1 = haciaDerecha ? a.right : a.left;
      const x2 = haciaDerecha ? b.left : b.right;
      const dx = (x2 - x1) / 2;
      return { d: `M${x1},${a.cy} C${x1 + dx},${a.cy} ${x2 - dx},${b.cy} ${x2},${b.cy}`, x1, y1: a.cy, x2, y2: b.cy };
    }

    function punta(x, y) {
      const c = document.createElementNS(SVG_NS, "circle");
      c.setAttribute("class", "ia-mapa__punta");
      c.setAttribute("cx", x);
      c.setAttribute("cy", y);
      c.setAttribute("r", 3);
      return c;
    }

    function dibujar() {
      svg.replaceChildren();
      if (!actual || getComputedStyle(svg).display === "none") return;
      const base = lienzo.getBoundingClientRect();
      actual.pares.forEach(([idA, idB], i) => {
        const t = trazo(caja(nodos.get(idA), base), caja(nodos.get(idB), base), base.width, i);
        const camino = document.createElementNS(SVG_NS, "path");
        camino.setAttribute("class", "ia-mapa__linea");
        camino.setAttribute("d", t.d);
        svg.append(camino, punta(t.x1, t.y1), punta(t.x2, t.y2));
      });
    }

    /* ── Eventos ───────────────────────────────────────────────────── */

    mapa.addEventListener("click", (ev) => {
      const chip = ev.target.closest("[data-conexion]");
      if (chip) {
        const cid = chip.dataset.conexion;
        aplicar(actual && actual.tipo === "conexion" && actual.id === cid ? null : porConexion(cid));
        return;
      }
      const boton = ev.target.closest(".ia-mapa__boton");
      if (boton) {
        const id = boton.closest("[data-node]").dataset.node;
        const mismo = actual && !actual.previa && actual.tipo === "nodo" && actual.id === id;
        aplicar(mismo ? null : porNodo(id, false));
        return;
      }
      if (actual && !actual.previa && ev.target.closest(".ia-mapa__lienzo")) aplicar(null);
    });

    mapa.querySelectorAll(".ia-mapa__boton").forEach((boton) => {
      const id = boton.closest("[data-node]").dataset.node;
      boton.addEventListener("mouseenter", () => {
        if (!actual) aplicar(porNodo(id, true));
      });
      boton.addEventListener("mouseleave", () => {
        if (actual && actual.previa) aplicar(null);
      });
    });

    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape" && actual) aplicar(null);
    });

    if ("ResizeObserver" in window) {
      new ResizeObserver(() => dibujar()).observe(lienzo);
    } else {
      window.addEventListener("resize", dibujar);
    }
    // Las fuentes web cambian el alto de las cajas cuando terminan de cargar.
    window.addEventListener("load", dibujar);
  }

  function arrancar() {
    document.querySelectorAll("[data-ia-mapa]").forEach(iniciar);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", arrancar);
  } else {
    arrancar();
  }
})();
