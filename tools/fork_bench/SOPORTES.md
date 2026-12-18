# Soportes que se puedan retirar con menos material

La primera decisión es **cómo sacar el soporte**. Una columna que ahorra material y queda encerrada en una cavidad se descarta. La segunda es cuánto cuesta imprimirlo manteniendo el acabado de la cara inferior.

## Referencia con OrcaSlicer 2.5.3

El [informe del laminador](results/supports-2.5.3.json) corresponde a una T de 40 × 20 × 32 mm, con dos alas de 15 mm y 28 mm de altura libre, capas de 0,2 mm y filamento genérico. La [herramienta](README.md) verifica ajustes en el G-code y suma soporte e interfaz. Dos barridos de siete estilos produjeron el mismo informe. Los tiempos son de impresión estimada.

| Estilo | Soporte (g) | Volumen frente a Grid | Total de placa (g) | Minutos |
|---|---:|---:|---:|---:|
| Grid | 4,1572 | base | 9,4296 | 69,83 |
| Snug | 3,8188 | −8,14 % | 9,0905 | 67,41 |
| Árbol predeterminado y Organic | 2,1745 | −47,69 % | 7,4417 | 66,14 |
| Slim y Strong | 9,0658 | +118,07 % | 14,3408 | 115,05 |
| Hybrid | 3,9639 | −4,65 % | 9,2359 | 68,64 |

Organic ahorró un 21,08 % de la masa **total** frente a Grid. Comprueba los hashes antes de contar variantes independientes. El modo predeterminado de árbol selecciona Organic aquí y Slim y Strong dieron el mismo resultado en esta pieza. El tamaño de la muestra impide generalizar. Faltan tiempo de retirada, fuerza, marcas, fallos y masa real.

## Tres mecanismos distintos

1. **Ventanas y arcos**. Sustituir paneles macizos por montantes unidos con un dintel corto o dos diagonales. El dintel necesita un puente calibrado. Un arco apuntado de 45° reparte la transición entre capas pero pierde parte del ahorro. Las ventanas dan acceso a unas pinzas.
2. **Paneles plegados**. Una sección en zigzag mejora el segundo momento de área en el eje débil si el panel conserva su forma. Con un pliegue triangular centrado de amplitud pico a pico a, el término geométrico adicional por unidad de área es aproximadamente a²/12. Validar pandeo local, adhesión y anisotropía antes de aumentar la separación. Con la misma cantidad de paneles el pliegue consume más.
3. **Pestañas de separación y tiras extraíbles**. Dividir la interfaz por líneas de desgarro accesibles y unirla al cuerpo con tramos intermitentes. Despegar sucesivamente reduce la longitud que debe romperse a la vez. Separar la interfaz del soporte puede dejar una película sobre la pieza. Medir ambos pasos, residuos y marcas. No asumir proporcionalidad entre área y fuerza.

También se evaluarán andamios con puentes entre pilares compartidos, inspirados en [Dumas, Hergel y Lefebvre, 2014](https://doi.org/10.1145/2601097.2601153). El modelo de paneles no simula estos andamios.

## Cálculo reproducible por ala

Ejecutar desde la raíz con Python 3.11 o superior.

```sh
python3 tools/fork_bench/support_geometry.py
python3 -m unittest discover -s tools/fork_bench
```

Se modelan cinco paneles de 20 mm de fondo, separados 3 mm, con dos ventanas cada uno. Altura útil H = 28 − 0,2 de separación − 0,4 de interfaz = 27,4 mm. Dos bandas de 1,2 mm unen los montantes. Cada ventana ocupa un periodo p = 10 mm. El ancho libre es b y la subida del arco r. En el caso rectangular r = 0. El área de panel por encima de la base es

```text
S = 20 H − 2 b (H − 2 × 1,2 − r/2)
A = h (w − h) + π h²/4
V = A [5 S/h + 2 × ceil(15/w) × 20]
```

A es la sección aproximada de una línea de ancho w = 0,45 y altura h = 0,2 mm. El último término representa dos capas densas de interfaz idénticas. Se omiten giros, anclajes, solapamientos, retracciones y redondeo a capas. La tensión media axial de los montantes respecto a un panel continuo con la misma carga aumenta en p/(p−b). Este cociente ignora la concentración local en esquinas, flexión y pandeo. No predice resistencia.

| Opción teórica | mm³ por ala | Ahorro frente a panel continuo | Tensión media en montantes |
|---|---:|---:|---:|
| Panel continuo | 1.226,12 | 0 % | 1× |
| Plegado de 1 mm | 1.248,21 | −1,80 % | 1× |
| Pestañas al 50 % en una capa | 1.222,05 | 0,33 % | 1× fuera de pestañas |
| Ventana de 4 mm | 819,04 | 33,20 % | 1,67× |
| Arco de 4 mm | 835,33 | 31,87 % | 1,67× |
| Ventana de 5 mm | 717,27 | 41,50 % | 2× |

El barrido usa 5 mm de puente y 4 mm de material remanente por periodo como hipótesis, pendientes de calibración. Comenzar por comparar ventana y arco de 4 mm. Duplicar el volumen para dos alas solo aproxima esta T. **La referencia de esta tabla es un panel idealizado**. Comparar esos porcentajes directamente con Grid u Organic sería incorrecto. La longitud de unión del cuello cae de 100 a 50 mm con las pestañas, mientras la tensión media local se duplica bajo igual carga.

## Incorporación al motor y pruebas físicas

- Identificar islas de interfaz en las capas de soporte y buscar direcciones de salida. Dilatar obstáculos por el espacio de la herramienta. Para cada pieza de soporte B y vector de retirada d, descartar el barrido B + [0,L]d si corta el modelo después de romper las uniones previstas. Incluir otros soportes y recalcular después de cada extracción. Una salida recta es una condición suficiente para esta estrategia, no cubre giros.
- Optimizar volumen, tiempo, fuerza máxima y marcas como objetivos separados. Rechazar candidatos sin anclaje, con luz excesiva, sin acceso, con trayectorias flotantes o con interferencias. Conservar el estilo seleccionado si no hay candidato válido. El generador debe ser opcional y funcionar con laminado plano.
- Implementar primero la sección de los paneles en las capas de cuerpo de soporte de libslic3r/Support. Mantener la interfaz y separación originales durante el primer experimento. Añadir pestañas en un segundo experimento para aislar el efecto de cada cambio. Verificar líneas reales tras la simplificación de trayectorias.
- Imprimir T, puente ancho, voladizo curvo, canal abierto y cavidad atrapada. Usar Grid, Snug y Organic como controles, misma máquina, orientación, filamento seco, perfil y separación. Alternar el orden y repetir al menos cinco veces por combinación. Para la cavidad atrapada comprobar el rechazo primero en simulación.
- Pesar residuos, cronometrar la retirada completa, medir fuerza máxima con dinamómetro a ángulo y velocidad fijos, fotografiar la cara inferior con escala y medir flecha y profundidad de marcas. Registrar fallos como fallos, sin excluirlos de la comparación. Promover únicamente diseños que mantengan acabado y tasa de éxito y reduzcan material o esfuerzo de retirada. Publicar dispersión y piezas fallidas.
