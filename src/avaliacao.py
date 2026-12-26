"""Métricas de avaliação para risco de atraso: funções puras (y_true, score) -> métrica."""
import numpy as np
from sklearn.metrics import average_precision_score, precision_recall_curve


def pr_auc(y_true, score) -> float:
    """Average precision (área sob a curva precisão-recall)."""
    return average_precision_score(y_true, score)


def recall_com_piso_precisao(y_true, score, piso: float):
    """Maior recall entre os limiares com precisão >= piso.

    Retorna (recall, limiar, precisao) do melhor ponto, ou (None, None, None)
    se nenhum limiar atingir o piso de precisão.
    """
    precisao_arr, recall_arr, limiares = precision_recall_curve(y_true, score)
    # precision_recall_curve devolve um ponto a mais (precisao=1, recall=0) sem
    # limiar associado — descartamos esse último ponto.
    precisao_validos = precisao_arr[:-1]
    recall_validos = recall_arr[:-1]

    mask = precisao_validos >= piso
    if not mask.any():
        return None, None, None

    idx_validos = np.where(mask)[0]
    melhor_idx = idx_validos[np.argmax(recall_validos[idx_validos])]
    return float(recall_validos[melhor_idx]), float(limiares[melhor_idx]), float(precisao_validos[melhor_idx])


def captura_top_k(y_true, score, k: float, seed: int = 42) -> float:
    """Fração dos atrasos reais (y_true==1) que ficam entre os k% pedidos de maior
    score. Empates de score são desempatados de forma aleatória, porém
    determinística (seed fixa)."""
    y_true = np.asarray(y_true)
    score = np.asarray(score)
    n = len(score)
    n_top = max(1, int(np.ceil(n * k / 100)))

    rng = np.random.default_rng(seed)
    indices_embaralhados = rng.permutation(n)
    score_embaralhado = score[indices_embaralhados]

    # Ordenação estável por score decrescente: com os índices já embaralhados,
    # empates de score ficam na ordem (aleatória) do embaralhamento.
    ordem_estavel = np.argsort(-score_embaralhado, kind="stable")
    top_idx = indices_embaralhados[ordem_estavel[:n_top]]

    total_positivos = y_true.sum()
    if total_positivos == 0:
        return 0.0
    return float(y_true[top_idx].sum() / total_positivos)


def lift_pr_auc(y_true, score) -> float:
    """PR-AUC dividida pela taxa-base (1.0 = equivalente a um score aleatório)."""
    taxa_base = np.mean(y_true)
    if taxa_base == 0:
        return float("nan")
    return pr_auc(y_true, score) / taxa_base


def _testes_sanidade():
    y_true = np.array([0, 0, 1, 1])
    taxa_base = y_true.mean()  # 0.5

    # Score perfeito: ordena exatamente como o rótulo
    score_perfeito = np.array([0.1, 0.2, 0.8, 0.9])
    assert abs(pr_auc(y_true, score_perfeito) - 1.0) < 1e-9, "pr_auc do score perfeito deveria ser 1.0"

    recall, limiar, precisao = recall_com_piso_precisao(y_true, score_perfeito, piso=1.0)
    assert recall == 1.0, "com score perfeito, piso de precisao=1.0 deveria permitir recall=1.0"

    assert captura_top_k(y_true, score_perfeito, k=50) == 1.0, (
        "score perfeito: top 50% deveria capturar 100% dos positivos"
    )

    # Score constante (sem poder discriminativo) -> PR-AUC == taxa-base, lift == 1.0
    score_constante = np.array([0.5, 0.5, 0.5, 0.5])
    assert abs(pr_auc(y_true, score_constante) - taxa_base) < 1e-9, (
        "pr_auc de score constante deveria ser igual a taxa-base"
    )
    assert abs(lift_pr_auc(y_true, score_constante) - 1.0) < 1e-9, (
        "lift de score constante deveria ser 1.0"
    )

    # Score invertido: alto para negativo, baixo para positivo -> pior que aleatório
    score_invertido = np.array([0.9, 0.8, 0.2, 0.1])
    assert pr_auc(y_true, score_invertido) < taxa_base, (
        "pr_auc de score invertido deveria ser pior que a taxa-base"
    )

    # Score aleatório com muitos pontos e taxa-base baixa: PR-AUC e captura top 10%
    # devem ficar próximas da taxa-base, dentro de uma tolerância razoável.
    rng = np.random.default_rng(42)
    n_grande = 20000
    y_grande = (rng.random(n_grande) < 0.10).astype(int)
    score_aleatorio = rng.random(n_grande)
    taxa_base_grande = y_grande.mean()

    pr_auc_aleatorio = pr_auc(y_grande, score_aleatorio)
    assert abs(pr_auc_aleatorio - taxa_base_grande) < 0.02, (
        f"PR-AUC de score aleatorio ({pr_auc_aleatorio:.4f}) deveria estar perto "
        f"da taxa-base ({taxa_base_grande:.4f})"
    )

    captura_10_aleatorio = captura_top_k(y_grande, score_aleatorio, k=10)
    assert abs(captura_10_aleatorio - 0.10) < 0.02, (
        f"captura top 10% de score aleatorio ({captura_10_aleatorio:.4f}) deveria "
        f"estar perto de 10%"
    )

    # Score constante com muitos pontos: captura no top k% deve ser ~k% (empates
    # resolvidos aleatoriamente, então o top k% é uma amostra aleatória da base)
    score_constante_grande = np.full(n_grande, 0.5)
    for k in [5, 10, 20]:
        captura_k = captura_top_k(y_grande, score_constante_grande, k=k)
        assert abs(captura_k - k / 100) < 0.02, (
            f"captura top {k}% de score constante ({captura_k:.4f}) deveria estar "
            f"perto de {k}%"
        )

    print("Todos os testes de sanidade de avaliacao.py passaram.")


if __name__ == "__main__":
    _testes_sanidade()
