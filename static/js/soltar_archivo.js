// Arrastrar y soltar un archivo (iteración 10, paso 2).
// Un campo <input type="file" data-soltar="…"> recibe el archivo que se suelta en cualquier
// parte de la página, y su recuadro se resalta mientras se arrastra. El campo sigue siendo el
// camino del teclado y del lector de pantalla; sin JavaScript, se elige como siempre.
// data-soltar puede nombrar el id de un campo de título: si está vacío, o todavía tiene el
// nombre de un archivo anterior, toma el nombre del archivo sin su extensión.
(function () {
  'use strict';

  const LARGO_TITULO = 120; // Adjunto.titulo

  function sinExtension(nombre) {
    const punto = nombre.lastIndexOf('.');
    return punto > 0 ? nombre.slice(0, punto) : nombre;
  }

  function preparar(campo) {
    const zona = campo.closest('.mb-3') || campo.parentElement;
    zona.classList.add('zona-soltar');

    const aviso = document.createElement('p');
    aviso.className = 'zona-soltar-aviso small mb-2';
    aviso.textContent = 'Arrastre el archivo a esta página o elíjalo con el botón.';
    campo.before(aviso);

    // Vacío al cargar, para que el lector de pantalla anuncie lo que se escriba después.
    const estado = document.createElement('p');
    estado.className = 'small mb-0 mt-1';
    estado.setAttribute('role', 'status');
    campo.after(estado);

    const titulo = campo.dataset.soltar ? document.getElementById(campo.dataset.soltar) : null;
    campo.addEventListener('change', function () {
      estado.textContent = ''; // Lo de un archivo soltado antes ya no vale
      const archivo = campo.files[0];
      if (!archivo || !titulo) {
        return;
      }
      if (titulo.value === '' || titulo.value === titulo.dataset.delArchivo) {
        titulo.value = sinExtension(archivo.name).slice(0, LARGO_TITULO);
        titulo.dataset.delArchivo = titulo.value;
        // Como si se hubiera escrito: el texto alternativo lo copia (alternativo.js, D-064).
        titulo.dispatchEvent(new Event('input', { bubbles: true }));
      }
    });

    return { campo: campo, zona: zona, estado: estado };
  }

  // Lo que se arrastra: archivos del equipo o, por ejemplo, una imagen o un enlace de otra
  // página (iteración 14: eso se perdía sin aviso, o el navegador abría la imagen).
  const TIPOS = ['Files', 'text/uri-list', 'text/html'];

  function conArchivos(evento) {
    return (
      evento.dataTransfer &&
      Array.from(evento.dataTransfer.types).some(function (tipo) {
        return TIPOS.includes(tipo);
      })
    );
  }

  document.addEventListener('DOMContentLoaded', function () {
    const campos = document.querySelectorAll('input[type="file"][data-soltar]');
    if (campos.length !== 1) {
      return; // Con varios no se sabría a cuál va: se eligen con el botón.
    }
    const z = preparar(campos[0]);
    let dentro = 0; // dragenter y dragleave llegan por cada elemento que se cruza

    document.addEventListener('dragenter', function (evento) {
      if (conArchivos(evento)) {
        dentro += 1;
        z.zona.classList.add('zona-soltar-activa');
      }
    });
    document.addEventListener('dragleave', function (evento) {
      if (conArchivos(evento)) {
        dentro = Math.max(0, dentro - 1);
        if (dentro === 0) {
          z.zona.classList.remove('zona-soltar-activa');
        }
      }
    });
    document.addEventListener('dragover', function (evento) {
      if (conArchivos(evento)) {
        evento.preventDefault(); // Si no, el navegador abre el archivo y se pierde el formulario
        evento.dataTransfer.dropEffect = 'copy';
      }
    });
    document.addEventListener('drop', function (evento) {
      if (!conArchivos(evento)) {
        return;
      }
      evento.preventDefault();
      dentro = 0;
      z.zona.classList.remove('zona-soltar-activa');
      const archivos = evento.dataTransfer.files;
      if (!archivos.length) {
        z.estado.textContent =
          'Lo que soltó no es un archivo del equipo (por ejemplo, una imagen de otra página): ' +
          'guárdelo primero en el equipo y suéltelo, o elíjalo con el botón.';
        z.campo.focus();
        return;
      }
      const elegido = new DataTransfer();
      elegido.items.add(archivos[0]);
      z.campo.files = elegido.files;
      z.campo.dispatchEvent(new Event('change', { bubbles: true }));
      z.estado.textContent =
        archivos.length > 1
          ? 'Se soltaron ' + archivos.length + ' archivos; se usa el primero: ' + archivos[0].name + '.'
          : 'Archivo listo: ' + archivos[0].name + '.';
      z.campo.focus();
    });
  });
})();
