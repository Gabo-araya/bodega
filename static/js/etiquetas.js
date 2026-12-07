// Selector de etiquetas (iteración 14, D-075). Cada <input data-etiquetas> (el texto con comas
// de core.formularios.ConEtiquetas) se cambia por:
// - la lista de las elegidas, cada una con su botón «Quitar»;
// - un cuadro para agregar, con el patrón «combobox» de ARIA 1.2 (como static/js/buscador.js):
//   muestra las que ya existen (las pide a data-sugerencias al enfocarlo) que coinciden con lo
//   escrito, sin tildes ni
//   mayúsculas, y al final «Crear «…»» si lo escrito es nueva. Enter o coma la agrega.
// - un aviso (role=status) que dice lo que se agregó o quitó.
// El <input> original queda oculto con el texto con comas: es lo que se envía. Sin JavaScript,
// se escribe a mano como siempre.
(function () {
  'use strict';

  const MAXIMO_VISIBLES = 30;

  function normalizar(texto) {
    return texto.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  }

  function limpiar(texto) {
    return texto.replace(/,/g, ' ').replace(/\s+/g, ' ').trim();
  }

  function preparar(original) {
    if (original.dataset.etiquetasListo) {
      return;
    }
    original.dataset.etiquetasListo = '1';
    const id = original.id;
    const maximo = parseInt(original.dataset.maximo, 10) || 10;
    const largo = parseInt(original.dataset.largo, 10) || 40;
    // Las que ya existen se piden la primera vez que se usa el cuadro; sin ellas, igual se
    // pueden escribir nuevas.
    let sugerencias = [];
    let pedidas = false;
    function pedirSugerencias() {
      if (pedidas || !original.dataset.sugerencias) {
        return;
      }
      pedidas = true;
      fetch(original.dataset.sugerencias, { credentials: 'same-origin' })
        .then(function (respuesta) {
          return respuesta.ok ? respuesta.json() : [];
        })
        .then(function (nombres) {
          sugerencias = Array.isArray(nombres) ? nombres : [];
          if (document.activeElement === entrada && limpiar(entrada.value)) {
            mostrar();
          }
        })
        .catch(function () {
          pedidas = false; // Se vuelve a intentar la próxima vez
        });
    }
    let elegidas = original.value.split(',').map(limpiar).filter(Boolean);

    const editor = document.createElement('div');
    editor.className = 'etiquetas-editor';

    const lista = document.createElement('ul');
    lista.className = 'list-unstyled d-flex flex-wrap gap-1 mb-1 etiquetas-elegidas';
    lista.setAttribute('aria-label', 'Etiquetas elegidas');

    const caja = document.createElement('div');
    caja.className = 'buscador';
    const entrada = document.createElement('input');
    entrada.type = 'text';
    entrada.id = id + '-agregar';
    entrada.className = original.className;
    entrada.autocomplete = 'off';
    entrada.spellcheck = false;
    entrada.maxLength = largo;
    entrada.placeholder = 'Agregar una etiqueta';
    entrada.setAttribute('role', 'combobox');
    entrada.setAttribute('aria-autocomplete', 'list');
    entrada.setAttribute('aria-expanded', 'false');
    entrada.setAttribute('aria-controls', id + '-opciones');
    for (const atributo of ['aria-describedby', 'aria-invalid']) {
      if (original.hasAttribute(atributo)) {
        entrada.setAttribute(atributo, original.getAttribute(atributo));
      }
    }
    const opciones = document.createElement('ul');
    opciones.id = id + '-opciones';
    opciones.className = 'buscador-opciones';
    opciones.setAttribute('role', 'listbox');
    opciones.hidden = true;

    const aviso = document.createElement('p');
    aviso.className = 'visually-hidden';
    aviso.setAttribute('role', 'status');

    // Su <label> pasa a nombrar el cuadro de agregar; la lista de opciones se nombra igual.
    const rotulo = document.querySelector('label[for="' + id + '"]');
    if (rotulo) {
      rotulo.htmlFor = entrada.id;
      rotulo.id = rotulo.id || id + '-rotulo';
      opciones.setAttribute('aria-labelledby', rotulo.id);
    }
    document.querySelectorAll('a[href="#' + id + '"]').forEach(function (enlace) {
      enlace.setAttribute('href', '#' + entrada.id);
    });

    original.hidden = true;
    original.tabIndex = -1;
    original.after(editor);
    caja.append(entrada, opciones);
    editor.append(lista, caja, aviso);

    let visibles = [];
    let activa = -1;

    function sincronizar() {
      original.value = elegidas.join(', ');
      lista.replaceChildren();
      elegidas.forEach(function (nombre) {
        const item = document.createElement('li');
        item.className = 'badge rounded-pill bg-body-tertiary text-body border etiqueta-elegida';
        const texto = document.createElement('span');
        texto.textContent = nombre;
        const quitar = document.createElement('button');
        quitar.type = 'button';
        quitar.className = 'btn btn-sm etiqueta-quitar';
        quitar.setAttribute('aria-label', 'Quitar ' + nombre);
        quitar.title = 'Quitar';
        const icono = document.createElement('i');
        icono.className = 'bi bi-x-lg';
        icono.setAttribute('aria-hidden', 'true');
        quitar.append(icono);
        quitar.addEventListener('click', function () {
          sacar(nombre);
          entrada.focus();
        });
        item.append(texto, quitar);
        lista.append(item);
      });
      lista.hidden = elegidas.length === 0;
    }

    function yaEsta(nombre) {
      const clave = normalizar(nombre);
      return elegidas.some(function (e) {
        return normalizar(e) === clave;
      });
    }

    function agregar(nombre) {
      nombre = limpiar(nombre).slice(0, largo);
      entrada.value = '';
      cerrar();
      if (!nombre) {
        return;
      }
      if (yaEsta(nombre)) {
        aviso.textContent = '«' + nombre + '» ya estaba.';
        return;
      }
      if (elegidas.length >= maximo) {
        aviso.textContent = 'Como máximo ' + maximo + ' etiquetas.';
        return;
      }
      // Si ya existe con otras mayúsculas o tildes, se usa como existe.
      const existente = sugerencias.find(function (s) {
        return s.toLowerCase() === nombre.toLowerCase();
      });
      elegidas.push(existente || nombre);
      sincronizar();
      aviso.textContent = 'Se agregó «' + (existente || nombre) + '»' + (existente ? '.' : ' (nueva).');
    }

    function sacar(nombre) {
      elegidas = elegidas.filter(function (e) {
        return e !== nombre;
      });
      sincronizar();
      aviso.textContent = 'Se quitó «' + nombre + '».';
    }

    function cerrar() {
      opciones.hidden = true;
      entrada.setAttribute('aria-expanded', 'false');
      entrada.removeAttribute('aria-activedescendant');
      activa = -1;
    }

    function marcar(indice) {
      const items = opciones.querySelectorAll('[role="option"]:not([aria-disabled])');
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

    function opcion(i, texto, valor) {
      const item = document.createElement('li');
      item.id = id + '-opcion-' + i;
      item.setAttribute('role', 'option');
      item.setAttribute('aria-selected', 'false');
      item.textContent = texto;
      item.addEventListener('mousedown', function (evento) {
        evento.preventDefault(); // Que el cuadro no pierda el foco antes de elegir
        agregar(valor);
      });
      return item;
    }

    function mostrar() {
      const escrito = limpiar(entrada.value);
      const palabras = normalizar(escrito).split(' ').filter(Boolean);
      const coinciden = sugerencias.filter(function (s) {
        const clave = normalizar(s);
        return !yaEsta(s) && palabras.every(function (p) {
          return clave.includes(p);
        });
      });
      visibles = coinciden.slice(0, MAXIMO_VISIBLES);
      const exacta = sugerencias.some(function (s) {
        return normalizar(s) === normalizar(escrito);
      });
      if (escrito && !exacta && !yaEsta(escrito)) {
        visibles.push(escrito); // Crear al vuelo, al final
      }
      opciones.replaceChildren();
      visibles.forEach(function (valor, i) {
        const nueva = escrito && valor === escrito && !exacta;
        opciones.append(opcion(i, nueva ? 'Crear «' + valor + '»' : valor, valor));
      });
      if (!visibles.length) {
        if (!escrito) {
          cerrar();
          return;
        }
        const nada = document.createElement('li');
        nada.className = 'buscador-nada';
        nada.setAttribute('role', 'option');
        nada.setAttribute('aria-disabled', 'true');
        nada.setAttribute('aria-selected', 'false');
        nada.textContent = 'Ya está elegida';
        opciones.append(nada);
      }
      opciones.hidden = false;
      entrada.setAttribute('aria-expanded', 'true');
      activa = -1;
      entrada.removeAttribute('aria-activedescendant');
    }

    entrada.addEventListener('input', function () {
      if (entrada.value.includes(',')) {
        entrada.value.split(',').forEach(agregar); // Pegar «a, b» agrega las dos
        return;
      }
      mostrar();
    });
    entrada.addEventListener('click', function () {
      if (opciones.hidden) {
        mostrar();
      }
    });
    entrada.addEventListener('keydown', function (evento) {
      if (evento.key === 'ArrowDown' || evento.key === 'ArrowUp') {
        evento.preventDefault();
        if (opciones.hidden) {
          mostrar();
        }
        if (!visibles.length) {
          return;
        }
        const paso = evento.key === 'ArrowDown' ? 1 : -1;
        marcar((activa + paso + visibles.length) % visibles.length);
      } else if (evento.key === 'Enter') {
        // Con algo escrito o marcado, Enter agrega; con el cuadro vacío, envía el formulario.
        if (activa >= 0 && !opciones.hidden) {
          evento.preventDefault();
          agregar(visibles[activa]);
        } else if (limpiar(entrada.value)) {
          evento.preventDefault();
          agregar(entrada.value);
        }
      } else if (evento.key === 'Escape') {
        if (!opciones.hidden) {
          evento.preventDefault();
          cerrar();
        }
      } else if (evento.key === 'Backspace' && entrada.value === '' && elegidas.length) {
        sacar(elegidas[elegidas.length - 1]); // Borrar con el cuadro vacío quita la última
      }
    });
    entrada.addEventListener('focus', pedirSugerencias);
    entrada.addEventListener('blur', cerrar);
    // Lo escrito sin Enter también vale al guardar.
    const formulario = original.form;
    if (formulario) {
      formulario.addEventListener('submit', function () {
        if (limpiar(entrada.value)) {
          agregar(entrada.value);
        }
      });
    }

    sincronizar();
  }

  function prepararEn(raiz) {
    raiz.querySelectorAll('input[data-etiquetas]').forEach(preparar);
  }

  document.addEventListener('DOMContentLoaded', function () {
    prepararEn(document);
  });
  document.addEventListener('htmx:load', function (evento) {
    prepararEn(evento.detail.elt);
  });
})();
