# Detector por autoencoder do sistema dual (Capítulo 7)

Autoencoder LSTM 16-4 com perda SMAPE, ruído de até 0,5 %, limiar mu + 3 sigma e três níveis de risco. Usa as colunas de estado de válvula do 3W 2.0 para reiniciar o treino a cada manobra. O livro usou dados de operador; aqui roda sobre o 3W.

- **Seção do livro:** O detector por autoencoder
- **Arquivo:** `cap07_dual/dual.py`
- **Como rodar:** `PYTHONPATH=implementacoes python implementacoes/exemplos/cap07_dual.py --dataset CAMINHO`

## O que difere do livro

- O livro aplicou o detector a dados de um operador, que não são públicos; os números do Capítulo 7 não se reproduzem no 3W. O módulo mostra o método.
- Os cinco sensores do sistema original raramente estão completos no 3W; o exemplo cai para os quatro sensores do livro quando não acha eventos com os cinco.
