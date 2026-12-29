"""Métricas: por amostra (3W Toolkit), SMAPE, Wilson, IoU, top-k e detecção antecipada (Capítulo 4).

O SoftED fica em ``mundo_aberto.cap04_metricas.eventos``, importado à parte porque
precisa de uma versão do 3W Toolkit posterior à 3.4.1.
"""

from .metricas import (
    acuracia_topk,
    deteccao_antecipada,
    inicios_de_eventos,
    iou,
    resumo_classificacao,
    smape,
    wilson,
)

__all__ = ["acuracia_topk", "deteccao_antecipada", "inicios_de_eventos", "iou", "resumo_classificacao",
           "smape", "wilson"]
