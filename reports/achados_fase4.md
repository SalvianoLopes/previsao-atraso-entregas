# Achados da Fase 4 — Diagnóstico (antes da modelagem)

**Ressalva geral:** qualquer causa apontada abaixo é hipótese não verificada nos
dados deste projeto, não conclusão. Os números são agregados reais; a
interpretação do "porquê" não foi testada.

## 1. Sem sinal de vazamento nas features numéricas

Nenhuma feature numérica isolada teve AUC acima de 0,80 ou abaixo de 0,20 no
treino. As mais discriminativas:
- `distancia_vendedor_cliente_km`: 0,577 (treino) / 0,647 (validação)
- `freight_total`: 0,578 (treino) / 0,591 (validação)
- `mesmo_estado`: 0,432 (treino) / 0,385 (validação) — abaixo de 0,5, ou seja,
  mesmo estado associa a *menos* risco.

`peso_incompleto` e `volume_incompleto` são constantes na validação (por isso o
AUC de validação delas deu `NaN` no diagnóstico).

## 2. `prazo_estimado_dias`: relação em U invertido, sem poder discriminativo global

A taxa de atraso por decil de `prazo_estimado_dias` (cortes do treino) não é
monotônica — sobe e desce:
- Treino: platô de 6-8% entre 16 e 31 dias; pontas baixas (4,7% abaixo de 16
  dias, 4,1% acima de 35 dias).
- Validação: pico de 17,5% na faixa de 20-22 dias; pontas mais baixas (5,9% e
  5,1%).

O AUC global da feature é ~0,50 (sem poder discriminativo linear), e o sinal
escolhido para os Baselines 2/2b foi, na prática, arbitrário — o AUC no treino
(0,4994) está a um triz de 0,5 em qualquer direção.

Além disso, a validação tem muito mais pedidos com prazo curto que o treino:
19,6% no primeiro decil contra 10,3% no treino — mudança de composição entre
os dois conjuntos, não só de taxa de atraso.

## 3. Estabilidade mensal desigual entre features

O AUC mensal de `distancia_vendedor_cliente_km`, `freight_total` e
`price_total` fica estável, acima de 0,5, desde setembro/2017. Já o AUC de
`prazo_estimado_dias` troca de lado mês a mês (0,37 em maio/2017, 0,60 em
março/2017, 0,40 em maio/2018) — não tem direção consistente ao longo do
tempo.

## 4. Taxa de atraso por mês x estado de destino: choques concentrados

- RJ: 13% em jan/2018, sobe para 34% em fev e mar/2018, cai para 4,8% em
  abr/2018.
- SP e MG sobem em março/2018 e voltam a cair nos meses seguintes.
- BA e ES sobem e **não voltam** ao nível anterior: BA fica entre ~19% e 31%,
  ES chega a 41% em março/2018 e se estabiliza em torno de ~16% depois.
- Fevereiro/2018 pertence ao conjunto de **treino** (não à validação).

## 5a. Dois regimes dentro de maio/2018 na validação

Na validação, os pedidos por semana caem de 1.805 (semana de 14/05) para 941
(21/05) e para 561 em só 4 dias (28/05 a 01/06). No mesmo intervalo, a taxa de
atraso cai de ~12% para ~4% e depois para ~0,2% — dois regimes bem diferentes
dentro do mesmo mês. **Causa não verificada**: hipótese possível é a greve dos
caminhoneiros no Brasil em maio/2018, mas isso não foi checado nos dados deste
projeto.

## 6. Importância por grupo (Regressão Logística, validação)

Queda de PR-AUC ao embaralhar cada grupo de variáveis (10 repetições):
localização 0,125, prazo 0,069, frete/preço/peso/volume 0,019, demais 0,016,
cliente 0,000, tempo/pagamento -0,001. Localização e prazo dominam o pouco
poder preditivo que o modelo tem; cliente e tempo/pagamento não ajudam.

## 7. O top 20% sinalizado concentra em poucos estados e ignora outros

O recorte "sinalizar os 20% de maior score" na validação:
- **Concentra**: BA (73% dos pedidos sinalizados, recall 90%), SC (64%,
  recall 88%), ES (49%, recall 67%), RJ (47%, recall 81%).
- **Ignora**: SP (3% sinalizados, recall 10%), MG (1%, recall 4%), PR (2%,
  recall 4%) — esses três estados somam **807 dos 2.077 atrasos da
  validação**, dos quais só **62 (7,7%) são capturados**.

## 8. Perfil dos atrasos não capturados

1.105 dos 2.077 atrasos da validação (53%) não são capturados pelo top 20%, e
o perfil deles se parece mais com pedidos pontuais (não atrasados) do que com
os atrasos capturados: mediana de distância 455 km (contra 389 km nos
pontuais e 823 km nos capturados); 32% no mesmo estado (contra 41% nos
pontuais). Ou seja, boa parte do atraso não capturado não tem o "sinal de
distância/estado distante" que o modelo aprendeu a usar.

## 9. Precisão do top 20% varia por mês, mas a taxa-base varia mais

- Março: precisão 37% (taxa-base do mês 19%).
- Abril: precisão 14,3% (taxa-base 4,5%).
- Maio: precisão 14,6% (taxa-base 6,6%).

O lift (precisão/taxa-base) fica mais estável que a precisão bruta — reforça
por que a métrica principal deve ser relativa à taxa-base, não a precisão
isolada.

## 10. Recall por decil de prazo_estimado_dias: baixo nas pontas

Recall de 13% até 16 dias de prazo estimado, subindo para 41%-65% na faixa
intermediária, e caindo de novo para 24% acima de 35 dias — o modelo captura
melhor o "meio" da distribuição de prazo, não as pontas.

## 11. Coeficientes individuais da LR não devem ser interpretados

Os 10 maiores coeficientes (positivos e negativos) vêm, em grande parte, de
categorias raras e instáveis — por exemplo, `payment_type_principal_outras`
tem coeficiente alto mas vem de só 1 pedido no treino. Coeficiente alto aqui
reflete ruído de amostra pequena, não importância real; para interpretação,
valem a importância por permutação (achados 6-7), não os coeficientes brutos.

## 5. Conclusão do diagnóstico

O atraso parece dominado por choques concentrados em mês e região que não são
observáveis no momento da compra — isso limita o teto de desempenho que
qualquer modelo pode atingir com as features disponíveis hoje. Não há, até
aqui, evidência de vazamento de dados; o limite parece ser de informação
disponível, não de erro no pipeline.
