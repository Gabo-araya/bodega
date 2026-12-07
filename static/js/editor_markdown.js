// Editor de Markdown (iteración 15, D-076). A cada <textarea data-markdown> le agrega:
// - una barra de formato (role=toolbar, patrón de ARIA: una sola parada de Tab y flechas para
//   moverse) que pone o envuelve lo elegido con su marca: negrita, cursiva, título, lista,
//   lista numerada, enlace, código y tabla. Atajos en el área de texto: Ctrl+B, Ctrl+I, Ctrl+K;
// - un botón «Vista previa» (aria-pressed) que muestra, al lado en pantallas anchas y debajo en
//   las angostas, cómo se verá: la arma el servidor (data-vista-previa) con el mismo Markdown
//   saneado de las páginas, y se actualiza mientras se escribe.
// Lo que se inserta usa execCommand('insertText') cuando el navegador lo tiene, para que Ctrl+Z
// lo deshaga. Sin JavaScript queda el área de texto de siempre.
(function () {
  'use strict';

  const ESPERA = 500; // ms sin escribir antes de pedir la vista previa de nuevo

  // Una marca de título o de lista al comienzo de una línea (con su sangría).
  const MARCA_DE_LINEA = /^(\s*)(?:#{1,6} |[-*+] |\d+\. )/;

  // [nombre, ícono, atajo, cómo]
  const BOTONES = [
    ['Negrita', 'type-bold', 'b', { envolver: '**', ejemplo: 'texto en negrita' }],
    ['Cursiva', 'type-italic', 'i', { envolver: '_', ejemplo: 'texto en cursiva' }],
    ['Título', 'type-h2', '', { linea: '## ', propia: /^#{1,6} /, ejemplo: 'Título' }],
    ['Lista', 'list-ul', '', { linea: '- ', propia: /^[-*+] /, ejemplo: 'elemento' }],
    ['Lista numerada', 'list-ol', '', { linea: '1. ', propia: /^\d+\. /, ejemplo: 'paso' }],
    ['Enlace', 'link-45deg', 'k', { enlace: true }],
    ['Código', 'code', '', { codigo: true }],
    [
      'Tabla',
      'table',
      '',
      { bloque: '| Columna | Columna |\n|---|---|\n| valor | valor |\n', ejemplo: '' },
    ],
  ];

  function csrf(area) {
    const campo = area.form && area.form.querySelector('[name=csrfmiddlewaretoken]');
    if (campo) {
      return campo.value;
    }
    try {
      return JSON.parse(document.body.getAttribute('hx-headers') || '{}')['X-CSRFToken'] || '';
    } catch (error) {
      return '';
    }
  }

  // Reemplaza lo elegido por `texto` y deja elegido desde `desde` hasta `hasta` (relativos al
  // comienzo de lo insertado). Con execCommand, Ctrl+Z lo deshace.
  function insertar(area, texto, desde, hasta) {
    const inicio = area.selectionStart;
    area.focus();
    let hecho = false;
    try {
      hecho = document.execCommand('insertText', false, texto);
    } catch (error) {
      hecho = false;
    }
    if (!hecho) {
      area.setRangeText(texto, area.selectionStart, area.selectionEnd, 'end');
      area.dispatchEvent(new Event('input', { bubbles: true }));
    }
    area.setSelectionRange(inicio + desde, inicio + hasta);
  }

  function aplicar(area, como) {
    const inicio = area.selectionStart;
    const fin = area.selectionEnd;
    const elegido = area.value.slice(inicio, fin);

    if (como.envolver) {
      const texto = elegido || como.ejemplo;
      const m = como.envolver;
      insertar(area, m + texto + m, m.length, m.length + texto.length);
    } else if (como.linea) {
      // Al comienzo de cada línea elegida; si no hay nada, una línea nueva con un ejemplo.
      const antes = area.value.slice(0, inicio);
      const comienzo = antes.lastIndexOf('\n') + 1;
      area.setSelectionRange(comienzo, fin);
      const lineas = area.value.slice(comienzo, fin);
      if (lineas.trim() === '') {
        const texto = como.linea + como.ejemplo;
        insertar(area, texto, como.linea.length, texto.length);
      } else {
        // Reemplaza la marca de título o lista que tenga; si todas ya tienen esta, la quita.
        const partes = lineas.split('\n');
        const conTexto = partes.filter(function (l) {
          return l.trim() !== '';
        });
        const quitar = conTexto.every(function (l) {
          return como.propia.test(l.trimStart());
        });
        let n = 0;
        const texto = partes
          .map(function (l) {
            if (l.trim() === '') {
              return l;
            }
            const sinMarca = l.replace(MARCA_DE_LINEA, '$1');
            if (quitar) {
              return sinMarca;
            }
            n += 1;
            const marca = como.linea === '1. ' ? n + '. ' : como.linea;
            const sangria = sinMarca.match(/^\s*/)[0];
            return sangria + marca + sinMarca.slice(sangria.length);
          })
          .join('\n');
        // El cursor, al final: lo que se escriba después no reemplaza lo que ya estaba.
        insertar(area, texto, texto.length, texto.length);
      }
    } else if (como.enlace) {
      const texto = elegido || 'texto del enlace';
      const resultado = '[' + texto + '](https://)';
      // Queda elegida la dirección, para escribirla encima.
      insertar(area, resultado, texto.length + 3, resultado.length - 1);
    } else if (como.codigo) {
      if (elegido.includes('\n')) {
        const resultado = '```\n' + elegido + '\n```';
        insertar(area, resultado, 4, 4 + elegido.length);
      } else {
        const texto = elegido || 'código';
        insertar(area, '`' + texto + '`', 1, 1 + texto.length);
      }
    } else if (como.bloque) {
      // En su propio párrafo.
      const antes = area.value.slice(0, inicio);
      let separador = '\n\n';
      if (antes === '' || antes.endsWith('\n\n')) {
        separador = '';
      } else if (antes.endsWith('\n')) {
        separador = '\n';
      }
      const texto = separador + como.bloque;
      insertar(area, texto, separador.length, texto.length);
    }
  }

  function preparar(area) {
    if (area.dataset.markdownListo) {
      return;
    }
    area.dataset.markdownListo = '1';
    const rotulo = area.id ? document.querySelector('label[for="' + area.id + '"]') : null;
    const nombre = rotulo ? rotulo.textContent.replace(/\(obligatorio\)/, '').trim() : 'el texto';

    const editor = document.createElement('div');
    editor.className = 'editor-markdown';
    const barra = document.createElement('div');
    barra.className = 'btn-toolbar gap-1 mb-1 editor-markdown-barra';
    barra.setAttribute('role', 'toolbar');
    barra.setAttribute('aria-label', 'Formato de ' + nombre.toLowerCase());
    barra.setAttribute('aria-controls', area.id);

    const botones = [];
    function boton(texto, icono, atajo) {
      const b = document.createElement('button');
      b.type = 'button';
      b.className = 'btn btn-outline-secondary btn-sm';
      b.setAttribute('aria-label', texto);
      b.title = atajo ? texto + ' (Ctrl+' + atajo.toUpperCase() + ')' : texto;
      if (atajo) {
        b.setAttribute('aria-keyshortcuts', 'Control+' + atajo.toUpperCase());
      }
      const i = document.createElement('i');
      i.className = 'bi bi-' + icono;
      i.setAttribute('aria-hidden', 'true');
      b.append(i);
      b.tabIndex = botones.length === 0 ? 0 : -1;
      botones.push(b);
      return b;
    }

    const formato = document.createElement('div');
    formato.className = 'd-flex flex-wrap gap-1';
    BOTONES.forEach(function (d) {
      const b = boton(d[0], d[1], d[2]);
      b.addEventListener('click', function () {
        aplicar(area, d[3]);
      });
      formato.append(b);
    });
    const previa = boton('Vista previa', 'eye', '');
    previa.setAttribute('aria-pressed', 'false');
    const textoPrevia = document.createElement('span');
    textoPrevia.className = 'ms-1';
    textoPrevia.textContent = 'Vista previa';
    previa.append(textoPrevia);
    previa.removeAttribute('aria-label'); // Su texto visible es su nombre
    previa.classList.add('ms-auto');
    barra.append(formato, previa);

    // Flechas, Inicio y Fin entre los botones; Tab sale de la barra.
    barra.addEventListener('keydown', function (evento) {
      const i = botones.indexOf(document.activeElement);
      if (i < 0) {
        return;
      }
      let j = null;
      if (evento.key === 'ArrowRight') {
        j = (i + 1) % botones.length;
      } else if (evento.key === 'ArrowLeft') {
        j = (i - 1 + botones.length) % botones.length;
      } else if (evento.key === 'Home') {
        j = 0;
      } else if (evento.key === 'End') {
        j = botones.length - 1;
      }
      if (j !== null) {
        evento.preventDefault();
        botones[i].tabIndex = -1;
        botones[j].tabIndex = 0;
        botones[j].focus();
      }
    });

    const cuerpo = document.createElement('div');
    cuerpo.className = 'editor-markdown-cuerpo';
    const vista = document.createElement('div');
    vista.className = 'editor-markdown-vista contenido-markdown border rounded p-2';
    vista.setAttribute('role', 'region');
    vista.setAttribute('aria-label', 'Vista previa de ' + nombre.toLowerCase());
    vista.tabIndex = 0; // Puede ser larga: se recorre con el teclado
    vista.hidden = true;

    area.before(editor);
    cuerpo.append(area, vista);
    editor.append(barra, cuerpo);

    let espera = null;
    let pedido = 0;
    function pedirVista() {
      const este = ++pedido;
      const datos = new FormData();
      datos.append('texto', area.value);
      datos.append('nivel', area.dataset.nivel || '3');
      fetch(area.dataset.vistaPrevia, {
        method: 'POST',
        body: datos,
        credentials: 'same-origin',
        headers: { 'X-CSRFToken': csrf(area) },
      })
        .then(function (r) {
          return r.ok ? r.text() : Promise.reject(r.status);
        })
        .then(function (html) {
          if (este === pedido) {
            // HTML saneado por el servidor (nh3), el mismo de las páginas.
            vista.innerHTML = html;
          }
        })
        .catch(function () {
          if (este === pedido) {
            vista.textContent = 'No se pudo armar la vista previa.';
          }
        });
    }

    previa.addEventListener('click', function () {
      const abrir = previa.getAttribute('aria-pressed') !== 'true';
      previa.setAttribute('aria-pressed', abrir ? 'true' : 'false');
      vista.hidden = !abrir;
      editor.classList.toggle('con-vista', abrir);
      if (abrir) {
        pedirVista();
      }
    });
    area.addEventListener('input', function () {
      if (vista.hidden) {
        return;
      }
      clearTimeout(espera);
      espera = setTimeout(pedirVista, ESPERA);
    });

    area.addEventListener('keydown', function (evento) {
      if (!(evento.ctrlKey || evento.metaKey) || evento.altKey || evento.shiftKey) {
        return;
      }
      const d = BOTONES.find(function (b) {
        return b[2] && b[2] === evento.key.toLowerCase();
      });
      if (d) {
        evento.preventDefault();
        aplicar(area, d[3]);
      }
    });
  }

  function prepararEn(raiz) {
    raiz.querySelectorAll('textarea[data-markdown]').forEach(preparar);
  }

  document.addEventListener('DOMContentLoaded', function () {
    prepararEn(document);
  });
  document.addEventListener('htmx:load', function (evento) {
    prepararEn(evento.detail.elt);
  });
})();
