# Ensemble binário um-contra-todos com rejeição (Capítulo 8)

Um classificador binário LSTM por classe, com subamostragem da classe negativa, partição temporal 80/20, busca aleatória de hiperparâmetros e rejeição quando nenhum escore passa de tau. Inclui a linha de base OCSVM no espaço bruto.

- **Seção do livro:** Uma mudança de pergunta; Metodologia
- **Arquivo:** `cap08_binarios/binarios.py`
- **Como rodar:** `PYTHONPATH=implementacoes python implementacoes/exemplos/cap08_binarios.py --dataset CAMINHO`

## O que difere do livro

- O livro usa 100 combinações de busca aleatória por classe; `busca_aleatoria` aceita esse valor, mas leva horas em CPU.
