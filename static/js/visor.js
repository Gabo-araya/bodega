// El visor de imágenes (P9): un enlace [data-visor="título"] a una imagen la muestra en una
// ventana sobre la página (templates/parciales/visor_imagen.html), con un botón para abrirla
// más grande en otra pestaña. El texto alternativo es el de su miniatura, o data-visor-alt.
// Con Ctrl, Cmd, Mayús o el botón del medio, el enlace hace lo de siempre. Sin JavaScript, abre
// la imagen. <dialog> con showModal: atrapa el foco, Esc lo cierra y el foco vuelve al enlace.
// Con data-visor-estrella="<id de su formulario de estrella>", el visor ofrece esa estrella
// (D-067): su botón envía ese mismo formulario (atributo form) y muestra su estado.
(function () {
  'use strict';

  function visor() {
    return document.getElementById('visor-imagen');
  }

  document.addEventListener('click', function (evento) {
    const ventana = visor();
    if (!ventana) {
      return;
    }
    if (ventana.open) {
      // Un clic en el fondo (el propio <dialog>, fuera de su contenido) o en «Cerrar».
      if (evento.target === ventana || evento.target.closest('[data-visor-cerrar]')) {
        ventana.close();
      }
      return;
    }
    const enlace = evento.target.closest('a[data-visor]');
    if (!enlace || evento.button !== 0 || evento.ctrlKey || evento.metaKey || evento.shiftKey || evento.altKey) {
      return;
    }
    evento.preventDefault();
    const miniatura = enlace.querySelector('img');
    const foto = document.createElement('img');
    foto.className = 'visor-foto rounded';
    foto.src = enlace.href;
    foto.alt = enlace.dataset.visorAlt || (miniatura ? miniatura.alt : '');
    ventana.querySelector('#visor-titulo').textContent = enlace.dataset.visor;
    ventana.querySelector('[data-visor-abrir]').setAttribute('href', enlace.getAttribute('href'));
    ventana.querySelector('[data-visor-marco]').replaceChildren(foto);
    estrella(ventana.querySelector('button[data-visor-estrella]'), enlace.dataset.visorEstrella);
    ventana.showModal();
  });

  function estrella(boton, idFormulario) {
    const original = idFormulario && document.querySelector('#' + CSS.escape(idFormulario) + ' button');
    boton.hidden = !original;
    if (!original) {
      boton.removeAttribute('form');
      return;
    }
    const marcada = original.getAttribute('aria-pressed') === 'true';
    boton.setAttribute('form', idFormulario);
    boton.setAttribute('aria-pressed', String(marcada));
    boton.querySelector('.bi').className = marcada ? 'bi bi-star-fill' : 'bi bi-star';
  }

  document.addEventListener('close', function (evento) {
    if (evento.target === visor()) {
      evento.target.querySelector('[data-visor-marco]').replaceChildren(); // No queda atrás
    }
  }, true); // «close» no burbujea
})();
