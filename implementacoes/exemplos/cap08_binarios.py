"""Ensemble binário um-contra-todos com rejeição (Capítulo 8) no 3W 2.0.

Uso: python exemplos/cap08_binarios.py --dataset CAMINHO [--rapido]
"""

import numpy as np

from _comum import argumentos
from mundo_aberto.cap04_metricas import resumo_classificacao
from mundo_aberto.cap08_binarios import DESCONHECIDO, EnsembleBinario
from mundo_aberto.comum import janelas_do_3w

if __name__ == "__main__":
    a = argumentos(__doc__)
    classes = [0, 1, 2, 5, 6, 8] if a.rapido else list(range(10))
    xtr, ytr, xte, yte, _, _ = janelas_do_3w(a.dataset, classes, max_por_classe=5 if a.rapido else a.max_por_classe)
    ens = EnsembleBinario(epocas=3 if a.rapido else 25).treinar(xtr, ytr)
    pred = ens.prever(xte)
    print("rejeitadas:", float(np.mean(pred == DESCONHECIDO)))
    print(resumo_classificacao(yte, pred))
    for c in ens.classes:
        m = yte == c
        print(f"classe {c}: acerto {np.mean(pred[m] == c):.3f} em {m.sum()} janelas de teste")
