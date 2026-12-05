// Tema claro, oscuro o automático con data-bs-theme de Bootstrap (metodología §6).
// Se carga en <head> sin defer para aplicar el tema antes de pintar la página.
(function () {
  'use strict';

  const CLAVE = 'bodega-tema';
  const TEMAS = ['auto', 'light', 'dark'];
  const NOMBRES = { auto: 'automático', light: 'claro', dark: 'oscuro' };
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
    document.querySelectorAll('[data-tema-nombre]').forEach(function (nombre) {
      nombre.textContent = NOMBRES[tema];
    });
  }

  aplicar(leer());

  prefiereOscuro.addEventListener('change', function () {
    if (leer() === 'auto') {
      aplicar('auto');
    }
  });

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-tema-boton]').forEach(function (boton) {
      boton.hidden = false;
      boton.addEventListener('click', function () {
        const siguiente = TEMAS[(TEMAS.indexOf(leer()) + 1) % TEMAS.length];
        guardar(siguiente);
        aplicar(siguiente);
      });
    });
    aplicar(leer());
  });
})();
