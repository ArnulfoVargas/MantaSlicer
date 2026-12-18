<p align="center">
  <img src="resources/images/MantaSlicer-logo.svg" alt="Arrecife, logo de MantaSlicer: silueta de una mantarraya dentro de un emblema" width="144">
</p>

# MantaSlicer

MantaSlicer es un fork experimental de [OrcaSlicer](https://github.com/OrcaSlicer/OrcaSlicer) para impresión 3D FFF. Conserva la interfaz, los perfiles y el flujo de trabajo con proyectos 3MF de OrcaSlicer. El foco del fork es explorar soportes que gasten menos filamento o sean más fáciles de retirar, y medir el rendimiento del laminado sin cambiar el comportamiento por defecto.

## Smart Support Optimizer

El **Optimizador inteligente de soportes** añade modos experimentales para soportes normales. **Eco** compara cuánto material consumirían distintas geometrías y conserva el soporte original si no encuentra ahorro. **Retirada fácil** prueba geometrías pensadas para facilitar que el soporte se desprenda. Los modos están apagados por defecto. Si los activas, revisa las trayectorias en la vista previa antes de imprimir.

En una prueba con una pieza en T y soporte Grid denso, el modo Eco pasó de **9,36 g a 7,98 g** de soporte estimado por el laminador. Ese resultado corresponde a una sola configuración: no mide la facilidad de retirada en una impresión real ni demuestra que MantaSlicer lamine más rápido en general.

## Documentación

- [Cómo activar el optimizador y qué muestran las pruebas](tools/fork_bench/RESULTADOS.md)
- [Geometría y retirada de soportes](tools/fork_bench/SOPORTES.md)
- [Cómo reproducir los benchmarks](tools/fork_bench/README.md)
- [Hoja de ruta](ROADMAP.md)

Para los ajustes heredados y las instrucciones de compilación de la base, consulta la [wiki de OrcaSlicer](https://www.orcaslicer.com/wiki) y su [guía de compilación](https://www.orcaslicer.com/wiki/how_to_build).

## Agradecimientos

- **[OrcaSlicer](https://github.com/OrcaSlicer/OrcaSlicer)**: gracias a sus mantenedores y a su comunidad por crear y mantener el código fuente original del que nace MantaSlicer. El [README original](https://github.com/OrcaSlicer/OrcaSlicer#readme) documenta también los proyectos y las personas que hicieron posible esa base.
- **Iker Libano**: gracias por inspirar la exploración de soportes con geometrías que buscan hacerlos más fáciles de retirar.

## Licencia

MantaSlicer conserva la licencia [GNU Affero General Public License, versión 3 (AGPL-3.0)](LICENSE.txt). Para los componentes heredados con condiciones propias, consulta los avisos correspondientes en el código y las [notas de licencia de OrcaSlicer](https://github.com/OrcaSlicer/OrcaSlicer#license).
