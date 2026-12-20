"""Protocolo da classe escondida, varredura de janela e índice de hidrato (Capítulo 10).

O experimento que dá nome ao livro: treina-se o ensemble binário sem uma classe (no
livro, a 8, hidrato na produção) e mede-se quantas janelas dessa classe são
rejeitadas como desconhecidas. Um classificador multiclasse com ``softmax`` não tem
essa saída; para comparação, ``rejeicao_multiclasse`` mostra a rejeição por limiar
sobre a probabilidade máxima, que depende de calibração.

O modelo físico de validação é a correlação de Motiee (1991) para a temperatura de
formação de hidrato, com o índice de margem ``C_hid``.
"""

from __future__ import annotations

import math

import numpy as np

from ..cap08_binarios import DESCONHECIDO, EnsembleBinario

PA_POR_PSI = 6894.757293168


def temperatura_hidrato(pressao_pa: float, densidade_relativa: float) -> float:
    """Temperatura de formação de hidrato, em °C, pela correlação de Motiee.

    ``pressao_pa`` é a pressão absoluta em pascal (a unidade do 3W); a correlação usa
    ``x = log10(P / psia)`` e devolve °F, convertidos aqui para °C.
    """
    x = math.log10(pressao_pa / PA_POR_PSI)
    q = densidade_relativa
    t_f = (-238.24469 + 78.99667 * x - 5.352544 * x * x
           + 349.473877 * q - 150.854675 * q * q - 27.604065 * x * q)
    return (t_f - 32) * 5 / 9


def indice_hidrato(temperatura_c: float, pressao_pa: float, densidade_relativa: float = 0.65) -> float:
    """``C_hid = 100 (T - T_hid) / T``, com temperaturas em °C.

    O valor depende da escala de temperatura (T está no denominador) e perde sentido
    perto de 0 °C. Negativo ou perto de zero: dentro ou junto da envoltória de hidrato.
    """
    t_hid = temperatura_hidrato(pressao_pa, densidade_relativa)
    return 100.0 * (temperatura_c - t_hid) / temperatura_c


def classe_escondida(x_treino, y_treino, x_teste, y_teste, escondida: int = 8, **kw_ensemble) -> dict:
    """Treina o ensemble sem ``escondida`` e mede a rejeição das janelas dessa classe.

    Devolve a taxa de rejeição da classe escondida, a acurácia nas classes conhecidas e
    a distribuição das atribuições erradas (os "onze por cento restantes").
    """
    conhecidas = sorted(set(y_treino.tolist()) - {escondida})
    ens = EnsembleBinario(**kw_ensemble).treinar(x_treino[y_treino != escondida], y_treino[y_treino != escondida], conhecidas)
    pred_esc = ens.prever(x_teste[y_teste == escondida])
    mask_conh = y_teste != escondida
    pred_conh = ens.prever(x_teste[mask_conh])
    erradas = {int(c): int((pred_esc == c).sum()) for c in conhecidas if (pred_esc == c).any()}
    return {
        "classe_escondida": escondida,
        "n_janelas_escondidas": int(len(pred_esc)),
        "taxa_rejeicao": float(np.mean(pred_esc == DESCONHECIDO)) if len(pred_esc) else float("nan"),
        "acuracia_conhecidas": float(np.mean(pred_conh == y_teste[mask_conh])) if mask_conh.any() else float("nan"),
        "atribuicoes_erradas": erradas,
        "ensemble": ens,
    }


def rejeicao_multiclasse(probabilidades: np.ndarray, limiar: float) -> np.ndarray:
    """Rejeição por probabilidade máxima de um classificador ``softmax`` (comparação)."""
    return probabilidades.max(1) < limiar


def varredura_janela(carregar_janelas, tamanhos=(150, 300, 600, 900, 1800, 3600, 6000, 7500), **kw) -> list[dict]:
    """Repete o treino e a avaliação para cada comprimento de janela, em segundos.

    ``carregar_janelas(tamanho)`` deve devolver ``(x_treino, y_treino, x_teste, y_teste)``
    com janelas daquele comprimento (veja ``janelas_temporais`` no capítulo 8).
    """
    from ThreeWToolkit.metrics import accuracy_score

    resultados = []
    for t in tamanhos:
        xtr, ytr, xte, yte = carregar_janelas(t)
        ens = EnsembleBinario(**kw).treinar(xtr, ytr)
        resultados.append({"janela": t, "acuracia": float(accuracy_score(yte, ens.prever(xte)))})
    return resultados
