"""Laço de treino em PyTorch comum aos modelos do livro (Capítulo 5 e Apêndice D).

O livro foi escrito com Keras sobre TensorFlow; aqui os modelos estão em PyTorch, que
já é dependência do 3W Toolkit. O laço tem Adam, lotes, parada antecipada e semente
fixa, como descrito no Apêndice D.
"""

from __future__ import annotations

import random
from typing import Callable

import numpy as np
import torch
from torch import nn


def fixar_semente(semente: int = 42) -> None:
    random.seed(semente)
    np.random.seed(semente)
    torch.manual_seed(semente)


def dispositivo() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def treinar(
    modelo: nn.Module,
    x: np.ndarray,
    y: np.ndarray | None,
    perda: Callable[[torch.Tensor, torch.Tensor], torch.Tensor],
    epocas: int = 25,
    lote: int = 64,
    taxa: float = 1e-3,
    paciencia: int | None = 5,
    validacao: float = 0.1,
    semente: int = 42,
    verboso: bool = False,
) -> list[float]:
    """Treina ``modelo``; se ``y`` for None, o alvo é a própria entrada (autoencoder).

    Devolve o histórico da perda de validação (ou de treino, sem validação).
    """
    fixar_semente(semente)
    disp = dispositivo()
    modelo.to(disp)
    xt = torch.as_tensor(x, dtype=torch.float32)
    yt = xt if y is None else torch.as_tensor(y, dtype=torch.float32)
    n = len(xt)
    ordem = torch.randperm(n)
    n_val = int(n * validacao) if paciencia is not None and n >= 20 else 0
    idx_val, idx_tr = ordem[:n_val], ordem[n_val:]
    otim = torch.optim.Adam(modelo.parameters(), lr=taxa)
    historico, melhor, sem_melhora, melhor_estado = [], float("inf"), 0, None
    for epoca in range(epocas):
        modelo.train()
        perm = idx_tr[torch.randperm(len(idx_tr))]
        soma = 0.0
        for i in range(0, len(perm), lote):
            b = perm[i : i + lote]
            xb, yb = xt[b].to(disp), yt[b].to(disp)
            otim.zero_grad()
            l = perda(modelo(xb), yb)
            l.backward()
            nn.utils.clip_grad_norm_(modelo.parameters(), 1.0)
            otim.step()
            soma += l.item() * len(b)
        atual = soma / max(len(perm), 1)
        if n_val:
            modelo.eval()
            with torch.no_grad():
                atual = perda(modelo(xt[idx_val].to(disp)), yt[idx_val].to(disp)).item()
        historico.append(atual)
        if verboso:
            print(f"época {epoca + 1}: perda {atual:.5f}")
        if paciencia is not None:
            if atual < melhor - 1e-6:
                melhor, sem_melhora = atual, 0
                melhor_estado = {k: v.detach().clone() for k, v in modelo.state_dict().items()}
            else:
                sem_melhora += 1
                if sem_melhora >= paciencia:
                    break
    if melhor_estado is not None:
        modelo.load_state_dict(melhor_estado)
    modelo.eval()
    return historico


@torch.no_grad()
def prever(modelo: nn.Module, x: np.ndarray, lote: int = 512) -> np.ndarray:
    """Aplica ``modelo`` em lotes e devolve um array NumPy."""
    disp = dispositivo()
    modelo.to(disp).eval()
    saidas = []
    for i in range(0, len(x), lote):
        xb = torch.as_tensor(x[i : i + lote], dtype=torch.float32, device=disp)
        saidas.append(modelo(xb).cpu().numpy())
    return np.concatenate(saidas) if saidas else np.empty((0,))
