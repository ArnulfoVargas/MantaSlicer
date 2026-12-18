# Roadmap del fork de OrcaSlicer

[Motor original](https://github.com/OrcaSlicer/OrcaSlicer) · [Base de desarrollo](https://github.com/OrcaSlicer/OrcaSlicer/commit/96c4acfe7a32aae28312f2786128296805d81c00) · [Cómo medir](tools/fork_bench/README.md) · [Geometría y retirada de soportes](tools/fork_bench/SOPORTES.md)

El fork conserva la interfaz, los perfiles, los proyectos 3MF y el motor C++ de OrcaSlicer. Prioriza el rendimiento y los soportes desmontables. El laminado no planar será opcional e independiente de esas mejoras. Este documento diferencia los cambios disponibles en el código de las propuestas pendientes de validación.

## Reglas de compatibilidad

- Los proyectos sin ajustes nuevos conservan su comportamiento. No activar un experimento al importar un archivo, actualizar la aplicación ni seleccionar una impresora.
- Mantener el Z Contouring existente y respetar el valor guardado de `zaa_enabled`. El modo no planar multicapa tendrá un ajuste independiente, desactivado por defecto. El primer prototipo requerirá activación explícita por objeto y perfil de cabezal validado. No aplicar ZAA dos veces sobre una trayectoria.
- Guardar versiones de los ajustes experimentales y probar apertura, guardado y reapertura en el fork y upstream. Documentar degradación de opciones desconocidas. Evitar cambios en los perfiles del fabricante.
- Separar cambios por funcionalidad. Sincronizar con `git fetch upstream main` y fusionar `upstream/main` en una rama de integración. Revisar conflictos en Print, GCode, Support y perfiles. Ejecutar la matriz de pruebas antes de integrar. Mantener el remoto de publicación en el fork. Verificar que el clon tiene historia suficiente antes de fusionar.
- Release para macOS arm64, Windows x64 y Linux x64. Comparar cada plataforma contra su propia referencia y conservar metadatos de compilación. Evaluar módulos externos o Rust solo si el beneficio medido compensa su mantenimiento.

## Fase 0 · Línea base y regresiones

**En el repositorio.** Banco CLI con datos aislados, calentamiento, orden alternado, tiempos, memoria máxima cuando está disponible, hashes de comandos, caja y cupón en T. Hay [mediciones de OrcaSlicer instalado](tools/fork_bench/results/orca-2.5.3-macos-arm64.json) y un [barrido de siete estilos](tools/fork_bench/results/supports-2.5.3.json). La versión instalada sirve para validar el procedimiento. Para atribuir cambios de rendimiento hay que compilar la revisión base y el fork con las mismas opciones.

**Para cerrar.** Automatizar en CI las pruebas de Python y Catch2. Incluir caja inclinada, domo, cresta delgada, malla densa, perfil multimaterial, muchas islas de soporte, varias copias y edición incremental. Instrumentar cada etapa de Print, incluida memoria de índices y tiempo de cancelación. Ejecutar diez pares en reposo y publicar muestras, mediana y dispersión. Investigar cada diferencia de comandos y revisar por separado comentarios de cambio de capa, metadatos de dispositivos y estimaciones. La comparación de comandos sola no cubre todo el 3MF.

## Fase 1 · Rendimiento y soportes

**Validación en macOS arm64.** En [80 pares de laminados](tools/fork_bench/RESULTADOS.md) se conservaron los comandos con las opciones nuevas apagadas. Los tiempos no muestran una mejora general.

- [ContourZ](src/libslic3r/ContourZ.cpp) reutiliza un extremo solo ante igualdad XY exacta en la misma trayectoria. Conserva el paso de 0,1 mm y evita trigonometría innecesaria.
- [PrintObject](src/libslic3r/PrintObject.cpp) evita indexar una sola capa y limita el progreso de contorneado a un aviso por porcentaje. El contador sigue protegido por un mutex.
- [Retracciones](src/libslic3r/GCode/RetractWhenCrossingPerimeters.cpp) descarta candidatos con un árbol de cajas por capa de soporte y conserva la prueba geométrica exacta. Por debajo de 16 regiones se recorre la lista. Medir si compensa construir el índice con pocas consultas. Revalidar su vida útil si cambia la mutabilidad de la capa.
- [Experimento de soportes](tools/fork_bench/SOPORTES.md) incluye cuatro patrones internos y los modos automáticos Eco y Retirada fácil en soporte normal. El selector es experimental y está apagado por defecto. [Guía y resultados](tools/fork_bench/RESULTADOS.md).

**Siguiente entrega.** Medir fuerza de retirada y marcas en probetas impresas. Probar pestañas y acceso de extracción por separado. Previsualizar rutas de retirada únicamente cuando pase la validación de geometría. Comparar con Grid, Snug y Organic. Después evaluar muestreo adaptativo con límites de error y cruces de aristas, caché inmutable de malla por transformación, presupuesto de memoria y recálculo local de regiones. Evitar compartir cachés mutables entre tareas TBB.

**Criterio de cierre.** Catch2, cancelación, copias, huecos y cambios de capa correctos. Mantener los comandos en las optimizaciones transparentes y demostrar beneficio sobre cargas representativas. Retirar o reajustar optimizaciones que empeoren el caso común. Documentar material y calidad por separado para los nuevos estilos.

## Fase 2 · Tapas no planares opcionales

1. Clasificar parches superiores accesibles por mapas de altura. Empezar por tres ejes, un material, bordes planos e interior sólido. Excluir inicialmente puentes, planchado, costura scarf, raft y cabezales sin validar. Mostrar el motivo de exclusión.
2. Reservar volumen en `posPrepareInfill` antes de crear las trayectorias. Aplicar el campo de altura en `posContouring` en una rama independiente de ZAA. Mantener la ruta plana original como alternativa completa.
3. Integrar el volumen local entre superficies consecutivas, limitar flujo, velocidad y aceleración XYZ y compartir el cálculo entre las dos rutas de salida de GCode. Verificar volumen al invertir la dirección.
4. Comprobar el volumen barrido del cabezal completo después de ordenar viajes, soportes y extrusiones contra el material ya depositado y objetos vecinos. Revisar el G-code final. Ante ambigüedad regenerar en plano y avisar. Bloquear exportación experimental sin validación satisfactoria.
5. Previsualizar espesor, holgura y regiones descartadas. Probar domo, ala, concavidad, pieza vecina y colisión conocida. Con la opción apagada exigir la misma salida de referencia. [Antecedente académico](https://tams.informatik.uni-hamburg.de/research/3d-printing/nonplanar_printing/).

## Fase 3 · Control de calidad

- Inspector de imprimibilidad para cavidades atrapadas, paredes finas, puentes y piezas inaccesibles. Resaltar cada problema en 3D con explicación y alternativa.
- Pintura de calidad por región, paredes adaptativas junto a agujeros y fijaciones, costuras por visibilidad, compensación dimensional por material y orientación. Mantener anulaciones explícitas del usuario.
- Ampliar soportes con paneles plegados y andamios de puentes compartidos. Presentar alternativas por masa, tiempo y facilidad de retirada sin ocultar incertidumbre.
- Comparar optimización de viajes, purgas y retracciones con simulación de caudal y regresiones de archivos multimaterial. Validar con muestras físicas y mediciones de acabado antes de promover ajustes.

## Fase 4 · Investigación

Explorar no planar multicapa y perímetros curvos tras validar las tapas. Probar cómputo GPU para consultas de malla y campos de distancia con referencia CPU y comparación de precisión, memoria y tiempo total. Evaluar relleno orientado según cargas mediante probetas mecánicas, simulación térmica calibrada y automatización mediante la interfaz existente. Cada línea necesita una hipótesis, un control, un conjunto de datos reproducible y una forma de desactivación independiente.
