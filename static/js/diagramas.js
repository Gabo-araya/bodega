/* Diagramas Mermaid (DOC-4, D-041). El servidor deja cada bloque ```mermaid como
   <pre class="diagrama"><code>…</code></pre>: sin JavaScript se lee el código.

   Con JavaScript, un marco oculto del mismo sitio (/diagramas/marco/) carga Mermaid y dibuja
   cada diagrama. Va aparte porque Mermaid inyecta estilos en línea y la CSP de las páginas no
   los permite: el marco tiene su propia CSP. El SVG vuelve como imagen (data:), cuyos estilos
   internos no tocan la página. Se muestra a su tamaño, para que la letra se lea: si es más ancho
   que la columna, se desplaza de lado (el recuadro recibe el foco, para hacerlo con el teclado).
   Debajo queda el código, en un <details>. Si algo falla, el código
   sigue como estaba. Al cambiar el tema se dibujan de nuevo con sus colores. */
(function () {
  'use strict';

  const bloques = [];
  let marco = null;
  let listo = false;

  function tema() {
    return document.documentElement.getAttribute('data-bs-theme') === 'dark' ? 'dark' : 'light';
  }

  function enviarTodos() {
    bloques.forEach(function (bloque, id) {
      marco.contentWindow.postMessage(
        { id: id, codigo: bloque.codigo, tema: tema() }, window.location.origin
      );
    });
  }

  // accTitle de Mermaid, si lo tiene; si no, un texto que remite al código.
  function textoAlternativo(codigo) {
    const titulo = /^\s*accTitle\s*:\s*(.+)$/m.exec(codigo);
    return titulo ? 'Diagrama: ' + titulo[1].trim() : 'Diagrama (su código está debajo)';
  }

  // El tamaño del dibujo, del viewBox: Mermaid usa width="100%", que en una imagen no sirve.
  function svgConTamano(svg) {
    const documento = new DOMParser().parseFromString(svg, 'image/svg+xml');
    const raiz = documento.documentElement;
    const caja = (raiz.getAttribute('viewBox') || '').split(/[\s,]+/).map(Number);
    if (caja.length === 4 && caja[2] > 0 && caja[3] > 0) {
      raiz.setAttribute('width', String(Math.ceil(caja[2])));
      raiz.setAttribute('height', String(Math.ceil(caja[3])));
    }
    raiz.removeAttribute('style');
    return new XMLSerializer().serializeToString(documento);
  }

  function mostrar(id, svg) {
    const bloque = bloques[id];
    if (!bloque) {
      return;
    }
    const fuente = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svgConTamano(svg));
    if (bloque.imagen) {
      bloque.imagen.src = fuente;
      return;
    }
    const figura = document.createElement('figure');
    figura.className = 'diagrama-figura';
    const imagen = document.createElement('img');
    imagen.className = 'diagrama-imagen';
    imagen.alt = textoAlternativo(bloque.codigo);
    imagen.src = fuente;
    const recuadro = document.createElement('div');
    recuadro.className = 'diagrama-desplazable';
    recuadro.tabIndex = 0;
    recuadro.setAttribute('role', 'region');
    recuadro.setAttribute('aria-label', imagen.alt);
    recuadro.appendChild(imagen);
    const detalles = document.createElement('details');
    const resumen = document.createElement('summary');
    resumen.textContent = 'Código del diagrama';
    bloque.pre.replaceWith(figura);
    detalles.append(resumen, bloque.pre);
    figura.append(recuadro, detalles);
    bloque.imagen = imagen;
  }

  function alRecibir(evento) {
    if (evento.origin !== window.location.origin || !marco || evento.source !== marco.contentWindow) {
      return;
    }
    const datos = evento.data || {};
    if (datos.listo) {
      listo = true;
      enviarTodos();
    } else if (typeof datos.svg === 'string') {
      mostrar(datos.id, datos.svg);
    }
    // Con error, el código queda a la vista, como sin JavaScript.
  }

  function iniciar() {
    document.querySelectorAll('pre.diagrama').forEach(function (pre) {
      bloques.push({ pre: pre, codigo: pre.textContent, imagen: null });
    });
    const url = document.body.getAttribute('data-marco-diagramas');
    if (!bloques.length || !url) {
      return;
    }
    window.addEventListener('message', alRecibir);
    marco = document.createElement('iframe');
    marco.className = 'marco-diagramas';
    marco.title = 'Dibujo de diagramas';
    marco.setAttribute('aria-hidden', 'true');
    marco.tabIndex = -1;
    marco.src = url;
    document.body.appendChild(marco);
    // tema.js cambia data-bs-theme: los diagramas se dibujan de nuevo con sus colores.
    new MutationObserver(function () {
      if (listo) {
        enviarTodos();
      }
    }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-bs-theme'] });
  }

  document.addEventListener('DOMContentLoaded', iniciar);
})();
