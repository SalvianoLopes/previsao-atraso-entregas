"""Preparação de dados: agregação de order_items, products e order_payments por pedido."""
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"


def carregar_brutos() -> dict[str, pd.DataFrame]:
    arquivos = {
        "orders": "olist_orders_dataset.csv",
        "order_items": "olist_order_items_dataset.csv",
        "order_payments": "olist_order_payments_dataset.csv",
        "products": "olist_products_dataset.csv",
        "sellers": "olist_sellers_dataset.csv",
        "customers": "olist_customers_dataset.csv",
        "geolocation": "olist_geolocation_dataset.csv",
        "category_translation": "product_category_name_translation.csv",
    }
    return {nome: pd.read_csv(RAW / arq) for nome, arq in arquivos.items()}


def agregar_itens_produtos_pagamentos(
    order_ids_escopo: pd.Series,
    order_items: pd.DataFrame,
    products: pd.DataFrame,
    order_payments: pd.DataFrame,
) -> pd.DataFrame:
    """Agrega order_items, products e order_payments para uma linha por pedido do escopo."""
    ids_escopo = set(order_ids_escopo)
    itens = order_items[order_items["order_id"].isin(ids_escopo)].copy()

    produtos = products.copy()
    produtos["product_weight_g"] = produtos["product_weight_g"].replace(0, np.nan)
    produtos["volume_cm3"] = (
        produtos["product_length_cm"] * produtos["product_height_cm"] * produtos["product_width_cm"]
    )

    itens = itens.merge(
        produtos[["product_id", "product_category_name", "product_weight_g", "volume_cm3"]],
        on="product_id",
        how="left",
    )
    itens["shipping_limit_date"] = pd.to_datetime(itens["shipping_limit_date"])

    # categoria_principal e seller_id_principal vêm da MESMA linha: o item mais caro
    # (desempate: menor order_item_id)
    itens_ordenados = itens.sort_values(
        ["order_id", "price", "order_item_id"], ascending=[True, False, True]
    )
    principal_por_pedido = (
        itens_ordenados.drop_duplicates("order_id", keep="first")
        .set_index("order_id")[["product_category_name", "seller_id"]]
        .rename(columns={"product_category_name": "categoria_principal", "seller_id": "seller_id_principal"})
    )
    principal_por_pedido["categoria_principal"] = principal_por_pedido["categoria_principal"].fillna("desconhecida")

    agregado_itens = itens.groupby("order_id").agg(
        price_total=("price", "sum"),
        freight_total=("freight_value", "sum"),
        n_itens_pedido=("order_item_id", "size"),
        n_vendedores_pedido=("seller_id", "nunique"),
        peso_total_g=("product_weight_g", lambda s: s.sum(min_count=1)),
        volume_total_cm3=("volume_cm3", lambda s: s.sum(min_count=1)),
        peso_incompleto=("product_weight_g", lambda s: bool(s.isna().any())),
        volume_incompleto=("volume_cm3", lambda s: bool(s.isna().any())),
        shipping_limit_date_min=("shipping_limit_date", "min"),
    )

    pagamentos = order_payments[order_payments["order_id"].isin(ids_escopo)].copy()

    # payment_type_principal = tipo com maior soma de payment_value no pedido
    # (desempate determinístico: payment_type em ordem alfabética)
    pagamentos_por_tipo = (
        pagamentos.groupby(["order_id", "payment_type"])["payment_value"].sum().reset_index()
    )
    pagamentos_por_tipo = pagamentos_por_tipo.sort_values(
        ["order_id", "payment_value", "payment_type"], ascending=[True, False, True]
    )
    payment_type_principal = (
        pagamentos_por_tipo.drop_duplicates("order_id", keep="first")
        .set_index("order_id")["payment_type"]
        .rename("payment_type_principal")
    )

    installments_max = (
        pagamentos.groupby("order_id")["payment_installments"].max().clip(lower=1).rename("installments_max")
    )

    resultado = (
        agregado_itens.join(principal_por_pedido)
        .join(payment_type_principal)
        .join(installments_max)
    )

    # Diagnóstico: pedidos do escopo sem itens / sem pagamento
    ids_com_itens = set(itens["order_id"].unique())
    ids_com_pagamento = set(pagamentos["order_id"].unique())
    sem_itens = ids_escopo - ids_com_itens
    sem_pagamento = ids_escopo - ids_com_pagamento
    print(f"Pedidos do escopo sem itens: {len(sem_itens)}")
    print(f"Pedidos do escopo sem pagamento: {len(sem_pagamento)}")
    print(f"Linhas no resultado: {len(resultado)} (esperado: {len(ids_escopo)})")

    return resultado.reset_index()


