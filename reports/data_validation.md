# Informe de validación de datos — US Accidents

Generado por `src/validate_data.py`. Etapa exclusivamente de inspección: no se ha modificado el dataset, no se han eliminado registros ni imputado valores.

## 1. Resumen general del dataset

- **Total de registros:** 7 728 394
- **Total de columnas:** 46
- **Archivos Parquet:** 7

| Columna | Tipo |
| --- | --- |
| ID | VARCHAR |
| Source | VARCHAR |
| Severity | BIGINT |
| Start_Time | VARCHAR |
| End_Time | VARCHAR |
| Start_Lat | DOUBLE |
| Start_Lng | DOUBLE |
| End_Lat | DOUBLE |
| End_Lng | DOUBLE |
| Distance(mi) | DOUBLE |
| Description | VARCHAR |
| Street | VARCHAR |
| City | VARCHAR |
| County | VARCHAR |
| State | VARCHAR |
| Zipcode | VARCHAR |
| Country | VARCHAR |
| Timezone | VARCHAR |
| Airport_Code | VARCHAR |
| Weather_Timestamp | VARCHAR |
| Temperature(F) | DOUBLE |
| Wind_Chill(F) | DOUBLE |
| Humidity(%) | DOUBLE |
| Pressure(in) | DOUBLE |
| Visibility(mi) | DOUBLE |
| Wind_Direction | VARCHAR |
| Wind_Speed(mph) | DOUBLE |
| Precipitation(in) | DOUBLE |
| Weather_Condition | VARCHAR |
| Amenity | BOOLEAN |
| Bump | BOOLEAN |
| Crossing | BOOLEAN |
| Give_Way | BOOLEAN |
| Junction | BOOLEAN |
| No_Exit | BOOLEAN |
| Railway | BOOLEAN |
| Roundabout | BOOLEAN |
| Station | BOOLEAN |
| Stop | BOOLEAN |
| Traffic_Calming | BOOLEAN |
| Traffic_Signal | BOOLEAN |
| Turning_Loop | BOOLEAN |
| Sunrise_Sunset | VARCHAR |
| Civil_Twilight | VARCHAR |
| Nautical_Twilight | VARCHAR |
| Astronomical_Twilight | VARCHAR |

## 2. Integridad del esquema

- Todos los archivos Parquet tienen el mismo esquema.
- Todas las columnas esperadas están presentes.

| Archivo | Registros | Columnas |
| --- | --- | --- |
| train-00000-of-00007-218a12ee754b447b.parquet | 1 104 057 | 46 |
| train-00001-of-00007-c9307316fb007039.parquet | 1 104 057 | 46 |
| train-00002-of-00007-e9596bbfcd1247b8.parquet | 1 104 056 | 46 |
| train-00003-of-00007-6be33e1e6d439505.parquet | 1 104 056 | 46 |
| train-00004-of-00007-e1474292f5ac4b40.parquet | 1 104 056 | 46 |
| train-00005-of-00007-4ec6165b5e9ab868.parquet | 1 104 056 | 46 |
| train-00006-of-00007-aeb2c50f3a4afb79.parquet | 1 104 056 | 46 |

## 3. Validación del target (Severity)

- **Nulos en Severity:** 0 (0.00%)

No se han detectado valores fuera de {1, 2, 3, 4}.

| Severity | Registros | % sobre total | ¿Valor válido? |
| --- | --- | --- | --- |
| 1 | 67 366 | 0.87% | Sí |
| 2 | 6 156 981 | 79.67% | Sí |
| 3 | 1 299 337 | 16.81% | Sí |
| 4 | 204 710 | 2.65% | Sí |

## 4. Duplicados

| Comprobación | Registros | % sobre total |
| --- | --- | --- |
| IDs nulos | 0 | 0.00% |
| IDs distintos | 7 728 394 | 100.00% |
| Registros con ID duplicado (exceso) | 0 | 0.00% |
| Filas completamente duplicadas | 0 | 0.00% |

No se elimina ningún duplicado en esta etapa; quedan documentados para la fase de limpieza.

## 5. Valores nulos

