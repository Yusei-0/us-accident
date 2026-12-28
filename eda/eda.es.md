# Análisis exploratorio de datos (EDA) — US Accidents

## 1. Objetivo

Este documento resume la inspección exploratoria del conjunto de datos **US Accidents**, que se utilizará para desarrollar un modelo de clasificación capaz de predecir la severidad de los accidentes de tránsito (`Severity`) mediante un modelo Random Forest.

El objetivo de esta etapa es comprender la estructura, calidad y distribución de los datos, identificar problemas relevantes y establecer decisiones iniciales para el preprocesamiento y la ingeniería de características.

> Este EDA se limita a los análisis realizados hasta el momento. Las observaciones son conclusiones exploratorias, no reglas definitivas de limpieza ni evidencia de relaciones causales.

## 2. Descripción general del conjunto de datos

El conjunto contiene **7,728,394 registros** y **47 columnas**.

| Característica | Resultado |
|---|---:|
| Número de registros | 7,728,394 |
| Número de columnas | 47 |
| Fecha inicial de los accidentes | 2016-01-14 |
| Fecha final de los accidentes | 2023-03-31 |
| IDs duplicados | 0 |
| Fechas de inicio inválidas | 0 |
| Registros con fecha final anterior a la inicial | 0 |

Las columnas incluyen información sobre:

- **Identificación y origen:** `ID`, `Source`.
- **Variable objetivo:** `Severity`.
- **Tiempo:** `Start_Time`, `End_Time`, `Weather_Timestamp`.
- **Ubicación:** coordenadas, calle, ciudad, condado, estado y código postal.
- **Condiciones meteorológicas:** temperatura, sensación térmica, humedad, presión, visibilidad, viento y precipitación.
- **Infraestructura y condiciones de la vía:** señales de tráfico, cruces, estaciones, intersecciones y otros indicadores booleanos.
- **Condiciones de iluminación:** `Sunrise_Sunset` y las variables de twilight.

Los tipos de datos detectados son `VARCHAR`, `BIGINT`, `DOUBLE` y `BOOLEAN`. Las columnas de fecha aparecen almacenadas como texto (`VARCHAR`), por lo que será necesario convertirlas a un tipo temporal antes de extraer características.

## 3. Distribución de la variable objetivo

La variable objetivo es `Severity`, con cuatro clases.

| Severity | Registros | Porcentaje |
|---:|---:|---:|
| 1 | 67,366 | 0.87% |
| 2 | 6,156,981 | 79.67% |
| 3 | 1,299,337 | 16.81% |
| 4 | 204,710 | 2.65% |
| **Total** | **7,728,394** | **100%** |

La clase 2 concentra casi el 80% de los registros. Por tanto, existe un **desbalance importante entre clases**.

### Implicaciones para el modelado

La exactitud (*accuracy*) no será suficiente para evaluar el modelo. Un clasificador que predijera siempre la clase 2 alcanzaría aproximadamente un **79.67% de accuracy**, sin identificar correctamente las demás clases.

Para evaluar el modelo se dará prioridad a:

- **Macro F1:** permite observar el rendimiento medio entre clases sin que la clase mayoritaria domine el resultado.
- **Precisión y recall por clase:** permiten analizar los errores específicos de cada nivel de severidad.
- **Matriz de confusión:** muestra qué clases tiende a confundir el modelo.
- **Accuracy:** se conservará como métrica complementaria.

También se podrá experimentar con `class_weight="balanced"` en Random Forest, pero su efecto deberá comprobarse mediante evaluación y no asumirse de antemano.

## 4. Calidad de los datos

### 4.1 Valores duplicados

No se encontraron IDs duplicados: los **7,728,394 registros tienen identificadores únicos**.

Esto no demuestra que no existan accidentes repetidos representados por distintos IDs, pero sí confirma la unicidad de la columna `ID`.

### 4.2 Valores faltantes

Las columnas con mayor cantidad de valores faltantes son:

| Columna | Valores faltantes | Porcentaje |
|---|---:|---:|
| `End_Lng` | 3,402,762 | 44.03% |
| `End_Lat` | 3,402,762 | 44.03% |
| `Precipitation(in)` | 2,203,586 | 28.51% |
| `Wind_Chill(F)` | 1,999,019 | 25.87% |
| `Wind_Speed(mph)` | 571,233 | 7.39% |
| `Visibility(mi)` | 177,098 | 2.29% |
| `Wind_Direction` | 175,206 | 2.27% |
| `Humidity(%)` | 174,144 | 2.25% |
| `Weather_Condition` | 173,459 | 2.24% |
| `Temperature(F)` | 163,853 | 2.12% |
| `Pressure(in)` | 140,679 | 1.82% |
| `Weather_Timestamp` | 120,228 | 1.56% |

