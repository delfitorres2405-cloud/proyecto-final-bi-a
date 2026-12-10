# proyecto-final-bi-a
Este proyecto se ha entregado como trabajo final de la cursada de "Business Intelligence and Data Analytics" en la Universidad de Palermo, el cual consistió en el desarrollo de una herramienta de análisis y seguimiento académico a partir de datos anonimizados provenientes de un LMS (Learning Management System) institucional.

Enlace → https://proyecto-final-bi-a-8nmvdaxpt47k48pkkxdak7.streamlit.app/

## Descripción General
El proyecto analiza la participación, la trazabilidad y el rendimiento académico de estudiantes de tres asignaturas (Álgebra, Algoritmos y Estructuras de Datos, y Probabilidad y Estadística), con el objetivo de realizar un seguimiento de la actividad estudiantil en la institución.

Gran parte del trabajo se centró en la **ingeniería de datos**: se construyó un pipeline ETL en Python que integra y estandariza múltiples reportes Excel heterogéneos del LMS (con encabezados dobles, formatos de fecha distintos y datos faltantes), aplica limpieza, validaciones y tipado, y los modela en una tabla maestra por alumno y asignatura. A partir de ahí se calcularon los KPIs con SQL (DuckDB) y todo se almacenó en formato Parquet, que alimenta los dashboards interactivos desarrollados en Streamlit.

## Herramientas utilizadas:
- Google Colab
- Google Drive
- Visual Studio Code
- Streamlit
- GitHub

## Archivos utilizados:
- Archivos .xlsx provenientes del LMS institucional
- limpieza.py - archivo con funciones para la limpieza de datos
- modelado.py - archivo con funciones para el modelado de datos
- datos.py - carga en caché los archivos .parquet ya procesados, estandariza etiquetas y provee helpers compartidos para los dashboards
- descargar_datos.py - automatiza la descarga de los archivos .parquet desde una carpeta de Google Drive hacia el directorio local data/
- Dashboards: general.py, participacion.py, rendimiento.py y trazabilidad.py

## Proceso de limpieza y transformación de datos
El procesamiento se realizó en un notebook de Google Colab con Python, utilizando los archivos fuente almacenados en Google Drive. Los datos del LMS están anonimizados.

### 1. Ingesta y unificación
- Se leyeron los archivos `.xlsx` de las tres asignaturas (Álgebra, Algoritmos y Estructuras de Datos, y Probabilidad y Estadística) con **pandas**, usando `pathlib` y `os` para recorrer las carpetas.

<img width="556" height="642" alt="image" src="https://github.com/user-attachments/assets/1fccb34e-be4f-4860-a75e-d91abf8fd7f3" />

- La función `leer_archivos` centraliza la lectura: detecta la fila del encabezado de cada reporte, unifica encabezados dobles en un solo nombre (`[Categoría] - [Subcategoría]`) y agrega la columna `asignatura` antes de concatenar, para no perder el origen de cada fila.
- Para las calificaciones, `extraer_evaluacion` aplica **expresiones regulares** (`re`) y `html.unescape` sobre una fila de encabezado del Excel, para identificar a qué instrumento de evaluación corresponde cada archivo (parcial, autoevaluación, etc.).
- Se obtuvieron cuatro tablas: matriculados, trazabilidad, participación y calificaciones.

### 2. Limpieza
- Las columnas se renombraron a formato `snake_case`.
- La función `limpiar_tabla` (en `limpieza.py`) elimina espacios sobrantes, pasa los textos a minúsculas, descarta filas sin identificador y elimina duplicados.
- Resultado: 513 filas en matriculados, 159.118 en trazabilidad, 986 en participación y 1.793 en calificaciones.

### 3. Transformación de tipos de datos
- Texto a `string`, identificadores a `Int64` (admite nulos) y valores numéricos a `float`.
- Fechas a `datetime64` con `pd.to_datetime`, manejando los distintos formatos de origen (`dayfirst`, `format="mixed"`, `errors="coerce"`).
- El tiempo de uso se convirtió a duración con `pd.to_timedelta`.
- En matriculados, `alumno` se separó en `apellido` y `nombre`.

### 4. Tratamiento de nulos y selección de columnas
- Se analizaron nulos y valores únicos por columna.
- Los nulos de `instancia` (inscripciones dadas de baja) se reemplazaron por `sin regularidad`.
- Los nulos de `primera_interaccion` y `ultima_interaccion` se conservaron, porque corresponden a alumnos sin interacciones.
- Se eliminaron las columnas sin información útil (100% nulas o con un único valor).

