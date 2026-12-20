"""Redes profundas: autoencoder LSTM, autoencoder variacional e DCN (Capítulo 5).

As mesmas peças servem aos capítulos 7, 9 e 12, que mudam só as dimensões. As
camadas LSTM do PyTorch usam ``tanh`` internamente; onde o livro usou ReLU nas LSTM
do Keras (capítulo 7), o resultado pode diferir um pouco.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F


class PilhaLSTM(nn.Module):
    """LSTMs empilhadas; devolve a sequência inteira e o último estado oculto."""

    def __init__(self, entrada: int, unidades: Sequence[int]):
        super().__init__()
        dims = [entrada, *unidades]
        self.camadas = nn.ModuleList(nn.LSTM(a, b, batch_first=True) for a, b in zip(dims, dims[1:]))

    def forward(self, x):
        h = None
        for lstm in self.camadas:
            x, (h, _) = lstm(x)
        return x, h[-1]


class AutoencoderLSTM(nn.Module):
    """Codificador LSTM, latente denso e decodificador LSTM espelhado.

    Capítulo 7: ``unidades=(16, 4)``, ``latente=None`` (o último estado de 4 unidades
    é o latente), ``passos=500``, 5 sensores. Capítulo 9: ``unidades=(32, 8)``,
    ``latente=16``, ``passos=200``, 4 sensores. Capítulo 12: ``unidades=(256, 128)``,
    ``latente=128``.
    """

    def __init__(
        self,
        passos: int,
        sensores: int,
        unidades: Sequence[int] = (32, 8),
        latente: int | None = 16,
        saida_sigmoide: bool = False,
    ):
        super().__init__()
        self.passos = passos
        self.codificador = PilhaLSTM(sensores, unidades)
        dim = unidades[-1]
        self.para_latente = nn.Linear(dim, latente) if latente else nn.Identity()
        self.dim_latente = latente or dim
        # com latente denso, o decodificador espelha todas as LSTM (cap. 9: 8 -> 32);
        # sem ele, a última LSTM do codificador já é o gargalo (cap. 7: só LSTM 16)
        espelho = list(reversed(unidades if latente else unidades[:-1])) or [unidades[0]]
        self.decodificador = PilhaLSTM(self.dim_latente, espelho)
        self.saida = nn.Linear(unidades[0], sensores)
        self.saida_sigmoide = saida_sigmoide

    def codificar(self, x):
        _, h = self.codificador(x)
        return self.para_latente(h)

    def decodificar(self, z):
        repetido = z.unsqueeze(1).repeat(1, self.passos, 1)  # RepeatVector
        seq, _ = self.decodificador(repetido)
        y = self.saida(seq)  # TimeDistributed(Dense)
        return torch.sigmoid(y) if self.saida_sigmoide else y

    def forward(self, x):
        return self.decodificar(self.codificar(x))


class AutoencoderVariacional(AutoencoderLSTM):
    """VAE (Kingma e Welling, 2014): o codificador devolve média e log-variância."""

    def __init__(self, passos, sensores, unidades=(32, 8), latente=16, beta: float = 1.0):
        super().__init__(passos, sensores, unidades, latente)
        self.para_latente = nn.Linear(unidades[-1], 2 * latente)
        self.beta = beta
        self._kl = torch.tensor(0.0)

    def codificar(self, x):
        _, h = self.codificador(x)
        media, logvar = self.para_latente(h).chunk(2, dim=-1)
        return media, logvar

    def forward(self, x):
        media, logvar = self.codificar(x)
        z = media + torch.randn_like(media) * torch.exp(0.5 * logvar) if self.training else media
        self._kl = -0.5 * torch.mean(torch.sum(1 + logvar - media**2 - logvar.exp(), dim=-1))
        return self.decodificar(z)

    def perda(self, x_hat, x):
        """Reconstrução mais ``beta`` vezes a divergência KL (equação do capítulo 5)."""
        return F.mse_loss(x_hat, x) + self.beta * self._kl

    def latente(self, x):
        return self.codificar(x)[0]


class RedeAgrupamentoProfundo(AutoencoderLSTM):
    """DCN (Yang et al., 2017): reconstrução mais termo de K-médias no latente."""

    def __init__(self, passos, sensores, unidades=(32, 8), latente=16, k: int = 9, lam: float = 0.1):
        super().__init__(passos, sensores, unidades, latente)
        self.centroides = nn.Parameter(torch.randn(k, latente), requires_grad=False)
        self.lam = lam
        self._z = None

    def forward(self, x):
        self._z = self.codificar(x)
        return self.decodificar(self._z)

    def perda(self, x_hat, x):
        d = torch.cdist(self._z, self.centroides) ** 2
        return F.mse_loss(x_hat, x) + self.lam * d.min(dim=1).values.mean()

    @torch.no_grad()
    def atualizar_centroides(self, z: np.ndarray) -> None:
        """Passo de K-médias sobre os latentes da época (alternado com o gradiente)."""
        from sklearn.cluster import KMeans

        km = KMeans(len(self.centroides), n_init=4, random_state=0).fit(z)
        self.centroides.copy_(torch.as_tensor(km.cluster_centers_, dtype=torch.float32))


class ClassificadorLSTM(nn.Module):
    """LSTM seguida de camadas densas; ``saidas=1`` dá um classificador binário.

    ``penultima`` é a dimensão da camada antes da saída, cujo vetor é o "latente do
    multiclasse" do capítulo 12 (64 dimensões no livro).
    """

    def __init__(self, sensores: int, unidades: int = 64, densa: int = 64, penultima: int | None = None,
                 dropout: float = 0.3, saidas: int = 1):
        super().__init__()
        self.lstm = nn.LSTM(sensores, unidades, batch_first=True)
        camadas = [nn.Dropout(dropout), nn.Linear(unidades, densa), nn.ReLU()]
        if penultima:
            camadas += [nn.Linear(densa, penultima), nn.ReLU()]
        self.corpo = nn.Sequential(*camadas)
        self.cabeca = nn.Linear(penultima or densa, saidas)
        self.saidas = saidas

    def representar(self, x):
        _, (h, _) = self.lstm(x)
        return self.corpo(h[-1])

    def forward(self, x):
        y = self.cabeca(self.representar(x))
        return torch.sigmoid(y).squeeze(-1) if self.saidas == 1 else y


@torch.no_grad()
def extrair_latente(modelo: nn.Module, x: np.ndarray, lote: int = 512) -> np.ndarray:
    """Latente de um autoencoder (ou penúltima camada de um classificador)."""
    from ..comum.treino import dispositivo

    disp = dispositivo()
    modelo.to(disp).eval()
    fn = (
        modelo.latente if hasattr(modelo, "latente")
        else modelo.representar if hasattr(modelo, "representar")
        else modelo.codificar
    )
    partes = [fn(torch.as_tensor(x[i : i + lote], dtype=torch.float32, device=disp)).cpu().numpy()
              for i in range(0, len(x), lote)]
    return np.concatenate(partes) if partes else np.empty((0,))
