"""Avaliação de detecção de eventos: SoftED do 3W Toolkit e detecção antecipada (Capítulo 4).

O SoftED de Salles et al. (2024) vem de ``ThreeWToolkit.metrics``:

- ``event_onsets`` marca com 1 o início de cada evento em uma série de rótulos;
- ``softed_evaluation`` calcula a matriz de confusão suave (``tp``, ``fp``, ``fn``,
  ``tn``), a precisão, a revocação e o F1 com tolerância ``k``, em amostras.

As duas trabalham com séries de 0 e 1, do tamanho do sinal, com 1 no instante de cada
evento ou detecção. A detecção antecipada não faz parte do SoftED, que é simétrico, e
por isso é medida aqui.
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

__all__ = ["deteccao_antecipada", "event_onsets", "marcar_instantes", "softed_evaluation"]


def marcar_instantes(instantes: Sequence[int], n: int) -> np.ndarray:
    """Série de ``n`` amostras com 1 em cada um dos ``instantes`` e 0 nas demais."""
    serie = np.zeros(n, dtype=np.int8)
    serie[np.asarray(instantes, dtype=int)] = 1
    return serie


def deteccao_antecipada(eventos: np.ndarray, deteccoes: np.ndarray, k: float) -> float:
    """Fração dos eventos cuja detecção mais próxima chega *antes* do instante anotado.

    Recebe as mesmas séries de 0 e 1 de ``softed_evaluation`` e só considera detecções a
    menos de ``k`` amostras do evento. É a medida que o livro reporta ao lado do SoftED.
    """
    t_e, t_d = np.flatnonzero(eventos), np.flatnonzero(deteccoes)
    if len(t_e) == 0:
        return 0.0
    antes = 0
    for e in t_e:
        proximas = t_d[np.abs(t_d - e) < k]
        if len(proximas) and proximas[np.argmin(np.abs(proximas - e))] < e:
            antes += 1
    return antes / len(t_e)