Resumen ordenado de mayor a menor porcentaje de nulos:

Columnas sin ningún valor nulo: ID, Source, Severity, Start_Time, End_Time, Start_Lat, Start_Lng, Distance(mi), County, State, Country, Amenity, Bump, Crossing, Give_Way, Junction, No_Exit, Railway, Roundabout, Station, Stop, Traffic_Calming, Traffic_Signal, Turning_Loop.

| Columna | Nulos | % nulos |
| --- | --- | --- |
| End_Lat | 3 402 762 | 44.03% |
| End_Lng | 3 402 762 | 44.03% |
| Precipitation(in) | 2 203 586 | 28.51% |
| Wind_Chill(F) | 1 999 019 | 25.87% |
| Wind_Speed(mph) | 571 233 | 7.39% |
| Visibility(mi) | 177 098 | 2.29% |
| Wind_Direction | 175 206 | 2.27% |
| Humidity(%) | 174 144 | 2.25% |
| Weather_Condition | 173 459 | 2.24% |
| Temperature(F) | 163 853 | 2.12% |
| Pressure(in) | 140 679 | 1.82% |
| Weather_Timestamp | 120 228 | 1.56% |
| Sunrise_Sunset | 23 246 | 0.30% |
| Civil_Twilight | 23 246 | 0.30% |
| Nautical_Twilight | 23 246 | 0.30% |
| Astronomical_Twilight | 23 246 | 0.30% |
| Airport_Code | 22 635 | 0.29% |
| Street | 10 869 | 0.14% |
| Timezone | 7 808 | 0.10% |
| Zipcode | 1 915 | 0.02% |
| City | 253 | 0.00% |
| Description | 5 | 0.00% |
| ID | 0 | 0.00% |
| Source | 0 | 0.00% |
| Severity | 0 | 0.00% |
| Start_Time | 0 | 0.00% |
| End_Time | 0 | 0.00% |
| Start_Lat | 0 | 0.00% |
| Start_Lng | 0 | 0.00% |
| Distance(mi) | 0 | 0.00% |
| County | 0 | 0.00% |
| State | 0 | 0.00% |
| Country | 0 | 0.00% |
| Amenity | 0 | 0.00% |
| Bump | 0 | 0.00% |
| Crossing | 0 | 0.00% |
| Give_Way | 0 | 0.00% |
| Junction | 0 | 0.00% |
| No_Exit | 0 | 0.00% |
| Railway | 0 | 0.00% |
| Roundabout | 0 | 0.00% |
| Station | 0 | 0.00% |
| Stop | 0 | 0.00% |
| Traffic_Calming | 0 | 0.00% |
| Traffic_Signal | 0 | 0.00% |
| Turning_Loop | 0 | 0.00% |

## 6. Estadísticas numéricas

La última columna de sospechosos cuenta valores fuera del rango razonable indicado a la derecha; solo se marcan, no se corrigen.

| Columna | Mínimo | Media | Mediana | Desv. típica | P25 | P75 | P95 | Máximo | Sospechosos | Rango razonable |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Temperature(F) | -89.00 | 61.66 | 63.85 | 19.01 | 49.19 | 76.07 | 88.73 | 207.00 | 32 | [-80.0, 140.0] |
| Wind_Chill(F) | -89.00 | 58.25 | 62.06 | 22.39 | 42.67 | 75.13 | 88.29 | 207.00 | 17 861 | [-120.0, 100.0] |
| Humidity(%) | 1.00 | 64.83 | 67.03 | 22.82 | 48.20 | 84.04 | 96.76 | 100.00 | 0 | [0.0, 100.0] |
| Pressure(in) | 0.00 | 29.54 | 29.86 | 1.01 | 29.37 | 30.03 | 30.26 | 58.63 | 97 294 | [25.0, 35.0] |
| Visibility(mi) | 0.00 | 9.09 | 10.00 | 2.69 | 10.00 | 10.00 | 10.00 | 140.00 | 15 | [0.0, 100.0] |
| Wind_Speed(mph) | 0.00 | 7.69 | 7.00 | 5.42 | 4.56 | 10.28 | 16.95 | 1 087.00 | 21 | [0.0, 250.0] |
| Precipitation(in) | 0.00 | 0.01 | 0.00 | 0.11 | 0.00 | 0.00 | 0.03 | 36.47 | 0 | [0.0, 50.0] |
| Distance(mi) | 0.00 | 0.56 | 0.03 | 1.78 | 0.00 | 0.46 | 2.69 | 441.75 | 0 | [0.0, None] |
| Start_Lat | 24.55 | 36.20 | 35.83 | 5.08 | 33.35 | 40.09 | 44.74 | 49.00 | 0 | [-90.0, 90.0] |
| Start_Lng | -124.62 | -94.70 | -87.72 | 17.39 | -117.20 | -80.38 | -73.97 | -67.11 | 0 | [-180.0, 180.0] |
| End_Lat | 24.57 | 36.26 | 36.28 | 5.27 | 33.44 | 40.20 | 45.00 | 49.08 | 0 | [-90.0, 90.0] |
| End_Lng | -124.55 | -95.73 | -88.39 | 18.11 | -117.73 | -80.25 | -74.03 | -67.11 | 0 | [-180.0, 180.0] |

