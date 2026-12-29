# SoftED e métricas de avaliação (Capítulo 4)

Métricas por amostra e SoftED do 3W Toolkit; SMAPE, intervalo de Wilson, IoU e acurácia top-k; detecção antecipada, medida à parte porque o SoftED é simétrico.

- **Seção do livro:** Avaliação de detecção de eventos
- **Arquivos:** `cap04_metricas/metricas.py` e `cap04_metricas/eventos.py` (SoftED)
- **Como rodar:** `PYTHONPATH=implementacoes python implementacoes/exemplos/cap04_softed.py`

## O que difere do livro

- O SoftED é o do 3W Toolkit (`softed_evaluation` e `event_onsets`, em `ThreeWToolkit.metrics`), que segue as equações de Salles et al. (2024), as mesmas do Capítulo 4. Ele precisa de uma versão do toolkit posterior à 3.4.1.
- `event_onsets` não marca início em uma série que já começa no evento, como as das classes 3 e 4 do 3W. Nas previsões, use `include_initial=True`: um alarme ativo desde a primeira amostra é uma detecção.
- O artigo não define a métrica para séries sem eventos ou sem detecções. O toolkit devolve 0 nesses casos, e `zero_division` muda esse valor. Com 1, sai a combinação do poço A3 no Capítulo 11, precisão 0 com revocação 1.
- O pacote Harbinger, em R, dos autores do SoftED, resolve de outro modo os casos em que vários eventos e detecções caem a menos de `k` uns dos outros: escolhe os pares que somam mais pontos, em vez de associar cada detecção ao evento mais próximo. Nesses casos a pontuação dele pode ser maior.
- O exemplo e os testes são casos controlados: mostram como a métrica pontua, e não medem os modelos do livro.
- `testes/test_softed.py` reproduz o exemplo numérico "SoftED em números" do Capítulo 4.
