# Ciclo de mundo aberto (Capítulo 9)

Latente de autoencoder, voto ponderado entre classificador binário e OCSVM por classe com rejeição em tau = 0,65, estimador de K por floresta aleatória com oito atributos, K-médias, refino pelo limiar adaptativo com salvaguarda de um terço e promoção a classe virtual.

- **Seção do livro:** As seis etapas
- **Arquivo:** `cap09_mundo_aberto/ciclo.py`
- **Como rodar:** `PYTHONPATH=implementacoes python implementacoes/exemplos/cap09_mundo_aberto.py --dataset CAMINHO`

## O que difere do livro

- Os atributos `avg_k` e `entropy_k` do estimador de K não estão definidos em detalhe no livro; as definições no código são uma reconstrução, marcada como tal.
- O estimador de K é treinado em dados sintéticos (`make_blobs`); sem ele, `estimar_k` usa a equação do livro, a média de `avg_k` e `entropy_k`.
