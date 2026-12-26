# Previsão de Atraso de Entregas

Projeto independente, sem vínculo com a Olist. Prevê, no momento da compra,
se um pedido que será entregue vai chegar atrasado, usando dados públicos do
Olist Brazilian E-Commerce. O modelo escolhido (Regressão Logística) supera
os baselines no teste de forma estatisticamente consistente, mas com
intervalo de confiança largo — não é uma promessa de precisão alta. No
teste, o Modelo A tem lift de 2,10 e captura 38,4% dos atrasos no top 20% de
risco (esperado ao acaso: 20%), com intervalo de confiança de 95% de 27,1% a
49,6%. O projeto segue seis fases: entendimento do negócio, entendimento dos dados,
preparação, modelagem, validação e apresentação.

![Curva de captura acumulada no teste: Modelo A, Modelo B, Baseline 3 e acaso](reports/figuras/02_curva_captura.png)

## Pergunta de negócio

Prever, no momento da compra, se um pedido que será efetivamente entregue vai
chegar depois da data estimada ao cliente.

- **Tipo de problema:** classificação binária.
- **Alvo:** `atrasou` = 1 se a data de entrega (normalizada por dia) for
  posterior à data estimada (normalizada por dia), senão 0.
- **Escopo:** só pedidos efetivamente entregues (com data de entrega
  preenchida) — pedidos com status diferente de entregue (cancelado,
  indisponível, em andamento) ou sem data de entrega ficam fora.
- **Usos possíveis:** priorizar intervenção (contato com o vendedor, revisão
  de rota, aviso antecipado ao cliente) nos pedidos de maior risco.

## Dados

- **Dataset:** Olist Brazilian E-Commerce Public Dataset.
- **Fonte:** https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
- **Autor/crédito:** Olist.
- **Licença:** CC BY-NC-SA 4.0.
- **Uso:** projeto de portfólio, de caráter não comercial. Dados e derivados
  seguem a licença CC BY-NC-SA 4.0.
- **Aviso:** os arquivos de dados (`data/`) não estão neste repositório.
  Baixe o dataset no Kaggle (link acima), extraia os CSVs e coloque-os em
  `data/raw/` antes de rodar os notebooks.

## Metodologia

**Escopo e alvo:** dos 99.441 pedidos do dataset, 96.470 entram no escopo
(pedidos efetivamente entregues) — 2.971 ficam fora (status diferente de
entregue, ou sem data de entrega). A taxa de atraso no escopo completo é de
6,77%.

**Regra anti-vazamento:** só entram como variável do modelo colunas
conhecidas no momento da compra. Datas pós-compra (aprovação, coleta,
entrega), o status final do pedido e qualquer dado de avaliação/review são
proibidos como feature — isso é verificado por uma checagem automática
(`validar_sem_vazamento`) rodada sobre os três conjuntos antes de qualquer
modelagem.

**Divisão temporal** (treino no passado, teste no período mais recente —
nunca embaralhada):

| Conjunto | Período | Pedidos | Taxa de atraso |
|---|---|---|---|
| Treino | 2016-09-01 a 2018-02-28 | 57.317 | 6,60% |
| Validação | 2018-03-01 a 2018-05-31 | 20.550 | 10,11% |
| Teste | 2018-06-01 a 2018-08-19 | 17.433 | 3,72% |

Pedidos com compra a partir de 2018-08-20 foram excluídos de todos os
conjuntos (extração do dataset provavelmente incompleta nessa cauda).

**Features:** agregações por pedido conhecidas na compra — valor e frete do
pedido, peso/volume estimado, categoria do item principal, forma de
pagamento, prazo estimado de entrega, hora/dia da semana da compra, distância
estimada entre vendedor e cliente, se vendedor e cliente estão no mesmo
estado, rota de estados, e histórico de pedidos anteriores do cliente (nunca
pedidos futuros).

**Baselines:** Baseline 1 (score constante, equivale a ordenar ao acaso);
Baseline 3 (taxa de atraso histórica por estado do cliente, calculada no
treino).

**Seleção de modelo:** Regressão Logística, HistGradientBoostingClassifier e
Random Forest foram comparados na validação (nunca com validação cruzada
embaralhada, que misturaria passado e futuro). Regra de escolha, registrada
**antes de abrir o teste**: quando a diferença entre dois modelos na validação
não passa do ruído (intervalo de confiança de 95% da diferença, por bootstrap
por blocos de semana, incluindo zero), vale o modelo mais simples e estável.
Pela regra, nenhum modelo mais complexo superou a Regressão Logística de
forma estatisticamente consistente — **a Regressão Logística foi o modelo
escolhido**.

