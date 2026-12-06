// Ordenar arrastrando, con subir y bajar como alternativa (D-055, WCAG 2.5.7).
//
// Un contenedor [data-ordenable] tiene como hijos directos sus elementos [data-ordenable-item],
// cada uno con su asa (.asa) y sus botones [data-mover="-1"] y [data-mover="1"]
// (templates/parciales/ordenar.html).
// - data-ordenable="filas": filas de un formulario. Renumera su campo orden; se guarda con el
//   formulario.
// - data-ordenable="arbol": hermanas de un árbol. Al soltar, envía sus ids a data-url con HTMX
//   y muestra la respuesta en la región de estado.
// Sin JavaScript nada de esto aparece ([data-con-js] queda oculto) y se ordena con el número.
(function () {
  'use strict';

  function elementos(contenedor) {
    return Array.from(contenedor.querySelectorAll(':scope > [data-ordenable-item]'));
  }

  function regionDeEstado(contenedor) {
    return (
      contenedor.querySelector(':scope > [data-estado-orden]') ||
      document.querySelector('[data-estado-orden]')
    );
  }

  function anunciar(contenedor, texto) {
    const region = regionDeEstado(contenedor);
    if (region) {
      region.textContent = texto;
    }
  }

  function renumerarFilas(contenedor) {
    elementos(contenedor).forEach(function (fila, i) {
      const orden = fila.querySelector('input[name$="-orden"]');
      if (orden) {
        orden.value = i;
      }
    });
    // «Especificación 2»: el número de cada fila, según dónde quedó.
    contenedor.querySelectorAll(':scope > fieldset').forEach(function (fila, i) {
      fila.querySelectorAll('[data-numero]').forEach(function (numero) {
        numero.textContent = i + 1;
      });
    });
  }

  function guardarArbol(contenedor, movido) {
    const ids = elementos(contenedor).map(function (nodo) {
      return nodo.dataset.id;
    });
    htmx.ajax('POST', contenedor.dataset.url, {
      source: contenedor, // Hereda el encabezado CSRF del <body>
      values: { orden: ids.join(','), movido: movido.dataset.id },
      target: regionDeEstado(contenedor),
      swap: 'innerHTML',
    });
  }

  function despuesDeMover(contenedor, movido) {
    if (contenedor.dataset.ordenable === 'arbol') {
      guardarArbol(contenedor, movido);
      return;
    }
    renumerarFilas(contenedor);
    const lista = elementos(contenedor);
    anunciar(
      contenedor,
      'Quedó en el lugar ' + (lista.indexOf(movido) + 1) + ' de ' + lista.length +
        '. Se guarda con el formulario.'
    );
  }

  // Con los botones se mueve la vecina y no el elemento: así el foco sigue en el botón.
  document.addEventListener('click', function (evento) {
    const boton = evento.target.closest('[data-mover]');
    if (!boton) {
      return;
    }
    const elemento = boton.closest('[data-ordenable-item]');
    const contenedor = elemento.parentElement;
    const lista = elementos(contenedor);
    const vecina = lista[lista.indexOf(elemento) + Number(boton.dataset.mover)];
    if (!vecina) {
      anunciar(contenedor, boton.dataset.mover === '-1' ? 'Ya está en el primer lugar.' : 'Ya está en el último lugar.');
      return;
    }
    if (boton.dataset.mover === '-1') {
      elemento.after(vecina);
    } else {
      elemento.before(vecina);
    }
    despuesDeMover(contenedor, elemento);
  });

  function iniciar(raiz) {
    raiz.querySelectorAll('[data-ordenable]').forEach(function (contenedor) {
      if (contenedor.dataset.ordenableListo || typeof Sortable === 'undefined') {
        return;
      }
      contenedor.dataset.ordenableListo = '1';
      Sortable.create(contenedor, {
        handle: '.asa',
        draggable: '[data-ordenable-item]',
        animation: 150,
        ghostClass: 'ordenar-fantasma',
        onEnd: function (evento) {
          if (evento.oldIndex !== evento.newIndex) {
            despuesDeMover(contenedor, evento.item);
          }
        },
      });
    });
    raiz.querySelectorAll('[data-con-js]').forEach(function (elemento) {
      elemento.hidden = false;
    });
    raiz.querySelectorAll('[data-sin-js]').forEach(function (elemento) {
      elemento.hidden = true;
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    iniciar(document);
  });
  document.addEventListener('htmx:load', function (evento) {
    iniciar(evento.detail.elt);
  });
})();
