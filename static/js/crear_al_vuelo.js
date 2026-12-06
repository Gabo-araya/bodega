// Crear al vuelo una categoría o una ubicación desde el formulario del componente (D-056).
//
// El enlace [data-crear-en] (templates/parciales/campo.html) trae con HTMX el formulario a la
// ventana #dialogo-crear y aquí se abre. Al crearla, el servidor responde 204 con el evento
// «bodega:creado» ({catalogo, valor, texto, opciones}): se recargan todas las listas de ese
// catálogo en la página (conservando lo elegido en cada una), la del campo de origen queda con
// la nueva y el foco vuelve a ese campo. Escape o «Cancelar» cierran sin crear nada.
(function () {
  'use strict';

  let origen = null; // El <select> que pidió crear una nueva
  let enlace = null; // El enlace, para devolverle el foco si se cancela

  function dialogo() {
    return document.getElementById('dialogo-crear');
  }

  function enfocarCampo(select) {
    // Con el buscador (D-050), el que recibe el foco es su cuadro de texto.
    const cuadro = document.getElementById(select.id + '-buscar');
    (cuadro || select).focus();
  }

  document.addEventListener('click', function (evento) {
    const pide = evento.target.closest('[data-crear-en]');
    if (pide) {
      origen = document.getElementById(pide.dataset.crearEn);
      enlace = pide;
      return;
    }
    if (evento.target.closest('[data-cerrar-dialogo]')) {
      dialogo().close();
    }
  });

  document.addEventListener('htmx:afterSwap', function (evento) {
    const ventana = dialogo();
    if (!ventana || evento.detail.target.id !== 'dialogo-crear-contenido') {
      return;
    }
    if (!ventana.open) {
      ventana.showModal();
    }
    // Al abrir, el nombre; si volvió con errores, el primer campo con error.
    const campo =
      ventana.querySelector('[aria-invalid="true"]') ||
      ventana.querySelector('input:not([type=hidden]), select, textarea');
    if (campo) {
      const cuadro = campo.hidden ? document.getElementById(campo.id + '-buscar') : null;
      (cuadro || campo).focus();
    }
  });

  document.addEventListener('close', function (evento) {
    if (evento.target === dialogo()) {
      document.getElementById('dialogo-crear-contenido').replaceChildren();
      if (enlace && document.activeElement === document.body) {
        enlace.focus();
      }
    }
  }, true); // «close» no burbujea

  document.body.addEventListener('bodega:creado', function (evento) {
    const datos = evento.detail;
    document
      .querySelectorAll('select[data-catalogo="' + datos.catalogo + '"]')
      .forEach(function (select) {
        const elegido = select === origen ? String(datos.valor) : select.value;
        const vacia = Array.from(select.options).find(function (o) {
          return o.value === '';
        });
        select.replaceChildren();
        if (vacia) {
          select.append(vacia);
        }
        datos.opciones.forEach(function (opcion) {
          select.append(new Option(opcion[1], opcion[0]));
        });
        select.value = elegido;
        select.dispatchEvent(new Event('buscable:actualizar'));
        if (select === origen) {
          select.dispatchEvent(new Event('change', { bubbles: true }));
        }
      });
    const ventana = dialogo();
    const destino = origen;
    enlace = null; // Que al cerrar el foco no vuelva al enlace, sino al campo
    ventana.close();
    if (destino) {
      enfocarCampo(destino);
    }
  });
})();
