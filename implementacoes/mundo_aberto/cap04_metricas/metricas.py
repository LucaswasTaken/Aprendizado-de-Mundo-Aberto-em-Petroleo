"""Métricas de avaliação, com SoftED e intervalo de Wilson (Capítulo 4).

As métricas por amostra vêm do 3W Toolkit (``ThreeWToolkit.metrics``). O toolkit não
tem SMAPE, intervalo de Wilson, IoU, acurácia top-k nem SoftED; elas estão aqui, com a
notação do capítulo 4 e do Apêndice C.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt
from typing import Sequence

import numpy as np
from ThreeWToolkit.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)


def resumo_classificacao(y_true, y_pred, media: str = "macro") -> dict[str, float]:
    """Acurácia, acurácia balanceada, precisão, revocação e F1 com o toolkit."""
    return {
        "acuracia": float(accuracy_score(y_true, y_pred)),
        "acuracia_balanceada": float(balanced_accuracy_score(y_true, y_pred)),
        "precisao": float(precision_score(y_true, y_pred, average=media, zero_division=0)),
        "revocacao": float(recall_score(y_true, y_pred, average=media, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, average=media, zero_division=0)),
    }


def smape(x: np.ndarray, x_hat: np.ndarray, eps: float = 1e-8, eixo=None) -> np.ndarray:
    """Erro percentual absoluto médio simétrico, em %, limitado a 200 %.

    ``eps`` evita a divisão por zero quando ``x = x_hat = 0`` (caixa
    "A armadilha do SMAPE" do capítulo 4).
    """
    x, x_hat = np.asarray(x, float), np.asarray(x_hat, float)
    termo = np.abs(x_hat - x) / ((np.abs(x) + np.abs(x_hat)) / 2 + eps)
    return 100.0 * termo.mean(axis=eixo)


def wilson(sucessos: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de Wilson para uma proporção (equação do Apêndice C)."""
    if n == 0:
        return (0.0, 1.0)
    p = sucessos / n
    centro = p + z * z / (2 * n)
    raio = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    den = 1 + z * z / n
    return ((centro - raio) / den, (centro + raio) / den)


def iou(predito: np.ndarray, real: np.ndarray) -> float:
    """Interseção sobre união de duas máscaras binárias no eixo do tempo."""
    p, r = np.asarray(predito, bool), np.asarray(real, bool)
    uniao = np.logical_or(p, r).sum()
    return float(np.logical_and(p, r).sum() / uniao) if uniao else 1.0


def acuracia_topk(rankings: Sequence[Sequence], verdade: Sequence, k: int) -> float:
    """Fração das instâncias cuja classe verdadeira está entre as ``k`` primeiras."""
    acertos = [y in list(r)[:k] for r, y in zip(rankings, verdade)]
    return float(np.mean(acertos)) if acertos else 0.0


# --------------------------------------------------------------------------- SoftED


def pertinencia(t_d: float, t_e: float, k: float) -> float:
    """Pertinência triangular de uma detecção em ``t_d`` a um evento em ``t_e``.

    ``mu = max(min((t_d - (t_e - k)) / k, ((t_e + k) - t_d) / k), 0)``. É simétrica:
    antecipar e atrasar pela mesma distância dão a mesma pontuação.
    """
    if k <= 0:
        return 1.0 if t_d == t_e else 0.0
    return max(min((t_d - (t_e - k)) / k, ((t_e + k) - t_d) / k), 0.0)


@dataclass
class ResultadoSoftED:
    vp: float
    fp: float
    fn: float
    vn: float
    precisao: float
    revocacao: float
    f1: float
    pontuacoes: list[float]


def softed(
    eventos: Sequence[float],
    deteccoes: Sequence[float],
    k: float,
    n_instantes: int | None = None,
) -> ResultadoSoftED:
    """SoftED de Salles et al. (2024): matriz de confusão suave e métricas.

    Cada detecção é associada ao evento de maior pertinência, e cada evento aceita no
    máximo uma detecção, a mais próxima. ``TP_s = sum(ds)``, ``FP_s = sum(1 - ds)``,
    ``FN_s = m - TP_s`` e ``TN_s = (|X| - m) - FP_s``. Precisão e revocação têm o
    mesmo numerador; por isso, com eventos e detecções, precisão 0 com revocação 1 é
    impossível (poço A3, capítulo 11).

    Convenção desta implementação para conjuntos vazios: sem eventos (``m = 0``), a
    revocação é 1; sem detecções (``n = 0``), a precisão é 1. A implementação de
    referência dos autores está em R; vale conferir a convenção ao comparar números.
    """
    eventos, deteccoes = list(map(float, eventos)), list(map(float, deteccoes))
    m, n = len(eventos), len(deteccoes)
    # pares candidatos (pertinência, detecção, evento), do mais forte para o mais fraco
    pares = sorted(
        ((pertinencia(d, e, k), i, j) for i, d in enumerate(deteccoes) for j, e in enumerate(eventos)),
        reverse=True,
    )
    ds = [0.0] * n
    usado_d, usado_e = set(), set()
    for mu, i, j in pares:
        if mu <= 0:
            break
        if i in usado_d or j in usado_e:
            continue
        ds[i] = mu
        usado_d.add(i)
        usado_e.add(j)
    vp = float(sum(ds))
    fp = float(sum(1 - d for d in ds))
    fn = float(m - vp)
    vn = float((n_instantes - m) - fp) if n_instantes is not None else float("nan")
    pr = vp / n if n else 1.0
    rec = vp / m if m else 1.0
    f1 = 2 * pr * rec / (pr + rec) if (pr + rec) else 0.0
    return ResultadoSoftED(vp, fp, fn, vn, pr, rec, f1, ds)


def deteccao_antecipada(eventos: Sequence[float], deteccoes: Sequence[float], k: float) -> float:
    """Fração dos eventos cuja detecção associada chega *antes* do instante anotado.

    É a medida que o livro reporta ao lado do SoftED, já que o SoftED não premia a
    antecipação.
    """
    if not eventos:
        return 0.0
    antes = 0
    for e in eventos:
        proximas = [d for d in deteccoes if abs(d - e) < k]
        if proximas and min(proximas, key=lambda d: abs(d - e)) < e:
            antes += 1
    return antes / len(eventos)


def inicios_de_eventos(mascara: np.ndarray) -> list[int]:
    """Instantes em que uma máscara binária passa de 0 para 1 (início de cada evento)."""
    m = np.asarray(mascara, int)
    if len(m) == 0:
        return []
    bordas = np.flatnonzero(np.diff(np.r_[0, m]) == 1)
    return bordas.tolist()