El resto de las columnas presenta porcentajes de valores faltantes inferiores al 0.31%, o no presenta valores faltantes.

Solo **3,554,549 registros (45.99%)** están completos. Los **4,173,845 registros restantes (54.01%)** tienen al menos un valor faltante.

### Decisiones iniciales

- No se eliminarán todas las filas incompletas: se perdería más de la mitad del conjunto.
- `End_Lat` y `End_Lng` requieren una decisión específica debido a su 44.03% de valores faltantes.
- `Precipitation(in)` y `Wind_Chill(F)` necesitarán una estrategia para tratar sus valores faltantes si se conservan.
- Las variables meteorológicas con porcentajes bajos de valores faltantes también deberán tratarse, pero no hay motivo para descartarlas automáticamente.
- La imputación, cuando corresponda, deberá ajustarse utilizando únicamente los datos de entrenamiento para evitar *data leakage*.

## 5. Cardinalidad de las variables

La cardinalidad permite identificar columnas con muchos valores distintos y decidir cómo representarlas.

### 5.1 Variables de cardinalidad alta

| Columna | Valores únicos |
|---|---:|
| `ID` | 7,728,394 |
| `End_Time` | 6,705,355 |
| `Start_Time` | 6,131,796 |
| `Description` | 3,761,578 |
| `Start_Lng` | 2,482,533 |
| `Start_Lat` | 2,428,358 |
| `End_Lng` | 1,605,789 |
| `End_Lat` | 1,568,172 |
| `Weather_Timestamp` | 941,331 |
| `Zipcode` | 825,094 |
| `Street` | 336,306 |
| `City` | 13,678 |
| `County` | 1,871 |
| `Airport_Code` | 2,045 |

Estas columnas no deben codificarse indiscriminadamente mediante One-Hot Encoding. En particular:

- `ID` es un identificador y no se utilizará como característica predictiva.
- `Description` es texto libre con millones de valores distintos; no se aplicará One-Hot Encoding directamente.
- `Zipcode` y `Street` presentan cardinalidad demasiado alta para una codificación One-Hot inicial.
- `City` también tiene una cardinalidad considerable; se dejará fuera del primer experimento o se evaluará una estrategia específica posteriormente.
- Las coordenadas geográficas se tratarán como variables numéricas, no como categorías.

### 5.2 Variables categóricas de cardinalidad moderada o baja

| Columna | Valores únicos |
|---|---:|
| `State` | 49 |
| `Timezone` | 4 |
| `Source` | 3 |
| `Wind_Direction` | 24 |
| `Weather_Condition` | 144 |
| `Sunrise_Sunset` | 2 |
| `Civil_Twilight` | 2 |
| `Nautical_Twilight` | 2 |
| `Astronomical_Twilight` | 2 |

`State` y `Source` son candidatas a codificación categórica. Las variables booleanas pueden conservarse como valores binarios. `Weather_Condition` y `Wind_Direction` requerirán una codificación categórica adecuada.

`Country` y `Turning_Loop` tienen un solo valor único en este conjunto de datos. Al no presentar variabilidad, no aportan información para distinguir registros y se excluirán del primer modelo.

## 6. Análisis de variables numéricas

Se calcularon mínimo, media, desviación estándar, cuartiles, percentil 95 y máximo para las principales variables numéricas.

| Variable | Mín. | Media | Mediana | Q75 | Q95 | Máx. |
|---|---:|---:|---:|---:|---:|---:|
| `Distance(mi)` | 0.00 | 0.56 | 0.03 | 0.46 | 2.68 | 441.75 |
| `Temperature(F)` | -89.00 | 61.66 | 63.83 | 76.10 | 88.74 | 207.00 |
| `Wind_Chill(F)` | -89.00 | 58.25 | 62.11 | 75.29 | 88.43 | 207.00 |
| `Humidity(%)` | 1.00 | 64.83 | 67.02 | 84.03 | 96.86 | 100.00 |
| `Pressure(in)` | 0.00 | 29.54 | 29.86 | 30.03 | 30.26 | 58.63 |
| `Visibility(mi)` | 0.00 | 9.09 | 10.00 | 10.00 | 10.00 | 140.00 |
| `Wind_Speed(mph)` | 0.00 | 7.69 | 7.00 | 10.29 | 16.94 | 1087.00 |
| `Precipitation(in)` | 0.00 | 0.01 | 0.00 | 0.00 | 0.03 | 36.47 |

### Observaciones

