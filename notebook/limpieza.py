import unicodedata
import pandas as pd

def limpiar_tabla(df, columnas_obligatorias):

    # 1. Limpiar espacios y pasar textos a minúsculas
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = (df[col]
        .astype("string")
        .str.strip()
        .str.lower()
        .apply(lambda x: unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode("utf-8") if pd.notna(x) else x)
        )

    # 2. Eliminar filas sin datos en columnas obligatorias
    df = df.dropna(subset=columnas_obligatorias)

    # 3. Eliminar duplicados
    df = df.drop_duplicates()

    # 4. Resetear índices
    df = df.reset_index(drop=True)

    return df