# Colunas que nunca podem aparecer no resultado final (vazamento: pós-compra, status, review)
COLUNAS_PROIBIDAS = [
    "order_status",
    "order_approved_at",
    "order_delivered_carrier_date",
    "order_delivered_customer_date",
    "dias_atraso",
    "data_entrega_dia",
    "review_id",
    "review_score",
    "review_comment_title",
    "review_comment_message",
    "review_creation_date",
    "review_answer_timestamp",
]

# Lista branca: únicas colunas que podem sair no dataset final (auditoria + features + alvo)
COLUNAS_FINAIS = [
    # auditoria (não-feature)
    "order_id",
    "order_purchase_timestamp",
    # alvo
    "atrasou",
    # features — agregação de itens/produtos/pagamentos (Parte 1)
    "price_total",
    "freight_total",
    "n_itens_pedido",
    "n_vendedores_pedido",
    "peso_total_g",
    "volume_total_cm3",
    "peso_incompleto",
    "volume_incompleto",
    "categoria_principal",
    "payment_type_principal",
    "installments_max",
    # features — derivadas de data (Parte 2)
    "prazo_estimado_dias",
    "hora_compra",
    "dia_semana_compra",
    "prazo_postagem_dias",
    "n_pedidos_anteriores",
    "cliente_recorrente",
    "customer_state",
    # customer_zip_code_prefix NÃO entra na lista final: usado só para calcular a
    # distância (Parte 3) e descartado depois.
    # features — distância e rota (Parte 3)
    "seller_state_principal",
    "distancia_vendedor_cliente_km",
    "distancia_ausente",
    "mesmo_estado",
    "rota_estado",
]


ALVO = "atrasou"

COLUNAS_AUDITORIA = ["order_id", "order_purchase_timestamp"]

FEATURES_NUMERICAS = [
    "price_total",
    "freight_total",
    "n_itens_pedido",
    "n_vendedores_pedido",
    "peso_total_g",
    "volume_total_cm3",
    "peso_incompleto",
    "volume_incompleto",
    "installments_max",
    "prazo_estimado_dias",
    "hora_compra",
    "dia_semana_compra",
    "prazo_postagem_dias",
    "n_pedidos_anteriores",
    "cliente_recorrente",
    "distancia_vendedor_cliente_km",
    "distancia_ausente",
    "mesmo_estado",
]

FEATURES_CATEGORICAS = [
    "categoria_principal",
    "payment_type_principal",
    "customer_state",
    "seller_state_principal",
    "rota_estado",
]

_colunas_montadas = COLUNAS_AUDITORIA + [ALVO] + FEATURES_NUMERICAS + FEATURES_CATEGORICAS
assert len(_colunas_montadas) == len(COLUNAS_FINAIS), (
    f"ALVO + COLUNAS_AUDITORIA + features tem {len(_colunas_montadas)} colunas, "
    f"COLUNAS_FINAIS tem {len(COLUNAS_FINAIS)}"
)
assert set(_colunas_montadas) == set(COLUNAS_FINAIS), (
    f"Diferença entre ALVO+COLUNAS_AUDITORIA+features e COLUNAS_FINAIS: "
    f"sobra={set(_colunas_montadas) - set(COLUNAS_FINAIS)}, "
    f"falta={set(COLUNAS_FINAIS) - set(_colunas_montadas)}"
)
assert not (set(FEATURES_NUMERICAS) | set(FEATURES_CATEGORICAS)) & set(COLUNAS_PROIBIDAS), (
    "Alguma feature está na lista de colunas proibidas (vazamento)"
)


def definir_escopo_e_alvo(orders: pd.DataFrame) -> pd.DataFrame:
    """Filtra o escopo (delivered + data preenchida) e calcula o alvo 'atrasou'."""
    orders = orders.copy()
    for col in ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]:
        orders[col] = pd.to_datetime(orders[col])

    escopo = orders[
        (orders["order_status"] == "delivered") & orders["order_delivered_customer_date"].notna()
    ].copy()

    escopo["atrasou"] = (
        escopo["order_delivered_customer_date"].dt.normalize()
        > escopo["order_estimated_delivery_date"].dt.normalize()
    ).astype(int)

    assert len(escopo) == 96470, f"escopo tem {len(escopo)} pedidos, esperado 96470"
    taxa_atraso = round(escopo["atrasou"].mean() * 100, 2)
    assert taxa_atraso == 6.77, f"taxa de atraso é {taxa_atraso}%, esperado 6.77%"

    return escopo


