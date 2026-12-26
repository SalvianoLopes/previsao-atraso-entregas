# Decisão do modelo — Fase 4

## Regra de escolha (definida ANTES de abrir o teste)

Quando a diferença entre dois modelos na validação não passa do ruído
(bootstrap por blocos de semana, com intervalo de confiança de 95% da
diferença incluindo zero), vale o modelo mais simples e estável.

## Modelo escolhido

**Regressão Logística, com todas as features.**

**Alternativa documentada:** HistGradientBoostingClassifier ajustado por
TimeSeriesSplit (`max_leaf_nodes=7`, `min_samples_leaf=300`, `max_iter=100`,
`learning_rate=0.05`, `l2_regularization=1.0`).

## Números do bootstrap que sustentam a decisão

- Regressão Logística (validação, bootstrap por blocos de semana, 1000
  reamostras): PR-AUC 0,234 [IC 95%: 0,159; 0,318]; lift 2,31 [2,05; 2,75];
  captura top 20% 46,8% [42,4%; 53,0%].
- Diferenças **HGB final (todas features) − Regressão Logística** e
  **Random Forest − Regressão Logística**: intervalo de confiança de 95% de
  todas as métricas principais (PR-AUC, lift) **inclui zero** — não há
  evidência de que algum dos modelos mais complexos supere a Regressão
  Logística na validação.
- Comparação de localização (**HGB todas features − HGB sem estado/rota**):
  PR-AUC +0,020 [IC 95%: -0,007; 0,042], captura top 10% +0,034 [0,001;
  0,055] — evidência **sugestiva, não conclusiva**, de que as variáveis de
  estado/rota ajudam algo no HGB, mas o intervalo da PR-AUC ainda cruza zero.

Pela regra definida acima, como as diferenças entre os modelos candidatos e a
Regressão Logística não passam do ruído amostral, escolhe-se o modelo mais
simples e estável: a Regressão Logística.

## Plano da Fase 5 (definido ANTES de abrir o teste)

**Modelo primário:** Regressão Logística, mesmos hiperparâmetros e
pré-processamento da Fase 4, mas **reajustados em treino+validação juntos**
(agrupamento de categorias raras, medianas de imputação e escalonamento
recalculados sobre o conjunto combinado).

**Modelo de sensibilidade:** a mesma Regressão Logística, mas ajustada **só
no treino** (como na Fase 4), para medir o quanto o reajuste em
treino+validação muda o resultado.

Os dois são avaliados **uma única vez** no teste e reportados lado a lado —
**sem escolher entre eles depois** de ver o resultado.

**Regra operacional:** sinalizar por ranking os **5%, 10% e 20%** de pedidos
com maior score, porque a taxa-base muda entre os períodos (10,1% na
validação, 3,72% no teste) — um limiar de probabilidade fixo não se traduz
igual entre os dois.

**Métricas a reportar:**
- PR-AUC e lift (PR-AUC / taxa-base do teste).
- Captura nos top 5%, 10% e 20%.
- Recall com piso de precisão como métrica **secundária**: limiar fixado na
  validação (nunca no teste), reportando a precisão resultante no teste.
- Desempenho por mês (junho, julho, agosto/2018), com a ressalva de que
  junho tem poucos positivos (~70) — ruído alto nesse recorte.
- Intervalo de confiança por bootstrap por blocos de semana (1000
  reamostras, semente 42).
- Comparação com **Baseline 1** (sempre não atrasa) e **Baseline 3** (taxa de
  atraso do treino por `customer_state`).

**Regra de disciplina:** nenhum ajuste de modelo, hiperparâmetro ou
pré-processamento depois de ver o resultado no teste.

Os Baselines 1 e 3 também serão reajustados em treino+validação, para a
comparação com o modelo primário ser justa.
