## Fase 4 — Modelagem (plano)

### Baselines
- Baseline 1 — "sempre não atrasa": acurácia ~93%, recall/F1/PR-AUC da classe
  "atrasou" = 0. Piso absoluto.
- Baseline 2 — regra simples (ex. prazo_estimado_dias abaixo de um limiar),
  ajustada só no treino. Piso "razoável".

### Pré-processamento (ajustado só no treino, aplicado a validação/teste)
- Imputação de peso_total_g/volume_total_cm3: mediana por categoria_principal
  (fallback: mediana geral).
- Imputação de distancia_vendedor_cliente_km: mediana por rota_estado (fallback:
  mediana geral).
- payment_type_principal/installments_max nulos: categoria "desconhecido"/mediana.
- Categorias raras em categoria_principal e rota_estado: agrupar em "outras"
  (limiar definido no treino).
- Encoding: One-Hot para variáveis categóricas sem ordem.

### Seleção de modelo: SEM validação cruzada embaralhada
cv=10 embaralhado mistura passado e futuro dentro do treino — não é usado aqui.
A escolha de modelo é feita comparando desempenho no conjunto de VALIDAÇÃO
(treinado só com o treino). Se for preciso ajustar hiperparâmetros, usar
TimeSeriesSplit (janela crescente) dentro do treino, nunca embaralhar.

### Modelos candidatos (ajustado à versão instalada, scikit-learn 1.10.0)
1. **Regressão logística** (referência) — exige imputação completa, padronização
   e log nas variáveis assimétricas (ex. price_total, freight_total,
   peso_total_g), tudo ajustado só no treino. class_weight="balanced" para o
   desbalanceamento.
2. **HistGradientBoostingClassifier** (principal) — aceita nulos nativamente e
   também aceita variáveis categóricas diretamente, sem precisar de imputação
   nem One-Hot nessas colunas.
3. **Random Forest** — aceita nulos na versão instalada; mantido como segundo
   candidato de árvore/ensemble. A árvore de decisão isolada foi removida do
   plano (redundante com Random Forest e HistGradientBoosting).

### Métricas
- Principal: PR-AUC, comparada à taxa-base de cada conjunto.
- Operacional: recall da classe "atrasou" com piso mínimo de precisão, limiar
  escolhido na VALIDAÇÃO, nunca no teste.
- **Métrica de negócio**: captura de atrasos reais dentro dos 5%, 10% e 20% de
  pedidos de maior risco previsto (ex. "dos pedidos atrasados de verdade, que
  fração está entre os 10% mais arriscados segundo o modelo?").

### Teste de sanidade de vazamento
AUC de cada feature isolada contra o alvo, só no treino. Qualquer feature com
AUC isolada acima de **0,80** é investigada antes de seguir (limiar reduzido de
0,90-0,95 para 0,80, mais conservador).

### Desempenho mensal
Reportado com intervalo de confiança (ex. bootstrap) ou com meses agrupados,
já que jun/2018 no teste tem só ~70 pedidos atrasados — amostra pequena demais
para taxa mensal isolada ser estável.

### Fronteira entre fases
Ajuste de hiperparâmetros (incluindo TimeSeriesSplit) pertence à Fase 4. A
Fase 5 é só avaliação final: aplicar o modelo e o limiar já decididos ao
conjunto de teste, uma única vez.

### Disciplina geral
random_state fixo em todos os splits/modelos que aceitam; teste usado uma
única vez, só na Fase 5.