- `Distance(mi)` presenta una mediana de 0.03 millas y una media de 0.56. La diferencia, junto con el máximo de 441.75, indica una distribución muy asimétrica y valores extremos.
- `Temperature(F)` y `Wind_Chill(F)` alcanzan un máximo de 207 °F. Es un valor que debe investigarse antes de decidir si se trata de un error.
- `Pressure(in)` presenta un mínimo de 0 y un máximo de 58.63; ambos extremos merecen validación.
- `Visibility(mi)` tiene Q25, mediana, Q75 y Q95 iguales a 10. Esto muestra una concentración importante de observaciones en ese valor. El máximo de 140 requiere revisión.
- `Wind_Speed(mph)` alcanza 1087 mph, un valor extremo que probablemente necesite validación.
- `Precipitation(in)` tiene mediana y Q75 iguales a cero, mientras que su máximo es 36.47. La distribución está muy concentrada en cero y presenta valores extremos.

### Decisiones iniciales

Los valores extremos no se eliminarán automáticamente. Primero se deberá comprobar si son errores de registro, valores inválidos o eventos reales. Se establecerán reglas de validación para las variables físicas antes de aplicar cualquier corrección o filtrado.

Random Forest no requiere normalización de características como condición general, por lo que no se aplicará `StandardScaler` de forma automática.

## 7. Análisis temporal

### 7.1 Validación de fechas

`Start_Time` pudo convertirse correctamente a fecha y hora en los **7,728,394 registros**.

| Indicador | Resultado |
|---|---:|
| Registros totales | 7,728,394 |
| Fechas válidas | 7,728,394 |
| Fechas inválidas | 0 |
| Fecha más antigua | 2016-01-14 20:18:33 |
| Fecha más reciente | 2023-03-31 23:30:00 |
| Registros con `End_Time` anterior a `Start_Time` | 0 |

No se detectaron fechas inválidas ni inconsistencias en el orden temporal entre inicio y fin.

### 7.2 Distribución por hora

| Hora | Registros | Porcentaje |
|---:|---:|---:|
| 00 | 112,378 | 1.45% |
| 01 | 97,071 | 1.26% |
| 02 | 93,227 | 1.21% |
| 03 | 83,863 | 1.09% |
| 04 | 159,852 | 2.07% |
| 05 | 228,182 | 2.95% |
| 06 | 405,837 | 5.25% |
| 07 | 587,472 | 7.60% |
| 08 | 577,576 | 7.47% |
| 09 | 363,034 | 4.70% |
| 10 | 342,706 | 4.43% |
| 11 | 355,040 | 4.59% |
| 12 | 355,001 | 4.59% |
| 13 | 396,445 | 5.13% |
| 14 | 448,846 | 5.81% |
| 15 | 525,855 | 6.80% |
| 16 | 581,969 | 7.53% |
| 17 | 576,015 | 7.45% |
| 18 | 432,042 | 5.59% |
| 19 | 295,121 | 3.82% |
| 20 | 225,226 | 2.91% |
| 21 | 191,452 | 2.48% |
| 22 | 167,645 | 2.17% |
| 23 | 126,539 | 1.64% |

La menor concentración de registros se observa durante la madrugada, especialmente entre las 01:00 y las 03:00. Los porcentajes más altos aparecen a las 07:00, 08:00, 16:00 y 17:00.

Esto describe la distribución de los registros del conjunto; por sí solo no demuestra que la hora cause una mayor severidad ni que represente tasas de accidentes por volumen de tráfico.

### 7.3 Distribución por mes

| Mes | Registros | Porcentaje |
|---|---:|---:|
| Enero | 751,946 | 9.73% |
| Febrero | 658,984 | 8.53% |
| Marzo | 554,595 | 7.18% |
| Abril | 587,300 | 7.60% |
| Mayo | 558,176 | 7.22% |
| Junio | 571,373 | 7.39% |
| Julio | 512,335 | 6.63% |
| Agosto | 599,666 | 7.76% |
| Septiembre | 651,381 | 8.43% |
| Octubre | 675,130 | 8.74% |
| Noviembre | 760,165 | 9.84% |
| Diciembre | 847,343 | 10.96% |

Diciembre presenta el mayor número de registros (10.96%), seguido de noviembre (9.84%) y enero (9.73%). Julio presenta el menor porcentaje (6.63%).

**Precaución:** estos porcentajes agrupan todos los años del conjunto. No permiten concluir por sí solos que exista estacionalidad, porque pueden estar afectados por diferencias en la cantidad de registros disponibles en cada año. Para estudiar estacionalidad con mayor rigor habría que comparar los meses por año.

### 7.4 Ingeniería de características temporales

A partir de `Start_Time` se consideran inicialmente las siguientes características:

- `hour`: hora del accidente.
- `day_of_week`: día de la semana.
- `month`: mes.
- `year`: año.
- `is_weekend`: indicador de fin de semana.
- `hour_sin` y `hour_cos`: representación cíclica de la hora.
- `month_sin` y `month_cos`: representación cíclica del mes.

