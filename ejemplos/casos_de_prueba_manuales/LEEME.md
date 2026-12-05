# Casos de prueba manuales

Proyectos para comprobar a mano en la pantalla de resultados (paso 4) o con
`python -m chplanner <fichero>`, que el motor de reglas respeta todos los
límites y que informa de los errores, se crea el listado de materiales y el
documento de conexionado (paso 5, `--listado` o `--conexionado`) y todo coincide con
la configuración calculada.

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
| 15_rc_longitud_agregada | 5 plantas con un cuadro a 100 m cada una y una luz en cada cuadro (1 módulo por planta), cable 12AWG, sin luces en el cuadro principal | Un solo bridge (B01) en el cuadro principal. Subred 1: los módulos de las plantas 1 a 4, con 400 m de longitud agregada (un cable de 100 m por planta). Subred 2: el módulo de la planta 5, porque en la subred 1 llegaría a 500 m (máximo 457 m, RC-04) |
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
| 0 | Configuración válida (puede tener avisos) | 01–06, 10–17, 21-24, 26-28, 31 |
| 1 | Configuración no válida | 07, 08, 09, 18, 19, 25, 29, 30 |
| 2 | No se puede calcular | 20 |


## Iluminación regulable (incremento 3)

Las luces regulables van a módulos DIN-1DIMU4 de 4 canales: cada canal admite
de 50 W a 1150 W en LED y de 15 W a 1150 W en incandescente, y el módulo, 2300 W
en total. Consumen 0,6 W en la red Cresnet. Dentro de cada cuadro, las cargas
se colocan de mayor a menor potencia (primer ajuste decreciente).

| Caso | Contenido | Resultado esperado |
|---|---|---|
| 27_regulables_vivienda | 3 estancias en dos cuadros: 7 luces regulables, 5 on/off y 3 motores | Válida · MC4-R · 3 DIN-1DIMU4, 2 DIN-8SW8-I y 2 DIN-2MC2 · en el cuadro principal, las regulables del salón y del comedor van ordenadas por potencia: 300, 200, 150 y 100 W en el primer módulo y 60 W en el segundo |
| 28_rd_regulables_primer_ajuste_decreciente | 6 regulables de 250, 600, 900, 750, 900 y 1150 W | 2 DIN-1DIMU4: 1150 + 900 + 250 = 2300 W y 900 + 750 + 600 = 2250 W. Con el orden de entrada habrían hecho falta 3 |
| 29_rd05_regulable_por_debajo_del_minimo | Una LED regulable de 100 W y otra de 40 W | **Error RD-05**: 40 W no llega a los 50 W mínimos por canal · la de 100 W sí se asigna |
| 30_rd04_regulable_por_encima_del_maximo | Una regulable de 1150 W y otra de 1200 W | **Error RD-04**: 1200 W supera los 1150 W por canal · la de 1150 W, justo en el límite, sí se asigna |
| 31_rc01_regulables_20_dispositivos | 84 LED regulables de 60 W = 21 módulos | Subred 1 con 20 módulos (12 W): el límite es el número de dispositivos (RC-01), no el consumo · el módulo 21 va a la subred 2 |


## Motores (incremento 4)

Los motores de 230 V (persianas y estores) no llevan potencia y van a módulos
DIN-2MC2 de 2 canales que consumen 3 W en la red Cresnet. En el procesador
cuentan como «persianas y cortinas»: 50 como máximo en el MC4-R y el
DIN-AP4-R, y 100 en el CP4-R.

