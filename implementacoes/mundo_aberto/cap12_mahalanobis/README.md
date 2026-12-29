# Mahalanobis no espaço de representação (Capítulo 12)

Mahalanobis por classe com limiar no percentil 95, comparado em três espaços: bruto, latente de autoencoder (LSTM 256-128, Dense 128) e penúltima camada de um multiclasse (64). Devolve detecção, falso alarme e índices internos de cada espaço.

- **Seção do livro:** A distância de Mahalanobis como escore; Três espaços em competição
- **Arquivo:** `cap12_mahalanobis/mahalanobis.py`
- **Como rodar:** `PYTHONPATH=implementacoes python implementacoes/exemplos/cap12_mahalanobis.py --dataset CAMINHO`

## O que difere do livro

- O escore é a menor distância de Mahalanobis às classes conhecidas, com uma distribuição por classe. O livro não detalha se usou uma distribuição por classe ou uma só; esta é a escolha do código.
