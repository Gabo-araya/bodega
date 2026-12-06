// Menús desplegables con <details> (D-052): funcionan sin JavaScript; con él, además se
// cierran con Escape (y el foco vuelve a su botón) o al hacer clic fuera de ellos.
(function () {
  'use strict';

  function abiertos() {
    return document.querySelectorAll('details[data-desplegable][open]');
  }

  document.addEventListener('click', function (evento) {
    abiertos().forEach(function (menu) {
      if (!menu.contains(evento.target)) {
        menu.open = false;
      }
    });
  });

  document.addEventListener('keydown', function (evento) {
    if (evento.key !== 'Escape') {
      return;
    }
    abiertos().forEach(function (menu) {
      menu.open = false;
      menu.querySelector('summary').focus();
    });
  });
})();
