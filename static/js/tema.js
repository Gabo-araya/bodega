// Tema claro, oscuro o automático con data-bs-theme de Bootstrap (metodología §6).
// Se carga en <head> sin defer para aplicar el tema antes de pintar la página.
(function () {
  'use strict';

  const CLAVE = 'bodega-tema';
  const TEMAS = ['auto', 'light', 'dark'];
  const prefiereOscuro = window.matchMedia('(prefers-color-scheme: dark)');

  function leer() {
    try {
      const tema = localStorage.getItem(CLAVE);
      return TEMAS.includes(tema) ? tema : 'auto';
    } catch (error) {
      return 'auto'; // Almacenamiento bloqueado por el navegador
    }
  }

  function guardar(tema) {
    try {
      localStorage.setItem(CLAVE, tema);
    } catch (error) {
      // Sin almacenamiento, el tema dura hasta recargar la página.
    }
  }

  function aplicar(tema) {
    const efectivo = tema === 'auto' ? (prefiereOscuro.matches ? 'dark' : 'light') : tema;
    document.documentElement.setAttribute('data-bs-theme', efectivo);
  }

  aplicar(leer());

  prefiereOscuro.addEventListener('change', function () {
    if (leer() === 'auto') {
      aplicar('auto');
    }
  });

  // D-052: el tema se elige en Config, con tres opciones que solo funcionan con JavaScript.
  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-tema-opciones]').forEach(function (grupo) {
      grupo.hidden = false;
      grupo.querySelectorAll('input[name="tema"]').forEach(function (opcion) {
        opcion.checked = opcion.value === leer();
        opcion.addEventListener('change', function () {
          guardar(opcion.value);
          aplicar(opcion.value);
        });
      });
    });
  });
})();
