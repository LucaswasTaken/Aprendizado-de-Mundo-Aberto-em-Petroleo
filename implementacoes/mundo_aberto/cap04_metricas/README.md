# SoftED e métricas de avaliação (Capítulo 4)

Métricas por amostra do 3W Toolkit; SMAPE, intervalo de Wilson, IoU, acurácia top-k; SoftED (pertinência triangular, matriz de confusão suave) e detecção antecipada, medida à parte porque o SoftED é simétrico.

- **Seção do livro:** Avaliação de detecção de eventos
- **Arquivo:** `cap04_metricas/metricas.py`
- **Como rodar:** `PYTHONPATH=implementacoes python implementacoes/exemplos/cap04_softed.py`

## O que difere do livro

- O SoftED segue Salles et al. (2024). A implementação de referência dos autores está em R; a convenção para conjuntos vazios (sem eventos, revocação 1; sem detecções, precisão 1) é desta implementação e deve ser conferida ao comparar números.
- `testes/test_sinteticos.py` reproduz o exemplo numérico "SoftED em números" do Capítulo 4.
