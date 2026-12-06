// El visor de imágenes (P9): un enlace [data-visor="título"] a una imagen la muestra en una
// ventana sobre la página (templates/parciales/visor_imagen.html), con un botón para abrirla
// más grande en otra pestaña. El texto alternativo es el de su miniatura, o data-visor-alt.
// Con Ctrl, Cmd, Mayús o el botón del medio, el enlace hace lo de siempre. Sin JavaScript, abre
// la imagen. <dialog> con showModal: atrapa el foco, Esc lo cierra y el foco vuelve al enlace.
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
    ventana.showModal();
  });

  document.addEventListener('close', function (evento) {
    if (evento.target === visor()) {
      evento.target.querySelector('[data-visor-marco]').replaceChildren(); // No queda atrás
    }
  }, true); // «close» no burbujea
})();
