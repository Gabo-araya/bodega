// Buscar al escribir en una lista larga (D-050): categoría, ubicación y componente.
// Cada <select data-buscable> se cambia por un cuadro de texto con la lista de opciones que
// coinciden, según el patrón «combobox» de ARIA 1.2 (lista con autocompletar). Encuentra cada
// palabra en cualquier parte del texto y sin distinguir tildes ni mayúsculas: «rele» encuentra
// «Relés», «esp c3» encuentra «Microcontroladores › ESP32-C3». El <select> queda oculto y es lo
// que se envía: sin JavaScript, la página muestra la lista de siempre.
// Si sus opciones cambian (crear al vuelo, D-056), el evento «buscable:actualizar» en el <select>
// las vuelve a leer. También prepara los que llegan con HTMX (la ventana de crear al vuelo).
(function () {
  'use strict';

  const MAXIMO = 50; // Opciones visibles a la vez; escribir más afina la lista
  let siguiente = 0;

  function normalizar(texto) {
    return texto.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  }

  function leerOpciones(select) {
    return Array.from(select.options)
      .filter(function (o) {
        return o.value !== '';
      })
      .map(function (o) {
        return { valor: o.value, texto: o.textContent, clave: normalizar(o.textContent) };
      });
  }

  function preparar(select) {
    if (select.dataset.buscableListo) {
      return;
    }
    select.dataset.buscableListo = '1';
    const id = select.id || 'buscable-' + ++siguiente;
    let opciones = leerOpciones(select);
    const vacia = Array.from(select.options).find(function (o) {
      return o.value === '';
    });

    const caja = document.createElement('div');
    caja.className = 'buscador';
    const entrada = document.createElement('input');
    entrada.type = 'text';
    entrada.id = id + '-buscar';
    entrada.className = select.className; // form-select: conserva la flecha de una lista
    entrada.autocomplete = 'off';
    entrada.spellcheck = false;
    entrada.placeholder = vacia ? vacia.textContent : '';
    entrada.setAttribute('role', 'combobox');
    entrada.setAttribute('aria-autocomplete', 'list');
    entrada.setAttribute('aria-expanded', 'false');
    entrada.setAttribute('aria-controls', id + '-opciones');
    for (const atributo of ['aria-describedby', 'aria-invalid', 'required']) {
      if (select.hasAttribute(atributo)) {
        entrada.setAttribute(atributo, select.getAttribute(atributo));
      }
    }
    const lista = document.createElement('ul');
    lista.id = id + '-opciones';
    lista.className = 'buscador-opciones';
    lista.setAttribute('role', 'listbox');
    lista.hidden = true;

    // El nombre del campo: su <label> pasa a nombrar el cuadro; la lista se nombra igual.
    const etiqueta = select.id ? document.querySelector('label[for="' + select.id + '"]') : null;
    if (etiqueta) {
      etiqueta.htmlFor = entrada.id;
      etiqueta.id = etiqueta.id || id + '-etiqueta';
      lista.setAttribute('aria-labelledby', etiqueta.id);
    } else if (select.getAttribute('aria-label')) {
      entrada.setAttribute('aria-label', select.getAttribute('aria-label'));
      lista.setAttribute('aria-label', select.getAttribute('aria-label'));
    }

    // El resumen de errores enlaza al campo: que lleve al cuadro, que es el que recibe el foco.
    if (select.id) {
      document.querySelectorAll('a[href="#' + select.id + '"]').forEach(function (enlace) {
        enlace.setAttribute('href', '#' + entrada.id);
      });
    }

    select.hidden = true;
    select.tabIndex = -1;
    select.after(caja);
    caja.append(entrada, lista);

    let visibles = [];
    let activa = -1;

    function textoElegido() {
      const elegida = select.options[select.selectedIndex];
      return elegida && elegida.value !== '' ? elegida.textContent : '';
    }
    entrada.value = textoElegido();

    select.addEventListener('buscable:actualizar', function () {
      opciones = leerOpciones(select);
      entrada.value = textoElegido();
      cerrar();
    });

    function cerrar() {
      lista.hidden = true;
      entrada.setAttribute('aria-expanded', 'false');
      entrada.removeAttribute('aria-activedescendant');
      activa = -1;
    }

    function marcar(indice) {
      const items = lista.querySelectorAll('[role="option"]');
      items.forEach(function (item, i) {
        item.setAttribute('aria-selected', i === indice ? 'true' : 'false');
      });
      activa = indice;
      if (indice >= 0 && items[indice]) {
        entrada.setAttribute('aria-activedescendant', items[indice].id);
        items[indice].scrollIntoView({ block: 'nearest' });
      } else {
        entrada.removeAttribute('aria-activedescendant');
      }
    }

    function mostrar() {
      const palabras = normalizar(entrada.value).split(/\s+/).filter(Boolean);
      const coinciden = opciones.filter(function (o) {
        return palabras.every(function (p) {
          return o.clave.includes(p);
        });
      });
      visibles = coinciden.slice(0, MAXIMO);
      lista.replaceChildren();
      visibles.forEach(function (o, i) {
        const item = document.createElement('li');
        item.id = id + '-opcion-' + i;
        item.setAttribute('role', 'option');
        item.setAttribute('aria-selected', 'false');
        item.textContent = o.texto;
        item.addEventListener('mousedown', function (evento) {
          evento.preventDefault(); // Que el cuadro no pierda el foco antes de elegir
          elegir(o);
        });
        lista.append(item);
      });
      if (!visibles.length) {
        const nada = document.createElement('li');
        nada.className = 'buscador-nada';
        nada.setAttribute('role', 'option');
        nada.setAttribute('aria-disabled', 'true');
        nada.setAttribute('aria-selected', 'false');
        nada.textContent = 'Sin coincidencias';
        lista.append(nada);
      } else if (coinciden.length > visibles.length) {
        const mas = document.createElement('li');
        mas.className = 'buscador-nada';
        mas.setAttribute('role', 'option');
        mas.setAttribute('aria-disabled', 'true');
        mas.setAttribute('aria-selected', 'false');
        mas.textContent = 'Y ' + (coinciden.length - visibles.length) + ' más: siga escribiendo';
        lista.append(mas);
      }
      lista.hidden = false;
      entrada.setAttribute('aria-expanded', 'true');
      activa = -1;
      entrada.removeAttribute('aria-activedescendant');
    }

    function elegir(opcion) {
      select.value = opcion.valor;
      entrada.value = opcion.texto;
      select.dispatchEvent(new Event('change', { bubbles: true }));
      cerrar();
    }

    // Lo escrito vale solo si es exactamente una opción; si no, el campo queda sin elegir.
    function segunLoEscrito() {
      const clave = normalizar(entrada.value.trim());
      const exacta = opciones.find(function (o) {
        return o.clave === clave;
      });
      select.value = exacta ? exacta.valor : '';
    }

    entrada.addEventListener('input', function () {
      segunLoEscrito();
      mostrar();
    });
    entrada.addEventListener('click', function () {
      if (lista.hidden) {
        mostrar();
      }
    });
    entrada.addEventListener('keydown', function (evento) {
      if (evento.key === 'ArrowDown' || evento.key === 'ArrowUp') {
        evento.preventDefault();
        if (lista.hidden) {
          mostrar();
        }
        if (!visibles.length) {
          return;
        }
        const paso = evento.key === 'ArrowDown' ? 1 : -1;
        marcar((activa + paso + visibles.length) % visibles.length);
      } else if (evento.key === 'Enter') {
        if (!lista.hidden && activa >= 0) {
          evento.preventDefault(); // Elige; no envía el formulario
          elegir(visibles[activa]);
        }
      } else if (evento.key === 'Escape') {
        if (!lista.hidden) {
          evento.preventDefault();
          cerrar();
        }
      }
    });
    entrada.addEventListener('blur', function () {
      // Si lo escrito deja una sola opción, es esa; si no, queda como se escribió.
      if (select.value === '' && entrada.value.trim() !== '' && visibles.length === 1) {
        elegir(visibles[0]);
      }
      cerrar();
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('select[data-buscable]').forEach(preparar);
  });
  document.addEventListener('htmx:load', function (evento) {
    evento.detail.elt.querySelectorAll('select[data-buscable]').forEach(preparar);
  });
})();
