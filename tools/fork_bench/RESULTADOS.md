# Pruebas del motor y Smart Support Optimizer

**El modo Eco redujo el material de soporte de 9,36 a 7,98 g en la T con Grid denso.** Con la separación habitual de 2,5 mm conservó Grid y Snug sin cambios. La comparación general de tiempos no demuestra una aceleración sistemática.

## Uso del selector

En el proceso FFF, activar el nivel avanzado, elegir soporte normal y buscar **Optimizador inteligente de soportes (experimental)** en Soporte. Revisar las trayectorias en Previsualización. Los perfiles anteriores y los que omitan `smart_support_optimizer` mantienen el valor `off`. La opción no requiere Z Contouring. Se excluyen los árboles y las impresoras de cinta inclinada.

| Opción | Valor en el perfil | Comportamiento |
|---|---|---|
| Apagado | `off` | Recorrido original |
| Eco | `eco` | Estima volumen extruido de las trayectorias completas de soporte en el original, ventanas y arcos. Conserva el original en empate o si no hay ahorro |
| Retirada fácil | `easy_remove` | Prueba primero la capa perforada. Si no cabe, intenta pliegues |
| Ventanas | `windows` | Vaciados internos rectangulares con cierre plano |
| Arcos | `arches` | Vaciados internos que se estrechan hacia el techo |
| Pliegues | `folds` | Vaciados con perfil quebrado en planta |
| Pestañas desprendibles | `tabs` | Perfora una sola capa bajo la banda superior |

La decisión es por objeto. El motor conserva la banda inferior, la superior y los bordes de la huella común de cada pila continua de base. Evita capas puente, contactos e interfaces. Si no cabe un patrón, conserva el soporte. La evaluación Eco suma longitud por sección de extrusión antes de la exportación. Excluye purgas y retracciones. Las aperturas son interiores y no garantizan una entrada lateral para pinzas. No se han medido resistencia, marcas ni fuerza de retirada. El modo manual puede gastar más material.

![Trayectorias G-code de una de las dos alas de la T](results/support-paths.svg)

Vista superior extraída del G-code del caso denso, coordenadas XY de movimientos G1 con extrusión positiva y tipo Support. Las pestañas se muestran a su única altura modificada. Las demás vistas corresponden a la misma altura intermedia.

## Material estimado por el laminador

Una T de 40 × 20 × 32 mm con dos voladizos de 15 mm, altura nominal de capa de 0,2 mm y filamento genérico. Las cifras representan gramos de soporte e interfaz de toda la pieza. Se verificó el modo registrado en el G-code y se compararon los comandos de 32 laminados. [Datos completos](results/smart.json).

| Base | Apagado | Ventanas | Arcos | Pliegues | Pestañas | Eco | Retirada fácil |
|---|---:|---:|---:|---:|---:|---:|---:|
| Grid, 2,5 mm | 4,1572 | 4,2791 | 4,4268 | 4,3037 | 4,1595 | 4,1572 | 4,1595 |
| Snug, 2,5 mm | 3,8188 | 3,9407 | 3,8287 | 3,9652 | 3,8210 | 3,8188 | 3,8210 |
| Grid denso, 0,5 mm | 9,3617 | 7,9810 | 8,1828 | 8,0669 | 9,3464 | 7,9810 | 9,3464 |
| Organic | 2,1716 | 2,1716 | 2,1716 | 2,1716 | 2,1716 | 2,1716 | 2,1716 |

En la base densa, Eco disminuyó el soporte un 14,75 % y el material de toda la placa un 9,43 % (14,6378 a 13,2571 g). El tiempo de impresión previsto bajó de 105,6 a 100,4 minutos. En este modelo Organic sigue consumiendo menos. Elegir una base más densa para conseguir ese porcentaje aumentaría el gasto absoluto.

El experimento inicial que comparaba área retirada por altura eligió arcos en Grid de 2,5 mm. En ese caso generó un 6,49 % más de soporte. Por ello Eco compara la extrusión de las trayectorias generadas. A cambio usa más CPU y memoria temporal. Con diez pares alternados por separación, el laminado mediano pasó de 104,98 a 108,39 ms con Grid habitual y de 107,00 a 121,50 ms con Grid denso. [Mediciones de Eco](results/eco-timing.json).

## Rendimiento con las opciones nuevas apagadas

Dos compilaciones Release arm64 de OrcaSlicer 2.6.0-dev en la misma Mac, con las mismas dependencias, una de [upstream 96c4acfe](https://github.com/OrcaSlicer/OrcaSlicer/commit/96c4acfe7a32aae28312f2786128296805d81c00) y otra con las fuentes del fork [63909991](https://github.com/arnulfo-vargas/OrcaSlicer/commit/63909991d300f7ce3bc9038cc134d617d5af52bc). El binario de desarrollo se compiló antes de crear el commit y conserva la etiqueta de trabajo e929232d-dirty. Los hashes SHA-256 identifican los ejecutables exactos en el [informe original](results/phase1-macos-arm64.json).

Una ejecución de calentamiento por binario y caso, seguida de 20 pares alternados. El tiempo incluye arranque, laminado y exportación. La tabla muestra medianas, p95 por rango más próximo y máximo de memoria residente. Un delta negativo indica menos tiempo del fork.

| Caso | Original ms | Fork ms | Delta | p95 original / fork ms | RSS original / fork MiB |
|---|---:|---:|---:|---:|---:|
| Caja de 20 mm | 78,28 | 78,72 | +0,56 % | 80,03 / 82,19 | 69,14 / 69,30 |
| T con árbol | 227,44 | 223,99 | −1,51 % | 239,83 / 265,28 | 130,50 / 130,63 |
| T inclinada con ZAA | 248,72 | 248,37 | −0,14 % | 273,22 / 255,07 | 133,88 / 134,08 |
| Doce T con Grid | 564,06 | 563,31 | −0,13 % | 610,30 / 587,76 | 257,67 / 257,98 |

En los 80 pares coincidieron los hashes de comandos sin comentarios ni espacios exteriores. Esto no verifica los metadatos del proyecto ni la compatibilidad de todos los perfiles. Los cambios de las medianas son pequeños frente a la dispersión y el p95 empeoró en dos casos. No hay evidencia de una mejora general de velocidad o memoria.

## Pruebas y límites

- Las 1.034 pruebas CTest de impresión FFF pasaron en el motor final, incluidas la equivalencia de búsquedas de retracciones, la regeneración al cambiar de modo y la conservación de la interfaz. Pasaron también las nueve pruebas de Python.
- Una ejecución anterior de la suite completa registró 5.550 casos, siete omitidos y dos fallos en el editor de curvas. Ambos fallos de interfaz se reprodujeron también al ejecutar repetidamente las pruebas equivalentes de upstream en esta Mac. Afectan al arrastre rápido y al cambio de tamaño de la gráfica. La suite completa no se repitió tras corregir Eco.
- Falta imprimir las probetas, comprobar capas dispersas, medir retirada y calidad, y repetir en otras plataformas. [Protocolo físico y análisis geométrico](SOPORTES.md).
