"""Segmentação com U-Net 1-D (Capítulo 11) no 3W 2.0, avaliada por IoU e SoftED.

Treina uma U-Net por sensor em janelas de 200 passos (a cada 5 s) e avalia em eventos
de teste inteiros. Uso: python exemplos/cap11_segmentacao.py --dataset CAMINHO [--rapido]
"""

import numpy as np

from _comum import argumentos
from mundo_aberto.cap11_segmentacao import avaliar_segmentacao, combinar_sensores, segmentar_serie, treinar_unet
from mundo_aberto.comum import Escalonador, SENSORES_LIVRO, janelar, politica_do_livro

if __name__ == "__main__":
    a = argumentos(__doc__)
    classes = [1, 2, 8] if a.rapido else list(range(1, 10))
    eventos = politica_do_livro(a.dataset, classes, passo=5)
    eventos = [e for e in eventos if e.anomalo.any() and not e.anomalo.all()]
    rng = np.random.default_rng(42)
    rng.shuffle(eventos)
    if a.rapido:
        eventos = eventos[:12]
    corte = int(0.8 * len(eventos))
    treino, teste = eventos[:corte], eventos[corte:]
    esc = Escalonador("zscore").ajustar([e.sinal for e in treino])
    modelos = {}
    for s in SENSORES_LIVRO:
        xs, ms = [], []
        for e in treino:
            x, m = janelar(esc.transformar(e.sinal)[[s]], 200, 0.5, e.anomalo, "amostras")
            if len(x):
                xs.append(x); ms.append(m)
        modelos[s] = treinar_unet(np.concatenate(xs), np.concatenate(ms), epocas=2 if a.rapido else 40)
    for e in teste:
        sinal = esc.transformar(e.sinal)
        pred = combinar_sensores([segmentar_serie(modelos[s], sinal[[s]].to_numpy()) for s in SENSORES_LIVRO])
        r = avaliar_segmentacao(pred, e.anomalo, k=200)  # 200 amostras de 5 s = 1000 s
        print(e.arquivo, {k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()})