## 7. Consistencia temporal

| Comprobación | Registros / valor | % sobre total |
| --- | --- | --- |
| Start_Time nulos | 0 | 0.00% |
| Start_Time no interpretables como fecha | 0 | 0.00% |
| End_Time nulos | 0 | 0.00% |
| End_Time no interpretables como fecha | 0 | 0.00% |
| End_Time < Start_Time | 0 | 0.00% |
| Fecha mínima de inicio | 2016-01-14 20:18:33 |  |
| Fecha máxima de inicio | 2023-03-31 23:30:00 |  |
| Fecha mínima de fin | 2016-02-08 06:37:08 |  |
| Fecha máxima de fin | 2023-03-31 23:59:00 |  |

## 8. Cardinalidad categórica


### City

- **Categorías únicas:** 13 678 ⚠️ alta cardinalidad


Categorías más frecuentes:

| Valor | Registros | % sobre total |
| --- | --- | --- |
| Miami | 186 917 | 2.42% |
| Houston | 169 609 | 2.19% |
| Los Angeles | 156 491 | 2.02% |
| Charlotte | 138 652 | 1.79% |
| Dallas | 130 939 | 1.69% |
| Orlando | 109 733 | 1.42% |
| Austin | 97 359 | 1.26% |
| Raleigh | 86 079 | 1.11% |
| Nashville | 72 930 | 0.94% |
| Baton Rouge | 71 588 | 0.93% |


### Street

- **Categorías únicas:** 336 306 ⚠️ alta cardinalidad


Categorías más frecuentes:

| Valor | Registros | % sobre total |
| --- | --- | --- |
| I-95 N | 78 430 | 1.01% |
| I-95 S | 74 528 | 0.96% |
| I-5 N | 71 968 | 0.93% |
| I-10 E | 55 572 | 0.72% |
| I-10 W | 53 725 | 0.70% |
| I-5 S | 51 781 | 0.67% |
| I-80 W | 39 662 | 0.51% |
| I-80 E | 36 113 | 0.47% |
| I-405 N | 32 364 | 0.42% |
| I-75 N | 28 166 | 0.36% |


### State

- **Categorías únicas:** 49


Categorías más frecuentes:

| Valor | Registros | % sobre total |
| --- | --- | --- |
| CA | 1 741 433 | 22.53% |
| FL | 880 192 | 11.39% |
| TX | 582 837 | 7.54% |
| SC | 382 557 | 4.95% |
| NY | 347 960 | 4.50% |
| NC | 338 199 | 4.38% |
| VA | 303 301 | 3.92% |
| PA | 296 620 | 3.84% |
| MN | 192 084 | 2.49% |
| OR | 179 660 | 2.32% |


### Source

- **Categorías únicas:** 3


Categorías más frecuentes:

| Valor | Registros | % sobre total |
| --- | --- | --- |
| Source1 | 4 325 632 | 55.97% |
| Source2 | 3 305 373 | 42.77% |
| Source3 | 97 389 | 1.26% |


