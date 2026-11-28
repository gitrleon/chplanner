# Casos de prueba manuales

Proyectos para comprobar a mano, en la pantalla de resultados (paso 4) o con
`python -m chplanner <fichero>`, que el motor de reglas respeta todos los
límites y que informa de los errores. Complementan las pruebas automáticas de
`tests/`.

Cada proyecto está en su propia carpeta, como los guarda la aplicación. Para
abrirlos desde la aplicación, copia las carpetas a `CHPlanner/proyectos` o
escribe la ruta completa del fichero en el paso 1.

Salvo que se indique otra cosa, todos usan cable 18AWG y luces LED de 20 W en
el cuadro principal. Cada módulo DIN-8SW8-I tiene 8 canales y consume 5,4 W en
la red Cresnet.

## Referencia (configuraciones válidas)

| Caso | Contenido | Resultado esperado |
|---|---|---|
| 01_vivienda_basica | 4 estancias, 10 luces (2 incandescentes de 60 W) | Válida · MC4-R · 1 bridge · 2 módulos |
| 02_cuadro_secundario | 10 luces + 2 en un garaje a 35 m | Válida · 3 módulos en la subred 1 de B01 · dispositivo más alejado a 35 m de 125,4 m (16,2 W) |

## Procesador (reglas RS)

| Caso | Contenido | Resultado esperado |
|---|---|---|
| 03_rs_mc4r_200_cargas | 200 luces | MC4-R al límite de cargas de iluminación (200 / 200) |
| 04_rs_dinap4r_201_cargas | 201 luces | DIN-AP4-R (201 / 300) |
| 05_rs_cp4r_301_cargas | 301 luces | CP4-R (301 / 500) |
| 06_rs_cp4r_500_cargas | 500 luces | CP4-R al límite (500 / 500) · 4 bridges |
| 07_rs03_501_cargas | 501 luces | **Error RS-03**: cargas de iluminación 501 (máximo 500) |
| 08_rs03_101_estancias | 101 estancias con una luz cada una | **Error RS-03**: estancias 101 (máximo 100) |
| 09_rs03_15_bridges | 15 edificios a 400 m con una luz cada uno | **Error RS-03**: bridges cableados 15 (máximo 14). A 400 m el cable no llega desde el cuadro principal (máximo 376,3 m), así que cada edificio lleva su bridge (RC-07) |

## Red Cresnet (reglas RC)

| Caso | Contenido | Resultado esperado |
|---|---|---|
| 10_rc_subred_llena_10_modulos | 80 luces = 10 módulos | Subred 1 llena: 54 W de 54 W · 1 fuente |
| 11_rc_segunda_subred_11_modulos | 81 luces = 11 módulos | El módulo 11 pasa a la subred 2 · 2 fuentes |
| 12_rc_segundo_bridge_21_modulos | 161 luces = 21 módulos | Las dos subredes de B01 llenas · el módulo 21 va a B02 |
| 13_rc05_aviso_longitud | 72 luces + 8 en un anexo a 31 m | **Aviso RC-05**: 31 m de 37,6 m (82 %) |
| 14_rc07_bridge_remoto | 8 luces + 4 en una casa a 400 m | Bridge remoto B02 en la casa (RC-07): desde el cuadro principal el cable no llega |
| 15_rc_longitud_agregada | 5 cuadros a 100 m, una luz en cada uno, cable 12AWG, sin luces en el cuadro principal | Un solo bridge en el cuadro principal: 4 cuadros en la subred 1 (400 m) y el quinto en la subred 2, porque superaría los 457 m (RC-04) |
| 16_rc_cable_12awg | Igual que el 13, con cable 12AWG | Válida **sin aviso**: 31 m de 141,1 m. Compárese con el 13 |

## Cargas (reglas RD)

| Caso | Contenido | Resultado esperado |
|---|---|---|
| 17_rd_carga_al_limite_2300w | 2 cargas incandescentes de 2300 W | Válida: justo en el límite del canal del DIN-8SW8-I |
| 18_rd_carga_excesiva_2400w | 3 luces + 1 incandescente de 2400 W | **Error RD-04** · la carga no aparece en los módulos · el procesador indica que incluye 1 carga sin asignar |
| 19_varios_errores_a_la_vez | 3 cargas de más de 2300 W + 501 luces | **3 errores RD-04 y 1 RS-03**: se informa de todos a la vez |

## Datos que no permiten calcular

| Caso | Contenido | Resultado esperado |
|---|---|---|
| 20_sin_cargas | Una estancia sin cargas | No se calcula: «El proyecto no tiene cargas. Añade al menos una carga en el paso 3.» · con la línea de órdenes, código de salida 2 |

## Códigos de salida de la línea de órdenes

| Código | Significado | Casos |
|---|---|---|
| 0 | Configuración válida (puede tener avisos) | 01–06, 10–17 |
| 1 | Configuración no válida | 07, 08, 09, 18, 19 |
| 2 | No se puede calcular | 20 |
