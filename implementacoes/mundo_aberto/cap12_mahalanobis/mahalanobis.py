"""Detecção de novidade por distância de Mahalanobis no espaço de representação (Capítulo 12).

Compara três espaços: o bruto (janela achatada, 200 passos x 4 variáveis), o latente
de um autoencoder (LSTM 256 -> 128 -> Dense 128) e a penúltima camada de um
classificador multiclasse (64 dimensões). Em cada espaço ajusta-se uma distribuição
por classe conhecida; o escore de uma janela é a menor distância de Mahalanobis às
classes, e o limiar é o percentil 95 desse escore nos dados conhecidos.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import torch

from ..cap05_redes import AutoencoderLSTM, ClassificadorLSTM, extrair_latente
from ..cap06_novidade import Mahalanobis, indices_internos
from ..comum import treinar


@dataclass
class DetectorMahalanobis:
    """Mahalanobis por classe com limiar no percentil 95 dos dados conhecidos."""

    percentil: float = 95.0
    lam: float = 1e-3
    modelos: dict = field(default_factory=dict)

    def ajustar(self, z: np.ndarray, y: np.ndarray) -> "DetectorMahalanobis":
        z = z.reshape(len(z), -1)
        for c in sorted(set(y.tolist())):
            self.modelos[c] = Mahalanobis(self.lam).ajustar(z[y == c])
        self.limiar = float(np.percentile(self.escore(z), self.percentil))
        return self

    def distancias(self, z: np.ndarray) -> np.ndarray:
        z = z.reshape(len(z), -1)
        return np.stack([m.distancia(z) for m in self.modelos.values()], axis=1)

    def escore(self, z: np.ndarray) -> np.ndarray:
        return self.distancias(z).min(1)

    def novidade(self, z: np.ndarray) -> np.ndarray:
        return self.escore(z) > self.limiar


def treinar_multiclasse(x: np.ndarray, y: np.ndarray, epocas: int = 25, **kw) -> ClassificadorLSTM:
    """Classificador multiclasse cuja penúltima camada (64) é o espaço do capítulo."""
    classes = sorted(set(y.tolist()))
    mapa = {c: i for i, c in enumerate(classes)}
    yi = np.array([mapa[c] for c in y], dtype=np.int64)
    modelo = ClassificadorLSTM(x.shape[2], kw.get("unidades", 128), 128, penultima=64, saidas=len(classes))
    perda = lambda saida, alvo: torch.nn.functional.cross_entropy(saida, alvo.long())
    treinar(modelo, x, yi, perda, epocas=epocas, lote=kw.get("lote", 64), paciencia=kw.get("paciencia", 5))
    modelo.classes_ = classes
    return modelo


def treinar_autoencoder(x: np.ndarray, epocas: int = 25, unidades=(256, 128), latente: int = 128) -> AutoencoderLSTM:
    modelo = AutoencoderLSTM(x.shape[1], x.shape[2], unidades, latente)
    treinar(modelo, x, None, torch.nn.functional.mse_loss, epocas=epocas, lote=64, paciencia=5)
    return modelo


def comparar_espacos(x_tr, y_tr, x_conhecido, x_novo, epocas: int = 25) -> dict:
    """Taxa de detecção de novidade e falso alarme em cada espaço.

    ``x_tr, y_tr``: janelas das classes conhecidas para treino. ``x_conhecido``:
    janelas de teste das classes conhecidas (mede falso alarme). ``x_novo``: janelas de
    uma classe que nenhum modelo viu (mede detecção). Também devolve os índices
    internos de cada espaço, como na tabela de qualidade do capítulo.
    """
    espacos = {
        "bruto": lambda a: a.reshape(len(a), -1),
    }
    ae = treinar_autoencoder(x_tr, epocas)
    espacos["latente_autoencoder"] = lambda a: extrair_latente(ae, a)
    mc = treinar_multiclasse(x_tr, y_tr, epocas)
    espacos["latente_multiclasse"] = lambda a: extrair_latente(mc, a)
    resultado = {}
    for nome, f in espacos.items():
        z_tr = f(x_tr)
        det = DetectorMahalanobis().ajustar(z_tr, y_tr)
        resultado[nome] = {
            "deteccao_novidade": float(det.novidade(f(x_novo)).mean()),
            "falso_alarme": float(det.novidade(f(x_conhecido)).mean()),
            **indices_internos(z_tr, y_tr),
        }
    return resultado