def adicionar_derivadas_data(df: pd.DataFrame) -> pd.DataFrame:
    """Deriva prazo_estimado_dias, hora_compra, dia_semana_compra e prazo_postagem_dias.

    Pressupõe que df já tem order_purchase_timestamp, order_estimated_delivery_date
    (do escopo) e shipping_limit_date_min (da agregação de itens). As duas datas brutas
    saem do resultado final — só as derivadas permanecem.
    """
    df = df.copy()
    df["prazo_estimado_dias"] = (
        df["order_estimated_delivery_date"].dt.normalize() - df["order_purchase_timestamp"].dt.normalize()
    ).dt.days
    df["hora_compra"] = df["order_purchase_timestamp"].dt.hour
    df["dia_semana_compra"] = df["order_purchase_timestamp"].dt.dayofweek
    df["prazo_postagem_dias"] = (
        df["shipping_limit_date_min"].dt.normalize() - df["order_purchase_timestamp"].dt.normalize()
    ).dt.days

    assert (df["prazo_estimado_dias"] < 0).sum() == 0, "prazo_estimado_dias negativo encontrado"
    assert (df["prazo_postagem_dias"] < 0).sum() == 0, "prazo_postagem_dias negativo encontrado"

    return df


def contar_pedidos_anteriores(orders: pd.DataFrame, customers: pd.DataFrame) -> pd.Series:
    """Conta pedidos ANTERIORES do mesmo cliente (customer_unique_id), entre TODOS os
    99.441 pedidos — só com order_purchase_timestamp estritamente menor. Empate no
    mesmo instante não conta como anterior (rank 'min' - 1)."""
    base = orders[["order_id", "customer_id", "order_purchase_timestamp"]].copy()
    base["order_purchase_timestamp"] = pd.to_datetime(base["order_purchase_timestamp"])
    base = base.merge(
        customers[["customer_id", "customer_unique_id"]], on="customer_id", how="left"
    )
    base["n_pedidos_anteriores"] = (
        base.groupby("customer_unique_id")["order_purchase_timestamp"]
        .rank(method="min")
        .sub(1)
        .astype(int)
    )
    return base.set_index("order_id")["n_pedidos_anteriores"]


