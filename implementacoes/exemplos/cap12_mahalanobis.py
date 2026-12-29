"""Mahalanobis em três espaços de representação (Capítulo 12) no 3W 2.0.

Uso: python exemplos/cap12_mahalanobis.py --dataset CAMINHO [--rapido]
"""

from _comum import argumentos
from mundo_aberto.cap12_mahalanobis import comparar_espacos
from mundo_aberto.comum import janelas_do_3w

ESCONDIDA = 8

if __name__ == "__main__":
    a = argumentos(__doc__)
    classes = [0, 1, 2, 5, 8] if a.rapido else list(range(10))
    xtr, ytr, xte, yte, _, _ = janelas_do_3w(a.dataset, classes, max_por_classe=5 if a.rapido else a.max_por_classe)
    conh_tr, conh_te = ytr != ESCONDIDA, yte != ESCONDIDA
    r = comparar_espacos(xtr[conh_tr], ytr[conh_tr], xte[conh_te], xte[~conh_te], epocas=2 if a.rapido else 25)
    for espaco, v in r.items():
        print(espaco, {k: round(x, 4) for k, x in v.items()})