| Caso | Contenido | Resultado esperado |
|---|---|---|
| 22_motores_vivienda | 4 estancias en dos cuadros: 11 luces, 7 persianas y 1 estor | Válida · MC4-R · 2 DIN-8SW8-I y 4 DIN-2MC2 (2 en cada cuadro) · persianas y cortinas 8 / 50 · en el paso 4 y en el conexionado, los motores aparecen sin potencia («—») |
| 23_rs_mc4r_50_motores | 50 persianas | MC4-R al límite de persianas y cortinas (50 / 50) · 25 DIN-2MC2 |
| 24_rs_cp4r_51_motores | 51 persianas | CP4-R (51 / 100): el DIN-AP4-R también admite solo 50 |
| 25_rs03_101_motores | 101 persianas | **Error RS-03**: persianas y cortinas 101 (máximo 100) · no se generan los documentos |
| 26_rc_motores_dos_subredes | 4 luces y 37 persianas | 1 DIN-8SW8-I y 19 DIN-2MC2 · subred 1: 17 módulos, 53,4 W de 54 W · subred 2: los otros 3 · 2 fuentes |


## Listado de materiales (incremento 5)

Con `python -m chplanner <fichero> --listado`, o con el botón «Generar listado»
del paso 5, se genera el PDF en la carpeta `documentacion` del proyecto. En
cada PDF se comprueba que:

- las unidades del resumen coinciden con la tabla «Equipos» del paso 4;
- en el detalle por cuadro, cada equipo está en su cuadro y la suma de todos
  los cuadros da las unidades del resumen;
- el procesador, los bridges y las fuentes del cuadro principal salen en el
  cuadro principal, y los bridges remotos en su cuadro (caso 14).

| Caso | Resultado esperado |
|---|---|
| 01–06, 10–17, 22-24, 26-28, 31 | Se genera el PDF, de una página |
| 07, 08, 09, 18, 19, 25, 29, 30 | **No se genera**: «La configuración no es válida: corrige los errores antes de generar el listado.» · código de salida 1 |
| 20 | No se calcula, así que tampoco se genera el listado · código de salida 2 |
| 15 | Detalle con 6 cuadros: el principal (procesador, bridge y fuente) y las 5 plantas con un módulo cada una |
| 21_listado_caracteres_y_saltos | Nombres con `&`, `<` y `>` (proyecto, estancia y cuadros) y 13 cuadros: los nombres salen tal cual, sin errores, y el detalle pasa a una segunda página sin separar ningún cuadro de su tabla · 32 equipos |

Si el PDF está abierto en el visor y se vuelve a generar, se avisa con «No se
puede escribir …: ciérralo si está abierto en otro programa.» y la aplicación
sigue funcionando.


## Documento de conexionado (incremento 6)

Con `python -m chplanner <fichero> --conexionado`, o con el botón «Generar PDF»
del documento de conexionado en el paso 5, se genera el PDF en la carpeta
`documentacion` del proyecto. En cada PDF se comprueba que:

- en la red Cresnet, cada subred muestra los cuadros a los que llega, con sus
  módulos, y los mismos datos que la pantalla de resultados: fuente, consumo,
  dispositivo más alejado frente a la distancia máxima permitida y longitud
  agregada frente a 457 m.
- en el conexionado por cuadro, cada carga del proyecto aparece una sola vez,
  en el módulo y el canal que muestra el paso 4, y los canales sin carga
  aparecen como libres.
- en el índice, cada carga aparece una vez, en su estancia, con el mismo
  cuadro, módulo y canal que en el conexionado por cuadro.

| Caso | Resultado esperado |
|---|---|
| 01–06, 10–17, 21-24, 26-28, 31 | Se genera el PDF. Los casos grandes ocupan varias páginas (el 06, unas 33) y la cabecera de las tablas largas se repite en cada página |
| 07, 08, 09, 18, 19, 25, 29, 30 | **No se genera**: «La configuración no es válida: corrige los errores antes de generar el conexionado.» · código de salida 1 |
| 20 | No se calcula · código de salida 2 |
| 14 | Dos bridges: B01 en el cuadro principal y B02 en la casa de invitados, cada uno con su fuente |
| 15 | Una subred con los módulos de 4 plantas (400 m de cable) y otra con la planta 5 |
| 21 | Los nombres con `&`, `<` y `>` salen tal cual en las tres secciones |

Los dos documentos se pueden generar a la vez con `--listado --conexionado`.