### Weather_Condition

- **Categorías únicas:** 144


Categorías más frecuentes:

| Valor | Registros | % sobre total |
| --- | --- | --- |
| Fair | 2 560 802 | 33.13% |
| Mostly Cloudy | 1 016 195 | 13.15% |
| Cloudy | 817 082 | 10.57% |
| Clear | 808 743 | 10.46% |
| Partly Cloudy | 698 972 | 9.04% |
| Overcast | 382 866 | 4.95% |
| Light Rain | 352 957 | 4.57% |
| Scattered Clouds | 204 829 | 2.65% |
| — | 173 459 | 2.24% |
| Light Snow | 128 680 | 1.67% |


### Wind_Direction

- **Categorías únicas:** 24


Categorías más frecuentes:

| Valor | Registros | % sobre total |
| --- | --- | --- |
| CALM | 961 624 | 12.44% |
| S | 419 989 | 5.43% |
| SSW | 384 840 | 4.98% |
| W | 383 913 | 4.97% |
| WNW | 378 781 | 4.90% |
| NW | 369 352 | 4.78% |
| Calm | 368 557 | 4.77% |
| SW | 364 470 | 4.72% |
| WSW | 353 806 | 4.58% |
| SSE | 349 110 | 4.52% |


### Airport_Code

- **Categorías únicas:** 2 045 ⚠️ alta cardinalidad


Categorías más frecuentes:

| Valor | Registros | % sobre total |
| --- | --- | --- |
| KCQT | 118 332 | 1.53% |
| KRDU | 107 267 | 1.39% |
| KMCJ | 101 786 | 1.32% |
| KBNA | 98 926 | 1.28% |
| KCLT | 97 273 | 1.26% |
| KORL | 82 480 | 1.07% |
| KMIA | 81 358 | 1.05% |
| KBTR | 78 304 | 1.01% |
| KOPF | 70 665 | 0.91% |
| KDAL | 69 353 | 0.90% |


### Zipcode

- **Categorías únicas:** 825 094 ⚠️ alta cardinalidad


Categorías más frecuentes:

| Valor | Registros | % sobre total |
| --- | --- | --- |
| 91761 | 11 247 | 0.15% |
| 91706 | 10 022 | 0.13% |
| 92407 | 8 922 | 0.12% |
| 92507 | 8 850 | 0.11% |
| 33186 | 8 375 | 0.11% |
| 32819 | 7 461 | 0.10% |
| 91765 | 7 377 | 0.10% |
| 33169 | 7 106 | 0.09% |
| 90023 | 7 066 | 0.09% |
| 92324 | 7 010 | 0.09% |


## 9. Variables constantes

Columnas sin variabilidad (candidatas a exclusión posterior):

| Columna | Valor único |
| --- | --- |
| Country | US |
| Turning_Loop | False |

## 10. Validación geográfica

| Columna | Rango válido | Nulos | Inválidas | Válidas |
| --- | --- | --- | --- | --- |
| Start_Lat | [-90.0, 90.0] | 0 | 0 | 7 728 394 |
| End_Lat | [-90.0, 90.0] | 3 402 762 | 0 | 4 325 632 |
| Start_Lng | [-180.0, 180.0] | 0 | 0 | 7 728 394 |
| End_Lng | [-180.0, 180.0] | 3 402 762 | 0 | 4 325 632 |

## 11. Problemas encontrados y decisiones pendientes

