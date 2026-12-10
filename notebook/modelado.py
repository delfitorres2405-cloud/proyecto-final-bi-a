import pandas as pd

import numpy as np
import pandas as pd

# Máximos de respaldo por tipo de evaluación si la nota no trae "/max"
MAXIMOS_POR_EVALUACION = {
    "1 parcial": 25.0,
    "parcial 1": 25.0,
    "parcial 2": 25.0,
    "autoevaluacion1": 10.0,
    "autoevaluacion2": 10.0,
    "autoevaluacion": 10.0,
    "recuperatorio": 20.0,
}

def generar_situacion_academica(df_calificaciones):
    df = df_calificaciones.copy()

    # 1. Extrae nota obtenida y nota máxima (ej: '9.00/10.00' -> 9.0 y 10.0)
    partes = df["nota"].astype(str).str.strip().str.split("/")
    df["nota_num"] = pd.to_numeric(partes.str[0], errors="coerce")
    nota_max_str = pd.to_numeric(partes.str[1], errors="coerce")

    if "evaluacion" in df.columns:
        eval_key = df["evaluacion"].astype(str).str.strip().str.lower()
        max_mapa = eval_key.map(MAXIMOS_POR_EVALUACION)
        df["nota_max"] = nota_max_str.fillna(max_mapa)
    else:
        df["nota_max"] = nota_max_str

    # Regla: (nota / nota_maxima) * 100 para cada evaluación en escala 0-100
    df["nota_pct"] = np.where(
        df["nota_max"] > 0,
        (df["nota_num"] / df["nota_max"]) * 100.0,
        np.nan,
    )

    resultados_materias = []

    # 2. Se procesa cada asignatura y se promedia lo que tenga rendido cada alumno
    for asignatura in df["asignatura"].unique():
        asig_key = str(asignatura).strip().lower()
        df_mat = df[df["asignatura"] == asignatura]

        df_grouped = (
            df_mat.groupby(["usuario", "apellido", "nombre"], as_index=False)["nota_pct"]
            .mean()
            .rename(columns={"nota_pct": "puntaje_final"})
        )
        df_grouped["asignatura"] = asignatura

        # 3. Se asigna el estado reglamentario en escala 0-100 según la materia
        def asignar_estado(row):
            p = row["puntaje_final"]
            if pd.isna(p):
                return "Sin Evaluar"
            if "algoritmos" in asig_key:
                # Promociona >= 90 | Regular >= 60 | Libre < 60
                if p >= 90:
                    return "Promociona"
                elif p >= 60:
                    return "Regular"
                else:
                    return "Libre"
            elif "algebra" in asig_key or "álgebra" in asig_key:
                # Escala 0-100: cortes equivalentes a 85/120 y 60/120 llevados a 100
                if p >= (85 / 120 * 100):
                    return "Promociona"
                elif p >= (60 / 120 * 100):
                    return "Regular"
                else:
                    return "Libre"
            else:
                # Probabilidad y Estadística: Promociona >= 85 | Regular >= 60 | Libre < 60
                if p >= 85:
                    return "Promociona"
                elif p >= 60:
                    return "Regular"
                else:
                    return "Libre"

        df_grouped["estado"] = df_grouped.apply(asignar_estado, axis=1)

        resultados_materias.append(
            df_grouped[["usuario", "apellido", "nombre", "asignatura", "puntaje_final", "estado"]]
        )

    return pd.concat(resultados_materias, ignore_index=True)

# 1. Resumen de Participación (agrupado por alumno y asignatura)
def generar_resumen_participacion(participacion):
    p = participacion.copy()
    p["asignatura"] = p["asignatura"].astype(str)

    return (p.groupby(["usuario", "asignatura"])
            .agg(
                interacciones=("interacciones", "sum"),
                tiempo_uso_min=("tiempo_estimado_uso", "sum"),
                avance=("avance", "max"),
                ultima_interaccion=("ultima_interaccion", "max")
            )
            .reset_index())

# 2. Resumen de Trazabilidad (actividad registrada en el aula por alumno y asignatura)
def generar_resumen_trazabilidad(trazabilidad):
    t = trazabilidad.copy()
    t["asignatura"] = t["asignatura"].astype(str)
    t["dia"] = pd.to_datetime(t["fecha"]).dt.normalize()  # Extraemos solo la fecha

    return (t.groupby(["usuario", "asignatura"])
            .agg(
                eventos=("fecha", "size"),
                dias_activos=("dia", "nunique"),
                ultima_actividad=("fecha", "max")
            )
            .reset_index())

# 3. Función Principal: Tabla Maestra
# Consolida la tabla maestra final conservando todas las inscripciones históricas por [usuario, asignatura].
def generar_tabla_maestra(matriculados, situacion_academica, participacion, trazabilidad, dias_inactividad=15):
    mat = matriculados.copy()
    
    # Se conservan todas las inscripciones históricas (aceptadas y dadas de baja)
    cols_base = ['usuario', 'apellido', 'nombre', 'asignatura', 'estado_inscripcion', 'instancia']
    base = mat[cols_base]

    # Integrar Situación Académica
    df_maestro = pd.merge(
        base,
        situacion_academica[['usuario', 'asignatura', 'puntaje_final', 'estado']],
        on=['usuario', 'asignatura'],
        how='left'
    )

    # Si un alumno se dio de baja de una materia, se coloca NaN en su puntaje final 
    es_baja = df_maestro['estado_inscripcion'] == 'baja'
    df_maestro.loc[es_baja, 'puntaje_final'] = float('nan')
    df_maestro.loc[es_baja, 'estado'] = 'Baja'
    
    # Integrar Participación
    part_resumen = generar_resumen_participacion(participacion)
    df_maestro = pd.merge(df_maestro, part_resumen, on=['usuario', 'asignatura'], how='left')
    
    # Integrar Trazabilidad
    traz_resumen = generar_resumen_trazabilidad(trazabilidad)
    df_maestro = pd.merge(df_maestro, traz_resumen, on=['usuario', 'asignatura'], how='left')
    
    # Limpieza de nulos numéricos
    cols_numericas = ['interacciones', 'tiempo_uso_min', 'avance', 'eventos', 'dias_activos']
    for col in cols_numericas:
        if col in df_maestro.columns:
            df_maestro[col] = df_maestro[col].fillna(0)
    
    # Solo rellenamos con 0 el puntaje de los alumnos activos (no baja) que no rindieron nada
    df_maestro.loc[~es_baja, 'puntaje_final'] = df_maestro.loc[~es_baja, 'puntaje_final'].fillna(0)

    # Por si algún alumno matriculado no tiene calificaciones        
    df_maestro['estado'] = df_maestro['estado'].fillna('Sin Evaluar')
    
    # Indicadores lógicos
    df_maestro['matriculado'] = df_maestro['estado_inscripcion'].notna() & (df_maestro['estado_inscripcion'] != '')

    # Fecha de corte: última actividad registrada en cada asignatura
    df_maestro['fecha_corte'] = df_maestro.groupby('asignatura')['ultima_actividad'].transform('max')
    df_maestro['dias_sin_actividad'] = (df_maestro['fecha_corte'] - df_maestro['ultima_actividad']).dt.days

    # Activo: no está de baja Y tuvo actividad dentro de los últimos `dias_inactividad` días
    df_maestro['activo'] = (
        (df_maestro['estado_inscripcion'] != 'baja')
        & df_maestro['ultima_actividad'].notna()
        & (df_maestro['dias_sin_actividad'] < dias_inactividad)
    )
    
    return df_maestro