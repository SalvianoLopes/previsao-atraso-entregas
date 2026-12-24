# Previsão de Atraso de Entregas

## Objetivo de negócio

Prever, no momento da compra, se uma entrega vai atrasar em relação
ao prazo estimado ao cliente. O modelo apoia a decisão de intervir antes do
atraso acontecer (ex.: priorizar contato com o vendedor, revisar a rota
ou alertar o cliente), em vez de só constatar o atraso depois do fato.

- **Tipo de problema:** classificação binária
- **Alvo:** `atrasou` = 1 se `order_delivered_customer_date` >
  `order_estimated_delivery_date`, senão 0
- **Decisão apoiada:** no momento da compra, priorização de intervenção em
  pedidos com risco alto de atraso

## Dados

- **Dataset:** Olist Brazilian E-Commerce Public Dataset
- **Fonte:** https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
- **Autor/crédito:** Olist
- **Licença:** CC BY-NC-SA 4.0
- **Uso:** projeto de portfólio, de caráter não comercial. Dados e derivados
  seguem a licença CC BY-NC-SA 4.0.
- **Aviso:** os arquivos de dados (`data/`) não estão neste repositório —
  baixe o dataset diretamente no Kaggle e coloque os CSVs em `data/raw/`
  antes de rodar os notebooks.

## Metodologia

_(a preencher conforme o projeto avança pelas fases: entendimento dos dados,
preparação, modelagem e validação)_

## Resultados

_(a preencher ao final da fase de validação, com as métricas reais obtidas)_

## Limitações

_(a preencher)_

## Como rodar

1. Baixe o dataset do Kaggle (link acima) e extraia os CSVs em `data/raw/`.
2. Crie o ambiente virtual e instale as dependências de `requirements.txt`.
3. Rode os notebooks em `notebooks/` na ordem numerada.