### 5. Almacenamiento en Parquet
- Las tablas limpias se exportaron como **Apache Parquet** (`pyarrow`, compresión Snappy), un formato columnar que reduce el tamaño de los archivos y acelera la lectura, además de conservar los tipos de datos.

### 6. Modelado
- `generar_situacion_academica` calcula el puntaje final y el estado (libre, regular o promocionado) según el esquema de evaluación de cada asignatura.
- `generar_tabla_maestra` (en `modelado.py`) cruza matriculados, situación académica, participación y trazabilidad en una única tabla `tabla_maestra.parquet`, validando que no queden duplicados por `usuario` y `asignatura`.
<img width="1729" height="389" alt="image" src="https://github.com/user-attachments/assets/69244d33-e0e3-4a59-ad81-075025606191" />

### 7. Cálculo de KPIs
- Los KPIs se calcularon con consultas SQL sobre DataFrames usando **DuckDB**, y cada resultado se exportó a su propio archivo `.parquet`.
- Participación: estudiantes activos vs. inactivos, cobertura de participación, promedio de interacciones y tiempo promedio de uso.
- Trazabilidad: frecuencia de ingreso mensual e interacciones por tipo de evento.
- Calificaciones: promedio por asignatura, porcentaje de promocionados, regulares y libres, y promedio por instrumento de evaluación.
- Cruces analíticos: interacciones y tiempo de uso vs. puntaje final.
- En los KPIs se excluyeron los alumnos dados de baja, según corresponda.

### 8. Del notebook a los dashboards
Los archivos Parquet generados en el notebook se subieron a una carpeta de Google Drive. Desde Visual Studio Code, el script `descargar_datos.py` se conecta a la API de Google Drive (autenticación OAuth 2.0), descarga esos archivos a la carpeta local `data/` y `datos.py` los carga en caché para alimentar los dashboards de Streamlit. Los Parquet de `data/` se versionan en este repositorio, de modo que la aplicación publicada los lee directamente desde GitHub.

## 🌐 Dashboard General
El Dashboard General ofrece una vista panorámica del estado académico y del nivel de participación de los alumnos con matrícula vigente (excluye bajas), filtrable por asignatura desde la barra lateral.

### Variables y KPIs contemplados
Filtro: asignatura (selección múltiple).

### 8 tarjetas superiores (KPIs globales sobre el filtro activo):
- Matriculados vigentes: cantidad total de alumnos activos en el registro.
- Cobertura de participación: porcentaje de alumnos activos sobre el total de matriculados.
- Promedio de notas: media de ‘puntaje_final’ (calculada sobre alumnos ya evaluados, es decir, con estado != "Sin Evaluar").
- Aprobación de cursada: porcentaje de alumnos en estado ‘Promociona’ o ‘Regular’ sobre el total de matriculados.
- Interacciones promedio: media de ‘interacciones’ por alumno.
- Tiempo promedio de uso: media de ‘tiempo_uso_h’ (en horas).
- Avance promedio: media del porcentaje de ‘avance’.
- Alumnos en riesgo: cantidad de alumnos inactivos (‘~activo’) que figuran como ‘Libre’ o ‘Sin Evaluar’.

### Tabla consolidada
Resumen consolidado por asignatura: agrupa por materia e integra un semáforo de alerta según cobertura (🟢 >= 70%, 🟡 50%–70%, 🔴 < 50%), cantidad de matriculados, cobertura (%), promedio de notas, distribución porcentual de estados (‘Promociona’, ‘Regular’, ‘Libre’, ‘Sin evaluar’), interacciones promedio y tiempo promedio en horas.

### Gráficos incluidos
- Activos vs. inactivos (gráfico de dona): muestra la proporción y cantidad total de alumnos activos frente a inactivos.
- Participación por asignatura (barras horizontales apiladas al 100%): compara la cantidad de activos e inactivos en cada materia.
- Distribución de calificaciones (histograma apilado): muestra la cantidad de alumnos evaluados según rangos de ‘puntaje_final’ (de 0 a 100 en intervalos de 10 puntos), discriminados por asignatura.
- Tendencia de participación por mes (gráfico de líneas con marcadores): evoluciona el ‘total_actividades’ mes a mes (‘YYYY-MM’) por asignatura.

<img width="1809" height="695" alt="image" src="https://github.com/user-attachments/assets/0d4ea27b-e3dd-46cd-804a-51b3b1bbff56" />

