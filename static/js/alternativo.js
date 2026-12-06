// El texto alternativo copia el título (D-064).
// Un campo [data-alternativo-de="id del título"] repite lo que se escribe en el título (o lo que
// le pone soltar_archivo.js) mientras esté vacío o siga siendo la copia. Si se escribe otra cosa
// en él, deja de copiar; si se borra, vuelve a copiar. Sin JavaScript, el servidor usa el título
// cuando llega vacío.
(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    document.querySelectorAll('[data-alternativo-de]').forEach(function (alternativo) {
      const titulo = document.getElementById(alternativo.dataset.alternativoDe);
      if (!titulo) {
        return;
      }
      const largo = alternativo.maxLength > 0 ? alternativo.maxLength : undefined;
      // null: ya traía uno propio. Si vuelve con errores igual al título, sigue copiando.
      const esCopia = alternativo.value === '' || alternativo.value === titulo.value;
      let copia = esCopia ? alternativo.value : null;
      titulo.addEventListener('input', function () {
        if (copia !== null && alternativo.value === copia) {
          alternativo.value = titulo.value.slice(0, largo);
          copia = alternativo.value;
        }
      });
      alternativo.addEventListener('input', function () {
        copia = alternativo.value === '' ? '' : null;
      });
    });
  });
})();
