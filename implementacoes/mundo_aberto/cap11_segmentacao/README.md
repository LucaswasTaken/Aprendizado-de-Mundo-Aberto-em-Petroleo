# Segmentação com U-Net unidimensional (Capítulo 11)

U-Net 1-D por sensor (32 e 64 filtros, gargalo de 128, atalhos), janelas de 200 passos com deslizamento de 100 a cada 5 s, combinação das máscaras e avaliação por acurácia, IoU e detecção antecipada.

- **Seção do livro:** A U-Net unidimensional
- **Arquivo:** `cap11_segmentacao/unet.py`
- **Como rodar:** `PYTHONPATH=implementacoes python implementacoes/exemplos/cap11_segmentacao.py --dataset CAMINHO`

## O que difere do livro

- O livro também avalia por SoftED; aqui isso está pendente (veja "Pendências" no README de `implementacoes/`).
- A tolerância da detecção antecipada é dada em amostras. Com uma amostra a cada 5 s, os 1000 s do livro correspondem a k = 200.
- O livro aplica remoção de ruído por ondaletas antes da U-Net; o módulo não aplica, e o `WaveletFeatures` do toolkit pode ser usado para isso.
