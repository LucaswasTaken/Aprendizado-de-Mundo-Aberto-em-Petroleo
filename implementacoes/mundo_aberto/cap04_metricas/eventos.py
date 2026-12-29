"""SoftED do 3W Toolkit (Capítulo 4).

O SoftED de Salles et al. (2024) vem de ``ThreeWToolkit.metrics``:

- ``event_onsets`` marca com 1 o início de cada evento em uma série de rótulos;
- ``softed_evaluation`` calcula a matriz de confusão suave (``tp``, ``fp``, ``fn``,
  ``tn``), a precisão, a revocação e o F1 com tolerância ``k``, em amostras.

As duas trabalham com séries de 0 e 1, do tamanho do sinal, com 1 no instante de cada
evento ou detecção.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np

try:
    from ThreeWToolkit.metrics import event_onsets, softed_evaluation
except ImportError as erro:
    raise ImportError(
        "o SoftED precisa de uma versão do 3W Toolkit posterior à 3.4.1, com "
        "ThreeWToolkit.metrics.softed_evaluation; veja a seção Instalação do README de "
        "implementacoes/"
    ) from erro

__all__ = ["event_onsets", "marcar_instantes", "softed_evaluation"]


def marcar_instantes(instantes: Sequence[int], n: int) -> np.ndarray:
    """Série de ``n`` amostras com 1 em cada um dos ``instantes`` e 0 nas demais."""
    serie = np.zeros(n, dtype=np.int8)
    serie[np.asarray(instantes, dtype=int)] = 1
    return serie
