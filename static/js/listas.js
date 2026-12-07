// Listas con HTMX (metodología §6 y §7).
// Después de cambiar de página, el foco va al título de los resultados: así el teclado y el
// lector de pantalla siguen desde ahí y no desde un enlace que ya no existe.
// Al escribir en la búsqueda no se mueve: el usuario sigue escribiendo.
// Atrás y Adelante nunca muestran una copia vieja (iteración 13: una ubicación recién creada no
// aparecía): HTMX no guarda fotos de las páginas (historyCacheSize 0 en base_comun.html, así
// que la pide de nuevo) y una página que el navegador congeló (bfcache) se recarga al volver.
(function () {
  'use strict';

  window.addEventListener('pageshow', function (evento) {
    if (evento.persisted) {
      window.location.reload();
    }
  });

  document.addEventListener('htmx:afterSettle', function (evento) {
    const origen = evento.detail.requestConfig && evento.detail.requestConfig.elt;
    const selector = origen && origen.dataset ? origen.dataset.enfocar : null;
    if (!selector) {
      return;
    }
    const destino = document.querySelector(selector);
    if (destino) {
      destino.focus();
    }
  });
})();
