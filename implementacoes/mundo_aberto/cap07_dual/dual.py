"""Detector por autoencoder do sistema dual (Capítulo 7).

O livro aplicou este detector a dados de um operador, que não são públicos. Aqui ele
roda sobre o 3W 2.0: o modelo aprende o trecho normal de um poço, mede o SMAPE de
reconstrução, alarma acima de ``mu + 3 sigma`` e converte o escore em três níveis de
risco. Como o 3W 2.0 traz o estado das válvulas (colunas ``ESTADO-*``), o reinício do
treino a cada manobra também pode ser exercitado.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import torch

from ..cap04_metricas import smape
from ..cap05_redes import AutoencoderLSTM
from ..comum import Escalonador, janelar, prever, treinar

#: Cinco sensores do 3W mais próximos dos cinco do sistema original.
SENSORES_DUAL = ["P-PDG", "P-TPT", "T-TPT", "P-MON-CKP", "T-JUS-CKP"]
#: Colunas de estado de válvula do 3W 2.0, usadas para detectar manobras.
COLUNAS_VALVULA = ["ESTADO-DHSV", "ESTADO-M1", "ESTADO-M2", "ESTADO-PXO", "ESTADO-SDV-GL",
                   "ESTADO-SDV-P", "ESTADO-W1", "ESTADO-W2", "ESTADO-XO"]


def perda_smape(x_hat: torch.Tensor, x: torch.Tensor, eps: float = 1e-6) -> torch.Tensor:
    """SMAPE como função de perda (capítulo 7), em fração e não em %."""
    return torch.mean(torch.abs(x_hat - x) / ((x.abs() + x_hat.abs()) / 2 + eps))


def nivel_de_risco(escore_pct: float) -> str:
    """Faixas do capítulo 7: baixo < 30 %, médio 30 a 70 %, alto > 70 % (de SMAPE).

    São regras de triagem do sistema original, não probabilidades; recalibre por poço.
    """
    return "baixo" if escore_pct < 30 else "medio" if escore_pct <= 70 else "alto"


def manobras(df: pd.DataFrame, colunas=COLUNAS_VALVULA) -> np.ndarray:
    """Índices em que algum estado de válvula muda (ponto de reinício do treino)."""
    presentes = [c for c in colunas if c in df.columns]
    if not presentes:
        return np.array([], dtype=int)
    estados = df[presentes].ffill().fillna(-1).to_numpy()
    return np.flatnonzero(np.any(np.diff(estados, axis=0) != 0, axis=1)) + 1


@dataclass
class DetectorDual:
    """Autoencoder LSTM 16 -> 4 -> RepeatVector -> LSTM 16 -> Dense, com perda SMAPE.

    Valores do Apêndice D: janela de 500 passos, 5 sensores, Min-Max, ruído de até
    0,5 %, Adam, lote de 100, 500 épocas e limiar ``mu + 3 sigma``. As LSTM do PyTorch
    usam ``tanh``; o sistema original usou ReLU no Keras.
    """

    passos: int = 500
    sensores: list[str] = field(default_factory=lambda: list(SENSORES_DUAL))
    epocas: int = 500
    lote: int = 100
    ruido: float = 0.005
    k_sigma: float = 3.0
    semente: int = 42

    def treinar(self, normal: pd.DataFrame) -> "DetectorDual":
        """Treina só sobre o trecho normal (o sistema acumula dados normais antes)."""
        self.escalonador = Escalonador("minmax").ajustar([normal[self.sensores]])
        x, _ = janelar(self.escalonador.transformar(normal[self.sensores]), self.passos, 0.5)
        if len(x) == 0:
            raise ValueError(f"trecho normal menor que uma janela de {self.passos} passos")
        rng = np.random.default_rng(self.semente)
        x_ruido = x * (1 + rng.uniform(-self.ruido, self.ruido, size=x.shape)).astype(np.float32)
        self.modelo = AutoencoderLSTM(self.passos, len(self.sensores), (16, 4), None, saida_sigmoide=True)
        treinar(self.modelo, x_ruido, x, perda_smape, epocas=self.epocas, lote=self.lote,
                paciencia=None, semente=self.semente)
        erros = self.escores_janelas(x)
        self.mu, self.sigma = float(erros.mean()), float(erros.std())
        self.limiar = self.mu + self.k_sigma * self.sigma
        return self

    def escores_janelas(self, x: np.ndarray) -> np.ndarray:
        return smape(x, prever(self.modelo, x), eixo=(1, 2))

    def avaliar(self, df: pd.DataFrame) -> pd.DataFrame:
        """Escore, alarme e nível de risco por janela de ``df``."""
        x, _ = janelar(self.escalonador.transformar(df[self.sensores]), self.passos, 0.5)
        escores = self.escores_janelas(x)
        return pd.DataFrame({
            "inicio": np.arange(len(escores)) * (self.passos // 2),
            "smape": escores,
            "alarme": escores > self.limiar,
            "risco": [nivel_de_risco(e) for e in escores],
        })


def monitorar_com_manobras(df: pd.DataFrame, treino_minimo: int, **kw) -> pd.DataFrame:
    """Reinicia o detector a cada manobra de válvula, como no sistema do capítulo 7.

    Em cada trecho entre manobras, as primeiras ``treino_minimo`` amostras servem de
    treino (o "período cego") e o restante é avaliado.
    """
    cortes = [0, *manobras(df).tolist(), len(df)]
    partes = []
    for a, b in zip(cortes, cortes[1:]):
        trecho = df.iloc[a:b]
        if len(trecho) < treino_minimo + kw.get("passos", 500):
            continue
        det = DetectorDual(**kw).treinar(trecho.iloc[:treino_minimo])
        r = det.avaliar(trecho.iloc[treino_minimo:])
        r["inicio"] += a + treino_minimo
        partes.append(r)
    return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()
