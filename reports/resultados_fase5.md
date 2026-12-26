# Resultados da Fase 5 — Avaliação final no teste

**Teste aberto uma única vez**, conforme o plano definido em
`decisao_modelo.md` antes de ver qualquer resultado.

## Conjunto de teste

- 17.433 pedidos (2018-06-01 a 2018-08-19).
- 649 atrasos — taxa-base 3,72%.

## Métricas principais (bootstrap por blocos de semana, IC 95%)

**Modelo A (LR primária, ajustada em treino+validação):**
- PR-AUC: 0,078 [0,056; 0,100]
- Lift: 2,10 [1,62; 3,18]
- Captura top 5%: 12,6% [9,9%; 20,6%]
- Captura top 10%: 21,3% [16,7%; 34,4%]
- Captura top 20%: 38,4% [27,1%; 49,6%]

**Modelo B (LR de sensibilidade, ajustada só no treino):**
- PR-AUC: 0,069 [0,050; 0,089]
- Lift: 1,85 [1,44; 2,88]
- Captura top 5%: 10,3% [7,9%; 18,3%]
- Captura top 10%: 17,3% [12,6%; 28,6%]
- Captura top 20%: 32,2% [24,4%; 44,6%]

**Baseline 1 (score constante):** lift 1,00; captura top 5/10/20% = 4,2% /
8,8% / 17,7%.

**Baseline 3 (taxa histórica de atraso por estado):**
- Ajustada em treino+validação: lift 1,01, captura top 20% = 20,6%.
- Ajustada só no treino: lift 1,12, captura top 20% = 20,8%.

## Diferenças pareadas (IC 95%, bootstrap por blocos de semana)

- **A − Baseline 3:** PR-AUC +0,041 [0,025; 0,056]; captura top 20% +17,7 p.p.
  [10,4; 22,2].
- **B − Baseline 3 (treino):** PR-AUC +0,027 [0,013; 0,040]; captura top 20%
  +11,4 p.p. [6,6; 16,5].
- **A − B:** PR-AUC +0,009 [0,002; 0,016]; captura top 20% +6,2 p.p. [1,7; 9,5].

Em todos os três casos acima, o IC de 95% **não inclui zero** — as diferenças
são estatisticamente consistentes no teste.

## Desempenho por mês (Modelo A)

| Mês | Taxa-base | Atrasos | Lift | Captura top20 dentro do mês |
|---|---|---|---|---|
| Junho/2018 | 1,16% | 71 | 6,46 | 54,9% |
| Julho/2018 | 3,38% | 208 | 2,10 | 39,9% |
| Agosto/2018 (até 19/08) | 7,14% | 370 | 1,29 | 20,8% (equivale a acaso) |

Semanas de 30/07 e 06/08 concentram ~9% de taxa de atraso cada — picos
pontuais dentro do período de agosto.

## Limiares de precisão fixados na validação (Modelo B)

Os limiares absolutos de probabilidade escolhidos na validação **não se
transferem bem** ao teste, porque a taxa-base muda (10,1% na validação, 3,72%
no teste):

| Piso de precisão (validação) | Recall no teste | Precisão no teste |
|---|---|---|
| 15% | 86% | 5,3% |
| 20% | 59% | 6,0% |
| 30% | 20% | 6,4% |

## Em número de pedidos (Modelo A, captura × 649 positivos / pedidos sinalizados)

| Recorte | Pedidos sinalizados | Atrasos capturados (aprox.) | Taxa de acerto |
|---|---|---|---|
| Top 5% | 872 | ~82 | 9,4% |
| Top 10% | 1.744 | ~138 | 7,9% |
| Top 20% | 3.487 | ~249 | 7,1% |

## Achados

1. O modelo supera o acaso no teste, com intervalo de confiança fora de 1
   (lift) nas comparações com os baselines.
2. A tabela de risco histórico por estado (Baseline 3) **não se transferiu**
   do treino/validação para o teste — desempenho próximo do acaso (lift ~1,0
   a 1,1).
3. O desempenho do modelo vem majoritariamente de junho e julho; em agosto
   (até 19/08) o desempenho **equivale a acaso** — um choque nesse período,
   cuja causa não foi verificada nos dados.
4. **Mais de 90% dos pedidos sinalizados não atrasam**, em qualquer um dos
   recortes de topo (5%, 10% ou 20%) — a taxa de acerto fica entre 7% e 9,4%.