def adicionar_dados_cliente(df: pd.DataFrame, customers: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta customer_state e customer_zip_code_prefix via customers."""
    return df.merge(
        customers[["customer_id", "customer_state", "customer_zip_code_prefix"]],
        on="customer_id",
        how="left",
    )


def validar_sem_vazamento(df: pd.DataFrame) -> None:
    """Falha se alguma coluna de vazamento (status, datas pós-compra, review) estiver
    presente no resultado final."""
    presentes = set(df.columns) & set(COLUNAS_PROIBIDAS)
    assert not presentes, f"Colunas de vazamento presentes no resultado final: {presentes}"


def calcular_coordenadas_por_cep(geolocation: pd.DataFrame) -> pd.DataFrame:
    """Mediana de lat/lng por prefixo de CEP, descartando coordenadas fora do Brasil."""
    dentro_brasil = geolocation[
        (geolocation["geolocation_lat"] >= -34) & (geolocation["geolocation_lat"] <= 6) &
        (geolocation["geolocation_lng"] >= -74) & (geolocation["geolocation_lng"] <= -28)
    ]
    return dentro_brasil.groupby("geolocation_zip_code_prefix").agg(
        lat=("geolocation_lat", "median"),
        lng=("geolocation_lng", "median"),
    )


def _haversine_km(lat1, lng1, lat2, lng2):
    raio_terra_km = 6371.0
    lat1, lng1, lat2, lng2 = map(np.radians, [lat1, lng1, lat2, lng2])
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlng / 2) ** 2
    return raio_terra_km * 2 * np.arcsin(np.sqrt(a))


def adicionar_distancia_e_rota(
    df: pd.DataFrame,
    sellers: pd.DataFrame,
    coordenadas_por_cep: pd.DataFrame,
) -> pd.DataFrame:
    """Distância (haversine) entre seller_id_principal e cliente, mesmo_estado,
    rota_estado e seller_state_principal. Nulos de distância NÃO são imputados aqui —
    ficam com a flag distancia_ausente = True para tratamento na Fase 4 (no treino)."""
    df = df.merge(
        sellers[["seller_id", "seller_zip_code_prefix", "seller_state"]].rename(
            columns={"seller_id": "seller_id_principal", "seller_state": "seller_state_principal"}
        ),
        on="seller_id_principal",
        how="left",
    )

    coord_cliente = coordenadas_por_cep.rename(columns={"lat": "lat_cliente", "lng": "lng_cliente"})
    coord_vendedor = coordenadas_por_cep.rename(columns={"lat": "lat_vendedor", "lng": "lng_vendedor"})

    df = df.merge(coord_cliente, left_on="customer_zip_code_prefix", right_index=True, how="left")
    df = df.merge(coord_vendedor, left_on="seller_zip_code_prefix", right_index=True, how="left")

    df["distancia_vendedor_cliente_km"] = _haversine_km(
        df["lat_cliente"], df["lng_cliente"], df["lat_vendedor"], df["lng_vendedor"]
    )
    df["distancia_ausente"] = df["distancia_vendedor_cliente_km"].isna()

    df["mesmo_estado"] = (df["seller_state_principal"] == df["customer_state"]).astype(int)

    estados_validos = df["seller_state_principal"].notna() & df["customer_state"].notna()
    df["rota_estado"] = np.where(
        estados_validos,
        df["seller_state_principal"].astype(str) + "->" + df["customer_state"].astype(str),
        None,
    )

    n_sem_distancia = int(df["distancia_ausente"].sum())
    print(
        f"Pedidos sem distância calculável (vendedor principal): {n_sem_distancia} "
        f"(referência do Passo 7 do notebook, considerando TODOS os vendedores do pedido: 481 — "
        f"aqui, usando só o vendedor principal, espera-se <= 481)"
    )

    return df.drop(columns=["seller_zip_code_prefix", "lat_cliente", "lng_cliente", "lat_vendedor", "lng_vendedor"])


def montar_dataset() -> pd.DataFrame:
    """Junta as Partes 1, 2 e 3 numa única tabela por pedido, seleciona COLUNAS_FINAIS
    e valida ausência de vazamento."""
    brutos = carregar_brutos()

    escopo = definir_escopo_e_alvo(brutos["orders"])
    assert len(escopo) == 96470 and not escopo["order_id"].duplicated().any()

    agregado = agregar_itens_produtos_pagamentos(
        escopo["order_id"], brutos["order_items"], brutos["products"], brutos["order_payments"]
    )
    df = escopo.merge(agregado, on="order_id", how="left")
    assert len(df) == 96470, f"após merge com agregado: {len(df)} linhas"
    assert not df["order_id"].duplicated().any(), "order_id duplicado após merge com agregado"

    df = adicionar_derivadas_data(df)

    n_pedidos_anteriores = contar_pedidos_anteriores(brutos["orders"], brutos["customers"])
    df = df.merge(n_pedidos_anteriores.rename("n_pedidos_anteriores"), on="order_id", how="left")
    assert len(df) == 96470, f"após merge com n_pedidos_anteriores: {len(df)} linhas"
    assert not df["order_id"].duplicated().any(), "order_id duplicado após merge com n_pedidos_anteriores"
    df["cliente_recorrente"] = (df["n_pedidos_anteriores"] > 0).astype(int)

    df = adicionar_dados_cliente(df, brutos["customers"])
    assert len(df) == 96470, f"após merge com customers: {len(df)} linhas"
    assert not df["order_id"].duplicated().any(), "order_id duplicado após merge com customers"

    coordenadas_por_cep = calcular_coordenadas_por_cep(brutos["geolocation"])
    df = adicionar_distancia_e_rota(df, brutos["sellers"], coordenadas_por_cep)
    assert len(df) == 96470, f"após merge com distância/rota: {len(df)} linhas"
    assert not df["order_id"].duplicated().any(), "order_id duplicado após merge com distância/rota"

    df_final = df[COLUNAS_FINAIS].copy()
    validar_sem_vazamento(df_final)

    return df_final


def dividir_por_data(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Divide o dataset final em treino/validação/teste pelos cortes decididos na
    Fase 2, excluindo a cauda de extração incompleta (>= 2018-08-20)."""
    treino = df[
        (df["order_purchase_timestamp"] >= "2016-09-01") & (df["order_purchase_timestamp"] < "2018-03-01")
    ]
    validacao = df[
        (df["order_purchase_timestamp"] >= "2018-03-01") & (df["order_purchase_timestamp"] < "2018-06-01")
    ]
    teste = df[
        (df["order_purchase_timestamp"] >= "2018-06-01") & (df["order_purchase_timestamp"] < "2018-08-20")
    ]

    assert len(treino) == 57317, f"treino tem {len(treino)} pedidos, esperado 57317"
    assert len(validacao) == 20550, f"validacao tem {len(validacao)} pedidos, esperado 20550"
    assert len(teste) == 17433, f"teste tem {len(teste)} pedidos, esperado 17433"
    fora_cauda = len(df) - len(treino) - len(validacao) - len(teste)
    assert fora_cauda == 1170, f"cauda excluída tem {fora_cauda} pedidos, esperado 1170"

    return {"treino": treino, "validacao": validacao, "teste": teste}


def salvar_processado(conjuntos: dict[str, pd.DataFrame], destino: Path) -> None:
    """Salva treino/validação/teste em data/processed, em Parquet."""
    destino.mkdir(parents=True, exist_ok=True)
    for nome, conjunto in conjuntos.items():
        conjunto.to_parquet(destino / f"{nome}.parquet", index=False)


if __name__ == "__main__":
    dataset = montar_dataset()
    conjuntos = dividir_por_data(dataset)
    salvar_processado(conjuntos, Path(__file__).resolve().parent.parent / "data" / "processed")