**Avaliação final:** o conjunto de teste foi aberto **uma única vez**, depois
que o modelo, os hiperparâmetros e o plano de avaliação já estavam decididos
e registrados (`reports/decisao_modelo.md`). Dois modelos foram avaliados
lado a lado no teste, sem escolher entre eles depois do resultado: o Modelo A
(Regressão Logística reajustada em treino+validação) e o Modelo B (mesma
Regressão Logística, ajustada só no treino, como teste de sensibilidade).
Todos os intervalos de confiança são de **bootstrap por blocos de semana**
(1.000 reamostras, semente fixa), não por linha — porque as semanas, não os
pedidos individuais, são a unidade que varia de forma independente ao longo
do tempo.

## Resultados

No teste (17.433 pedidos, 649 atrasos, taxa-base 3,72%):

| Modelo/baseline | PR-AUC | Lift | Captura top 5% | Captura top 10% | Captura top 20% |
|---|---|---|---|---|---|
| Modelo A (LR, treino+validação) | 0,078 [0,056; 0,100] | 2,10 [1,62; 3,18] | 12,6% [9,9%; 20,6%] | 21,3% [16,7%; 34,4%] | 38,4% [27,1%; 49,6%] |
| Modelo B (LR, só treino) | 0,069 [0,050; 0,089] | 1,85 [1,44; 2,88] | 10,3% [7,9%; 18,3%] | 17,3% [12,6%; 28,6%] | 32,2% [24,4%; 44,6%] |
| Baseline 1 (score constante) | 0,037 | 1,00 | 4,2% | 8,8% | 17,7% |
| Baseline 3 (treino+validação) | 0,038 | 1,01 | 6,0% | 9,4% | 20,6% |
| Baseline 3 (só treino) | 0,042 | 1,12 | 6,9% | 10,5% | 20,8% |

As diferenças A−Baseline3, B−Baseline3 e A−B têm intervalo de confiança de
95% que **não inclui zero** — o modelo supera os baselines de forma
estatisticamente consistente no teste, ainda que com intervalo largo.

**Lift por mês (Modelo A):**

| Mês | Taxa-base | Atrasos | Lift | Captura top 20% dentro do mês |
|---|---|---|---|---|
| Junho/2018 | 1,16% | 71 | 6,46 | 54,9% |
| Julho/2018 | 3,38% | 208 | 2,10 | 39,9% |
| Agosto/2018 (até 19/08) | 7,14% | 370 | 1,29 | 20,8% |

Em agosto, o desempenho caiu ao nível do acaso (captura de 20,8% no top 20%
do mês, contra 20% esperado ao acaso) — causa não verificada.

**Figuras:**

![Taxa de atraso por semana em treino, validação e teste](reports/figuras/01_taxa_atraso_semanal.png)

![Lift e captura top 20%, com intervalo de confiança, para modelos e baselines](reports/figuras/03_metricas_teste_ic.png)

![Lift por mês no teste, Modelo A](reports/figuras/04_lift_por_mes.png)

## O que isso significa para o negócio

Em número de pedidos, usando o Modelo A no teste:

| Recorte sinalizado | Pedidos | Atrasos capturados (aprox.) | Precisão (% dos sinalizados que atrasaram) |
|---|---|---|---|
| Top 5% | 872 | ~82 | 9,4% |
| Top 10% | 1.744 | ~138 | 7,9% |
| Top 20% | 3.487 | ~249 | 7,1% |

*(Precisão calculada a partir da captura: captura × 649 atrasos reais do
teste, dividido pelo número de pedidos sinalizados em cada recorte.)*

**Mais de 90% dos pedidos sinalizados não atrasam**, em qualquer um desses
recortes. O modelo supera o acaso de forma estatisticamente consistente, mas
com intervalo de confiança largo — não é uma promessa de precisão alta.

O custo de um falso alarme (contatar ou intervir num pedido que não ia
atrasar) não é conhecido neste projeto. Por isso, o desempenho mínimo
aceitável para usar o modelo em produção — que recorte de topo vale a pena
sinalizar, dado esse custo — **precisa ser definido junto com a operação**,
não só com a métrica estatística.

## Limitações

