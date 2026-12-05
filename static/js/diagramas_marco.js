/* Marco de los diagramas (DOC-4, D-041). Corre dentro de /diagramas/marco/, la única página
   con estilos en línea permitidos: Mermaid los necesita para dibujar. Recibe el código de la
   página que lo contiene (mismo origen), lo dibuja y le devuelve el SVG como texto. */
(function () {
  'use strict';

  const BASE = {
    startOnLoad: false,
    securityLevel: 'strict', // Sin HTML ni clics en las etiquetas (Mermaid lo limpia)
    htmlLabels: false, // Texto SVG: el diagrama se muestra como imagen, sin foreignObject
    flowchart: { htmlLabels: false },
    fontFamily: 'system-ui, sans-serif',
    themeVariables: { fontSize: '16px' }, // Como el texto de la página
  };

  window.addEventListener('message', async function (evento) {
    if (evento.origin !== window.location.origin || evento.source !== window.parent) {
      return;
    }
    const datos = evento.data || {};
    if (typeof datos.codigo !== 'string' || typeof datos.id !== 'number') {
      return;
    }
    window.mermaid.initialize(Object.assign({}, BASE, {
      theme: datos.tema === 'dark' ? 'dark' : 'neutral',
    }));
    let respuesta;
    try {
      const resultado = await window.mermaid.render('diagrama-' + datos.id, datos.codigo);
      respuesta = { id: datos.id, svg: resultado.svg };
    } catch (error) {
      respuesta = { id: datos.id, error: String((error && error.message) || error) };
    }
    window.parent.postMessage(respuesta, window.location.origin);
  });

  window.parent.postMessage({ listo: true }, window.location.origin);
})();
