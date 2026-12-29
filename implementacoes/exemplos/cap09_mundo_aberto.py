"""Ciclo de mundo aberto (Capítulo 9) no 3W 2.0, com uma classe escondida.

Treina o autoencoder e o reconhecedor sem a classe escondida, roda uma volta do
ciclo sobre janelas de teste e mostra quantas foram rejeitadas e promovidas.
Uso: python exemplos/cap09_mundo_aberto.py --dataset CAMINHO [--rapido]
"""

import numpy as np
import torch

from _comum import argumentos
from mundo_aberto.cap05_redes import AutoencoderLSTM, extrair_latente
from mundo_aberto.cap09_mundo_aberto import ReconhecedorLatente, ciclo_mundo_aberto
from mundo_aberto.comum import janelas_do_3w, treinar

ESCONDIDA = 8

if __name__ == "__main__":
    a = argumentos(__doc__)
    classes = [0, 1, 2, 5, 8] if a.rapido else list(range(10))
    xtr, ytr, xte, yte, _, _ = janelas_do_3w(a.dataset, classes, max_por_classe=5 if a.rapido else None)
    conh = ytr != ESCONDIDA
    ae = AutoencoderLSTM(xtr.shape[1], xtr.shape[2], (32, 8), 16)
    treinar(ae, xtr[conh], None, torch.nn.functional.mse_loss, epocas=3 if a.rapido else 50)
    z_tr, z_te = extrair_latente(ae, xtr[conh]), extrair_latente(ae, xte)
    rec = ReconhecedorLatente(epocas=5 if a.rapido else 30).treinar(z_tr, ytr[conh])
    pred, info = ciclo_mundo_aberto(rec, z_tr, ytr[conh], z_te[yte == ESCONDIDA])
    print(info)
    print("classes depois do ciclo:", rec.classes)