La representación cíclica permite conservar la proximidad entre valores que están separados por el límite del ciclo, como las 23:00 y las 00:00.

`End_Time` no se utilizará inicialmente si el objetivo es predecir la severidad al comienzo del accidente, porque esa información todavía no estaría disponible en el momento de la predicción.

## 8. Decisiones iniciales para el preprocesamiento

Las siguientes decisiones sirven como punto de partida para el primer experimento. Podrán revisarse después de evaluar el modelo.

| Variable o grupo | Decisión inicial | Motivo |
|---|---|---|
| `ID` | Excluir | Identificador único, sin utilidad predictiva directa. |
| `Severity` | Conservar como target | Variable que se desea predecir. |
| `Start_Time` | Transformar | Extraer características temporales. |
| `End_Time` | Excluir inicialmente | No estaría disponible al predecir al inicio del accidente. |
| `Start_Lat`, `Start_Lng` | Conservar | Coordenadas del lugar donde comienza el accidente. |
| `End_Lat`, `End_Lng` | Evaluar antes de usar | Presentan 44.03% de valores faltantes y su disponibilidad temporal debe aclararse. |
| Variables meteorológicas | Conservar inicialmente | Pueden aportar contexto sobre las condiciones del accidente; requieren tratamiento de faltantes y extremos. |
| `Description` | Excluir del primer modelo | Texto libre con cardinalidad muy alta. |
| `Zipcode`, `Street` | Excluir del primer modelo | Cardinalidad elevada para One-Hot Encoding directo. |
| `City` | Excluir inicialmente | 13,678 valores únicos; requeriría una estrategia específica. |
| `State`, `Source` | Evaluar para codificación categórica | Cardinalidad moderada o baja. |
| `Weather_Condition`, `Wind_Direction` | Codificar | Variables categóricas con múltiples valores. |
| Variables booleanas de infraestructura | Conservar inicialmente | Representan condiciones de la vía o infraestructura. |
| Variables de twilight y `Sunrise_Sunset` | Conservar inicialmente | Representan condiciones de iluminación. |
| `Country`, `Turning_Loop` | Excluir | No presentan variabilidad en este conjunto. |

### Consideraciones para evitar data leakage

El instante de predicción debe definirse antes de cerrar la selección de características. Si el modelo pretende predecir la severidad cuando se registra el inicio del accidente, solo se deben utilizar variables que razonablemente estén disponibles en ese momento.

Además, las transformaciones que aprenden parámetros de los datos —por ejemplo, imputación y codificación— deben ajustarse con el conjunto de entrenamiento y aplicarse después al conjunto de validación o prueba. Esto se implementará mediante un pipeline de preprocesamiento.

## 9. Conclusiones del EDA

La inspección inicial permite establecer las siguientes conclusiones:

1. El conjunto tiene un tamaño considerable: más de 7.7 millones de registros y 47 columnas.
2. No se encontraron IDs duplicados ni fechas de inicio inválidas.
3. `Severity` está fuertemente desbalanceada: la clase 2 representa el 79.67% de los datos.
4. Eliminar todas las filas con valores faltantes supondría perder el 54.01% del conjunto, por lo que se necesita una estrategia de tratamiento de valores faltantes.
5. Las coordenadas finales, la precipitación y la sensación térmica concentran los mayores porcentajes de valores faltantes.
6. Algunas columnas tienen cardinalidad demasiado alta para aplicar One-Hot Encoding directamente.
7. Varias variables numéricas presentan valores extremos que deben validarse antes de decidir si se corrigen o eliminan.
8. Las variables temporales ofrecen oportunidades sencillas de ingeniería de características, especialmente mediante la extracción de componentes y la codificación cíclica.

## 10. Próximos pasos

Con el EDA inicial completado, el trabajo puede avanzar hacia una fase de preparación de datos y modelado:

1. Definir formalmente el momento en el que se realizará la predicción y revisar la disponibilidad de cada característica.
2. Establecer validaciones para rangos y valores extremos de las variables numéricas.
3. Implementar las transformaciones temporales.
4. Definir el tratamiento de valores faltantes y variables categóricas.
5. Dividir los datos en entrenamiento y prueba, evitando fugas de información.
6. Construir un pipeline de preprocesamiento y entrenar un primer Random Forest.
7. Evaluar con Macro F1, métricas por clase y matriz de confusión, comparándolo con el baseline de la clase mayoritaria.

---

**Nota:** Este documento refleja los resultados de la inspección exploratoria disponible. Las decisiones marcadas como iniciales deberán confirmarse durante la validación de datos y los experimentos de modelado.