| Variable afectada | Registros afectados | % sobre el dataset | Descripción del problema | Posible acción en etapa posterior |
| --- | --- | --- | --- | --- |
| End_Lat | 3 402 762 | 44.03% | Valores nulos (detectada proporción): 3 402 762 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| End_Lng | 3 402 762 | 44.03% | Valores nulos (detectada proporción): 3 402 762 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Precipitation(in) | 2 203 586 | 28.51% | Valores nulos (detectada proporción): 2 203 586 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Wind_Chill(F) | 1 999 019 | 25.87% | Valores nulos (detectada proporción): 1 999 019 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Wind_Speed(mph) | 571 233 | 7.39% | Valores nulos (detectada proporción): 571 233 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Visibility(mi) | 177 098 | 2.29% | Valores nulos (detectada proporción): 177 098 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Wind_Direction | 175 206 | 2.27% | Valores nulos (detectada proporción): 175 206 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Humidity(%) | 174 144 | 2.25% | Valores nulos (detectada proporción): 174 144 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Weather_Condition | 173 459 | 2.24% | Valores nulos (detectada proporción): 173 459 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Temperature(F) | 163 853 | 2.12% | Valores nulos (detectada proporción): 163 853 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Pressure(in) | 140 679 | 1.82% | Valores nulos (detectada proporción): 140 679 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Weather_Timestamp | 120 228 | 1.56% | Valores nulos (detectada proporción): 120 228 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Sunrise_Sunset | 23 246 | 0.30% | Valores nulos (detectada proporción): 23 246 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Civil_Twilight | 23 246 | 0.30% | Valores nulos (detectada proporción): 23 246 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Nautical_Twilight | 23 246 | 0.30% | Valores nulos (detectada proporción): 23 246 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Astronomical_Twilight | 23 246 | 0.30% | Valores nulos (detectada proporción): 23 246 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Airport_Code | 22 635 | 0.29% | Valores nulos (detectada proporción): 22 635 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Street | 10 869 | 0.14% | Valores nulos (detectada proporción): 10 869 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Timezone | 7 808 | 0.10% | Valores nulos (detectada proporción): 7 808 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Zipcode | 1 915 | 0.02% | Valores nulos (detectada proporción): 1 915 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| City | 253 | 0.00% | Valores nulos (detectada proporción): 253 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Description | 5 | 0.00% | Valores nulos (detectada proporción): 5 registros. | Valorar imputación, creación de indicador de ausencia o descarte de la variable. |
| Temperature(F) | 32 | 0.00% | Valores fuera del rango razonable [-80.0, 140.0]. | Inspeccionar casos extremos; decidir winsorización, corrección o exclusión en limpieza. |
| Wind_Chill(F) | 17 861 | 0.23% | Valores fuera del rango razonable [-120.0, 100.0]. | Inspeccionar casos extremos; decidir winsorización, corrección o exclusión en limpieza. |
| Pressure(in) | 97 294 | 1.26% | Valores fuera del rango razonable [25.0, 35.0]. | Inspeccionar casos extremos; decidir winsorización, corrección o exclusión en limpieza. |
| Visibility(mi) | 15 | 0.00% | Valores fuera del rango razonable [0.0, 100.0]. | Inspeccionar casos extremos; decidir winsorización, corrección o exclusión en limpieza. |
| Wind_Speed(mph) | 21 | 0.00% | Valores fuera del rango razonable [0.0, 250.0]. | Inspeccionar casos extremos; decidir winsorización, corrección o exclusión en limpieza. |
| City | — | — | Alta cardinalidad: 13 678 categorías únicas. | Valorar agrupación de categorías raras o encoding adecuado en preprocesamiento. |
| Street | — | — | Alta cardinalidad: 336 306 categorías únicas. | Valorar agrupación de categorías raras o encoding adecuado en preprocesamiento. |
| Airport_Code | — | — | Alta cardinalidad: 2 045 categorías únicas. | Valorar agrupación de categorías raras o encoding adecuado en preprocesamiento. |
| Zipcode | — | — | Alta cardinalidad: 825 094 categorías únicas. | Valorar agrupación de categorías raras o encoding adecuado en preprocesamiento. |
| Country | 7 728 394 | 100.00% | Variable constante (único valor: 'US'). | Candidata a exclusión en la selección de variables (no aporta información). |
| Turning_Loop | 7 728 394 | 100.00% | Variable constante (único valor: False). | Candidata a exclusión en la selección de variables (no aporta información). |
| End_Lat | 3 402 762 | 44.03% | Coordenadas nulas. | Decidir imputación (p. ej. por ciudad/estado) o exclusión en limpieza. |
| End_Lng | 3 402 762 | 44.03% | Coordenadas nulas. | Decidir imputación (p. ej. por ciudad/estado) o exclusión en limpieza. |