- As taxas-base de treino (6,60%), validação (10,11%) e teste (3,72%) são
  diferentes — os três conjuntos não são amostras da mesma distribuição.
- A validação tem muito mais pedidos com prazo estimado curto que o treino
  (19,6% no decil de menor prazo, contra 10,3% no treino), e a relação entre
  prazo estimado e atraso muda de forma entre os dois conjuntos.
- O escopo exclui pedidos que nunca chegaram a ser entregues (cerca de 3% do
  total).
- A validação inclui o pico de março/2018 (taxa de atraso de ~19%), o que
  pode ter influenciado a escolha de modelo feita nesse conjunto.
- O teste tem só 649 atrasos no total, e junho/2018 sozinho tem apenas 71 —
  qualquer métrica recortada por mês ou região tem incerteza considerável.
- BA e ES têm taxa de atraso persistentemente alta (uma parte estrutural que
  o modelo capta); o choque mais claro e temporário foi o do RJ em
  fevereiro/março de 2018. Hipóteses sobre as causas desses padrões
  regionais **não foram verificadas** nos dados deste projeto.
- Em agosto/2018 (até 19/08), o desempenho do modelo caiu ao nível do acaso
  (captura top 20% de 20,8%, contra 20% esperado ao acaso) — causa não
  verificada.

## Próximos passos

- Testar uma feature de taxa recente de atraso por rota, calculada só com
  pedidos já entregues **antes** da data de compra (sem vazamento de
  futuro), para capturar os padrões regionais que hoje o modelo não vê.
- Monitorar a degradação do modelo ao longo do tempo (re-treino e
  comparação periódica contra um novo período de teste), dado que o contexto
  operacional já mudou uma vez dentro dos dados disponíveis.
- Avaliar um ensemble entre a Regressão Logística e o HistGradientBoosting:
  na validação, Regressão Logística, HistGradientBoosting e Random Forest
  ficaram empatados dentro do ruído estatístico — o ganho sugestivo (não
  conclusivo) observado veio das variáveis de localização dentro do próprio
  HistGradientBoosting, não do HistGradientBoosting sobre a Regressão
  Logística.

## Como rodar

1. Crie e ative um ambiente virtual com Python 3.12.
2. Instale as dependências: `pip install -r requirements.txt`.
3. Baixe o dataset Olist no Kaggle (link na seção Dados) e coloque os CSVs em
   `data/raw/`.
4. Rode os notebooks em `notebooks/`, nesta ordem:
   1. `01_entendimento_dados.ipynb` — entendimento dos dados e decisão da
      divisão temporal.
   2. `02_preparacao_dados.ipynb` — gera `data/processed/treino.parquet`,
      `data/processed/validacao.parquet` e `data/processed/teste.parquet` a
      partir de `src/preparar_dados.py`.
   3. `03_modelagem.ipynb` — baselines, modelos candidatos, diagnóstico e
      decisão do modelo (usa `src/preprocessamento.py` e `src/avaliacao.py`).
   4. `04_avaliacao_final.ipynb` — avaliação única no teste.
   5. `05_figuras.ipynb` — gera as figuras de `reports/figuras/`.

## Estrutura do repositório

```
├── data/
│   ├── raw/            # CSVs originais do Olist (não incluídos)
│   └── processed/      # treino/validação/teste em Parquet (gerados)
├── notebooks/          # 01 a 05, na ordem de execução
├── src/
│   ├── preparar_dados.py     # escopo, alvo, features, divisão temporal
│   ├── preprocessamento.py   # categorias raras, imputação, derivadas
│   └── avaliacao.py          # métricas (PR-AUC, lift, captura top-k)
├── reports/
│   ├── plano_fase4.md        # plano de modelagem, registrado antes de rodar
│   ├── achados_fase4.md      # diagnóstico de features e qualidade
│   ├── decisao_modelo.md     # regra de escolha e plano da avaliação final
│   ├── resultados_fase5.md   # resultados do teste (aberto uma única vez)
│   └── figuras/              # gráficos finais (PNG)
└── requirements.txt
```

## Créditos e licença dos dados

Dataset: **Olist Brazilian E-Commerce Public Dataset**, por Olist
(https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licenciado sob
**CC BY-NC-SA 4.0**. Uso deste projeto: portfólio, não comercial. Os dados
brutos e processados não estão incluídos neste repositório.

Código sob licença MIT. Os dados da Olist seguem a licença própria CC BY-NC-SA 4.0.
