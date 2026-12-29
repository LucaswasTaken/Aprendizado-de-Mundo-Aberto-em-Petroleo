"""Segmentação de eventos com U-Net unidimensional (Capítulo 11).

Um modelo por sensor marca, amostra a amostra, o que é anômalo. A configuração segue
o Apêndice D: dois níveis de codificador (32 e 64 filtros, núcleo 5, BN, MaxPool 2,
Dropout 0,2), gargalo de 128 filtros, decodificador com conexões de atalho e saída
sigmoide com limiar 0,5. Janelas de 200 passos com deslizamento de 100, amostradas a
cada 5 s. A avaliação usa acurácia por amostra, IoU e o SoftED do 3W Toolkit sobre os
inícios dos segmentos, com a detecção antecipada medida à parte.
"""

from __future__ import annotations

import numpy as np
import torch
from torch import nn

from ..cap04_metricas import iou
from ..comum import prever, treinar


def _bloco(entrada: int, saida: int) -> nn.Sequential:
    camadas = []
    for i in range(2):
        camadas += [nn.Conv1d(entrada if i == 0 else saida, saida, 5, padding=2),
                    nn.BatchNorm1d(saida), nn.ReLU()]
    return nn.Sequential(*camadas)


class UNet1D(nn.Module):
    """U-Net 1-D; entrada ``(lote, passos, canais)`` e saída ``(lote, passos)`` em [0, 1].

    ``passos`` deve ser múltiplo de 4 (dois níveis de subamostragem por fator 2).
    """

    def __init__(self, canais: int = 1, filtros=(32, 64), gargalo: int = 128, dropout: float = 0.2):
        super().__init__()
        f1, f2 = filtros
        self.enc1, self.enc2 = _bloco(canais, f1), _bloco(f1, f2)
        self.pool, self.drop = nn.MaxPool1d(2), nn.Dropout(dropout)
        self.meio = _bloco(f2, gargalo)
        self.sobe = nn.Upsample(scale_factor=2)
        self.dec1, self.dec2 = _bloco(gargalo + f2, f2), _bloco(f2 + f1, f1)
        self.saida = nn.Conv1d(f1, 1, 1)

    def forward(self, x):
        x = x.transpose(1, 2)
        e1 = self.enc1(x)
        e2 = self.enc2(self.drop(self.pool(e1)))
        m = self.meio(self.drop(self.pool(e2)))
        d1 = self.dec1(torch.cat([self.sobe(m), e2], 1))
        d2 = self.dec2(torch.cat([self.sobe(d1), e1], 1))
        return torch.sigmoid(self.saida(d2)).squeeze(1)


def _bce(p, y):
    return nn.functional.binary_cross_entropy(p.clamp(1e-6, 1 - 1e-6), y)


def treinar_unet(x: np.ndarray, mascara: np.ndarray, epocas: int = 40, **kw) -> UNet1D:
    """Treina uma U-Net; ``x`` tem forma ``(n, passos, canais)`` e ``mascara`` ``(n, passos)``."""
    modelo = UNet1D(canais=x.shape[2])
    treinar(modelo, x, mascara.astype(np.float32), _bce, epocas=epocas, lote=kw.get("lote", 32),
            taxa=kw.get("taxa", 1e-3), paciencia=kw.get("paciencia", 5))
    return modelo


def segmentar_serie(modelo: UNet1D, serie: np.ndarray, passos: int = 200, limiar: float = 0.5) -> np.ndarray:
    """Máscara de uma série inteira, média das janelas sobrepostas (deslizamento de metade)."""
    serie = np.asarray(serie, np.float32)
    if serie.ndim == 1:
        serie = serie[:, None]
    n = len(serie)
    soma, conta = np.zeros(n), np.zeros(n)
    passo = passos // 2
    inicios = list(range(0, max(n - passos, 0) + 1, passo))
    if inicios and inicios[-1] + passos < n:
        inicios.append(n - passos)
    janelas = np.stack([serie[i : i + passos] for i in inicios]) if n >= passos else np.empty((0, passos, serie.shape[1]))
    if len(janelas):
        probs = prever(modelo, janelas)
        for i, p in zip(inicios, probs):
            soma[i : i + passos] += p
            conta[i : i + passos] += 1
    return (soma / np.maximum(conta, 1) > limiar).astype(np.int8)


def combinar_sensores(mascaras: list[np.ndarray], regra: str = "uniao") -> np.ndarray:
    """Junta as máscaras de cada sensor; o livro aplica a U-Net por sensor e combina depois."""
    m = np.stack(mascaras)
    return (m.max(0) if regra == "uniao" else (m.mean(0) >= 0.5)).astype(np.int8)


def avaliar_segmentacao(predita: np.ndarray, real: np.ndarray, k: float = 1000) -> dict:
    """Acurácia por amostra, IoU, SoftED (tolerância ``k`` em amostras) e detecção antecipada.

    Sem eventos anotados a revocação é 1, e sem detecções a precisão é 1
    (``zero_division=1``). Assim, precisão 0 com revocação 1, como no poço A3 do livro,
    indica uma série sem evento anotado.
    """
    from ..cap04_metricas.eventos import deteccao_antecipada, event_onsets, softed_evaluation

    # um evento que já começa ativo não tem início anotado; um alarme, sim
    ev, det = event_onsets(real), event_onsets(predita, include_initial=True)
    s = softed_evaluation(ev, det, k=k, zero_division=1.0)
    return {
        "acuracia": float(np.mean(predita == real)),
        "iou": iou(predita, real),
        "softed_precisao": s.precision,
        "softed_revocacao": s.recall,
        "softed_f1": s.f1,
        "deteccao_antecipada": deteccao_antecipada(ev, det, k),
        "eventos_anotados": int(ev.sum()),
        "deteccoes": int(det.sum()),
    }