## 👥 Participación
El Dashboard de Participación analiza el nivel de actividad estudiantil por asignatura y rango de meses, además de la evolución mensual de los accesos, sobre matrícula vigente (sin bajas).

### Variables y KPIs contemplados
Filtros: asignatura (selección múltiple) y rango de meses (mes_desde a mes_hasta, que filtra los gráficos de evolución temporal, mientras que los KPIs y gráficos por alumno abarcan toda la cursada).

### 4 tarjetas superiores (KPIs sobre el filtro activo):
- Alumnos activos: cantidad de alumnos activos (‘activo’).
- Cobertura de participación: porcentaje de alumnos activos sobre el total de matriculados vigentes.
- Interacciones promedio: media de ‘interacciones’ por alumno.
- Tiempo promedio de uso: media de ‘tiempo_uso_h’ (en horas).

### Gráficos incluidos
- Evolución de accesos por mes (2 gráficos de líneas con marcadores):
  - Total de actividades: muestra la evolución mensual (YYYY-MM) de ‘total_actividades’ por asignatura.
  - Alumnos únicos activos: muestra la evolución mensual de ‘alumnos_unicos_activos’ por asignatura.
- Participación por asignatura (2 gráficos de barras horizontales):
  - Interacciones promedio: compara ‘promedio_interacciones’ entre las asignaturas seleccionadas.
  - Tiempo promedio de uso (horas): compara el tiempo promedio de uso convertido a horas (‘tiempo_promedio_uso’ / 60) por asignatura.
- Participación por estudiante (1 gráfico de barras horizontales y 1 histograma):
  - Top 10 alumnos con más interacciones: ranking de los 10 registros con mayor cantidad de ‘interacciones’ (usuario), coloreado por ‘asignatura’.
  - Días sin actividad hasta la fecha de corte: histograma (15 intervalos) de ‘dias_sin_actividad’ para observar la distribución de inactividad reciente entre los alumnos.

<img width="1802" height="787" alt="image" src="https://github.com/user-attachments/assets/0e939caf-997b-4d01-bcfc-ce5e10e13404" />

## 📝 Rendimiento Académico
El Dashboard de Rendimiento Académico analiza las calificaciones, la situación académica y la relación entre la actividad en el aula virtual y las notas, sobre matrícula vigente (sin bajas) y considerando principalmente alumnos ya evaluados (‘estado’ != "Sin Evaluar").

### Variables y KPIs contemplados
Filtros: asignatura (selección múltiple) y estado (selección múltiple).

### 4 tarjetas superiores (KPIs sobre el filtro activo):
- Alumnos evaluados: cantidad de alumnos evaluados (‘estado’ != "Sin Evaluar").
- Promedio de notas: media de ‘puntaje_final’ entre los alumnos evaluados.
- Correlación interacciones - nota: coeficiente de correlación de Pearson entre ‘interacciones’ y ‘puntaje_final’.
- Correlación tiempo de uso - nota: coeficiente de correlación de Pearson entre ‘tiempo_uso_h’ (en horas) y ‘puntaje_final’.

### Gráficos incluidos
- Relación entre actividad y rendimiento (2 gráficos de dispersión):
  - Interacciones vs. puntaje final: cruza ‘interacciones’ con ‘puntaje_final’ por ‘asignatura’ (con ‘usuario’ en el hover).
  - Tiempo de uso vs. puntaje final: cruza ‘tiempo_uso_h’ con ‘puntaje_final’ por ‘asignatura’ (con ‘usuario’ en el hover).
- Distribución de notas y situación académica (1 histograma y 1 gráfico de barras horizontales):
  - Distribución de calificaciones: histograma apilado de ‘puntaje_final’ (de 0 a 100 en rangos de 10 puntos) por ‘asignatura’ para alumnos evaluados.
  - Situación académica por asignatura (%): barras horizontales apiladas al 100% que muestran la proporción de alumnos por ‘estado’ en cada asignatura.
- Comparación entre instrumentos de evaluación (1 gráfico de barras agrupadas):
  - Compara ‘promedio_pct’ por ‘evaluacion’ (instrumento) y ‘asignatura’ (si el KPI ‘kpi_notas_instrumento’ está disponible).

<img width="1812" height="782" alt="image" src="https://github.com/user-attachments/assets/3ce7c7a7-6fb5-4f08-8994-169648a85ee8" />

## 💻 Trazabilidad
El Dashboard de Trazabilidad examina qué acciones realizan los alumnos dentro del aula virtual y con qué intensidad o frecuencia lo hacen a lo largo del tiempo, sobre matrícula vigente (sin bajas).

