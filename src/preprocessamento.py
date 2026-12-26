"""Pré-processamento: funções ajustadas SÓ no treino e aplicadas à validação/teste."""
import numpy as np
import pandas as pd

FEATURES_CATEGORICAS_AGRUPAR = [
    "categoria_principal",
    "payment_type_principal",
    "customer_state",
    "seller_state_principal",
    "rota_estado",
]

COLUNAS_LOG1P = [
    "price_total",
    "freight_total",
    "peso_total_g",
    "volume_total_cm3",
    "distancia_vendedor_cliente_km",
    "prazo_postagem_dias",
    "n_pedidos_anteriores",
]


# --- Categorias raras -> "outras" ---

def ajustar_categorias_raras(treino: pd.DataFrame, min_contagem: int = 200) -> dict:
    """Para cada coluna categórica, define o conjunto de categorias com pelo menos
    min_contagem pedidos no treino. NaN é tratado como categoria própria
    ('sem_valor') antes da contagem."""
    categorias_validas = {}
    for coluna in FEATURES_CATEGORICAS_AGRUPAR:
        serie = treino[coluna].fillna("sem_valor")
        contagens = serie.value_counts()
        categorias_validas[coluna] = set(contagens[contagens >= min_contagem].index)
    return categorias_validas


def aplicar_categorias_raras(df: pd.DataFrame, categorias_validas: dict) -> pd.DataFrame:
    """Categoria rara ou nunca vista no treino (incluindo NaN, se raro) vira 'outras'."""
    df = df.copy()
    for coluna, validas in categorias_validas.items():
        serie = df[coluna].fillna("sem_valor")
        df[coluna] = serie.where(serie.isin(validas), "outras")
    return df


# --- Imputação de peso/volume/distância (medianas do treino, já agrupado) ---

def ajustar_medianas_imputacao(treino_agrupado: pd.DataFrame) -> dict:
    """treino_agrupado já deve ter passado por aplicar_categorias_raras."""
    return {
        "peso_por_categoria": treino_agrupado.groupby("categoria_principal")["peso_total_g"].median(),
        "volume_por_categoria": treino_agrupado.groupby("categoria_principal")["volume_total_cm3"].median(),
        "distancia_por_rota": treino_agrupado.groupby("rota_estado")["distancia_vendedor_cliente_km"].median(),
        "peso_global": treino_agrupado["peso_total_g"].median(),
        "volume_global": treino_agrupado["volume_total_cm3"].median(),
        "distancia_global": treino_agrupado["distancia_vendedor_cliente_km"].median(),
    }


def imputar_peso_volume_distancia(df_agrupado: pd.DataFrame, medianas: dict) -> pd.DataFrame:
    df = df_agrupado.copy()

    peso_mediana_cat = df["categoria_principal"].map(medianas["peso_por_categoria"])
    df["peso_total_g"] = df["peso_total_g"].fillna(peso_mediana_cat).fillna(medianas["peso_global"])

    volume_mediana_cat = df["categoria_principal"].map(medianas["volume_por_categoria"])
    df["volume_total_cm3"] = df["volume_total_cm3"].fillna(volume_mediana_cat).fillna(medianas["volume_global"])

    distancia_mediana_rota = df["rota_estado"].map(medianas["distancia_por_rota"])
    df["distancia_vendedor_cliente_km"] = (
        df["distancia_vendedor_cliente_km"].fillna(distancia_mediana_rota).fillna(medianas["distancia_global"])
    )
    return df


# --- log1p e termo quadrático de prazo_estimado_dias (só para a Regressão Logística) ---

def aplicar_log1p(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for coluna in COLUNAS_LOG1P:
        df[f"{coluna}_log1p"] = np.log1p(df[coluna])
    return df.drop(columns=COLUNAS_LOG1P)


def adicionar_prazo_quadratico(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["prazo_estimado_dias_2"] = df["prazo_estimado_dias"] ** 2
    return df
