"""Implementações das técnicas do livro Aprendizado de Mundo Aberto em Poços de Petróleo (Capítulos 3 a 14).

Cada subpacote corresponde a uma técnica e traz o seu próprio README:

- ``comum``: carga do 3W Dataset 2.0 com o 3W Toolkit, partições, janelas e treino.
- ``cap04_metricas``: métricas de avaliação, SoftED do 3W Toolkit e intervalo de Wilson.
- ``cap05_redes``: autoencoders LSTM, VAE e DCN.
- ``cap06_novidade``: escores de novidade, agrupamento e índices internos.
- ``cap07_dual``: autoencoder do sistema dual, limiar mu + 3 sigma e níveis de risco.
- ``cap08_binarios``: ensemble de classificadores binários um-contra-todos com rejeição.
- ``cap09_mundo_aberto``: ciclo de mundo aberto (rejeitar, agrupar, refinar, promover).
- ``cap10_classe_escondida``: protocolo da classe escondida e índice de hidrato.
- ``cap11_segmentacao``: U-Net unidimensional e avaliação por IoU e SoftED.
- ``cap12_mahalanobis``: distância de Mahalanobis em espaços de representação.
- ``cap14_agente``: métricas, perfis e prompt da camada de linguagem.
"""

__version__ = "0.1.0"