### Variables y KPIs contemplados
Filtros: asignatura (selección múltiple) y rango de meses (mes_desde a mes_hasta, que filtra la evolución mensual).

4 tarjetas superiores (KPIs sobre el filtro activo):
- Interacciones totales: suma de ‘interacciones’ en el filtro seleccionado.
- Interacciones por día activo: cociente entre el total de interacciones y el total de ‘dias_activos’ (mide la intensidad diaria cuando el alumno participa).
- Días activos promedio: media de ‘dias_activos’ por alumno.
- Acción más frecuente: categoría de ‘accion’ con mayor ‘total_interacciones’ según ‘kpi_tipos_evento’.

### Gráficos incluidos
- Tipos de acción y evolución en el tiempo (1 gráfico de barras horizontales y 1 gráfico de líneas):
  - Interacciones por tipo de acción: ranking de las 10 acciones (‘accion’) con mayor ‘total_interacciones’ (abarca todas las asignaturas del KPI).
  - Actividades por alumno activo, por mes: línea mensual (YYYY-MM) por ‘asignatura’ calculada como ‘total_actividades’ / ‘alumnos_unicos_activos’ dentro del rango de meses elegido.
- Intensidad de uso por alumno (1 histograma y 1 gráfico de dispersión):
  - Distribución de interacciones por alumno: histograma (20 intervalos) de ‘interacciones’ segmentado por ‘asignatura’.
  - Días activos vs. interacciones: dispersión que cruza ‘dias_activos’ con ‘interacciones’ por ‘asignatura’, mostrando el ‘usuario’ al pasar el cursor.
 
<img width="1807" height="791" alt="image" src="https://github.com/user-attachments/assets/c76a97c6-4020-4933-bf8f-16d9a921eac0" />

## Conclusiones sobre los dashboards
- **Participación alta pero con distinta intensidad por materia.** Casi 3 de cada 4 alumnos matriculados estuvieron activos (75,6% de cobertura). Probabilidad y Estadística es la materia con más interacciones y más tiempo de uso, y la actividad se concentra en momentos puntuales del cuatrimestre, con una caída hacia octubre.
- **Rendimiento general muy bueno.** El promedio global ronda los 88 puntos y las notas se concentran entre 80 y 100 en las tres asignaturas.
- **Más actividad no implica mejor nota.** La correlación entre el uso de la plataforma (interacciones y tiempo de conexión) y la calificación final es muy débil, por lo que conectarse no alcanza por sí solo para aprobar.
- La mayoría de las interacciones son de acceso y consulta de materiales, con poca presencia de acciones ligadas a evaluaciones o entregas.
- Detectar a los alumnos con muchos días sin ingresar y fomentar una participación más activa en tareas y evaluaciones puede ayudar a prevenir la deserción.

> Nota: los datos corresponden a un período con fecha de corte, por lo que la caída de actividad en octubre puede deberse a que la información está incompleta.

## Comentario personal sobre el proyecto
La parte más complicada para mí (me mareó un poco 🤓) fue la de armar la tabla maestra, tabla a partir de la cual se leen los datos para realizar los gráficos. Esto se debe a que tuve que resumir en una única tabla la totalidad de la información proveniente de las tablas de las tres materias. El trabajo práctico me exigía la realización y el cálculo de determinados gráficos y KPIs, por lo que en ese momento tuve que evaluar con rigurosidad qué columnas seleccionar que sean funcionales a las consignas, evitando dejar columnas que no aportaran la información necesaria. 

Otra complicación que me surgió fue cuando observé que los archivos seguían distintos formatos: en las tablas de participación, los encabezados ocupaban dos filas (categoría en la primera y subcategorías en la segunda), rompiendo de esta forma la estructura que seguían los archivos previos (encabezados en una única fila), por lo que tuve que modificar la función de lectura de archivos para combinar el nombre de la categoría y la subcategoría en una sola columna, con formato '[Categoría] - [Subcategoría]'.

Es uno de los proyectos más extensos que realicé en la carrera. A pesar de algunas complicaciones, la parte que más disfruté y me interesó fue la ingeniería de datos, ya que el diseño de dashboards era algo con lo que ya tenía experiencia. Me resultó muy gratificante ver el antes y el después: pasar de varios archivos Excel desordenados, incompletos y sin estandarizar a tablas prolijas, listas para visualizar.

## Autor
María Delfina Torres — delfitorres24.05@gmail.com / www.linkedin.com/in/maría-delfina-torres-479383242 / github.com/delfitorres2405-cloud
