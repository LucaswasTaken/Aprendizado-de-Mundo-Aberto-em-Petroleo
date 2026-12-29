"""Ensemble de classificadores binários um-contra-todos com rejeição (Capítulo 8).

Um classificador binário LSTM por classe, treinado contra todas as outras, com
subamostragem da classe negativa. A decisão é o ``argmax`` dos escores quando o maior
passa de ``tau``; caso contrário, a janela é declarada desconhecida. Como os escores
não somam um, "todos baixos" é possível, e é a assinatura do desconhecido.

Partição temporal 80/20 dentro de cada instância, busca aleatória de hiperparâmetros
e parada antecipada seguem o Apêndice D.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import torch

from ..cap05_redes import ClassificadorLSTM
from ..comum import janelas_temporais, prever, treinar

DESCONHECIDO = -1

#: Espaço de busca do Apêndice D (busca aleatória, 100 combinações por classe no livro).
ESPACO_BUSCA = {
    "unidades": (32, 64, 96, 128),
    "dropout": (0.1, 0.2, 0.3, 0.4, 0.5),
    "densa": (32, 48, 64),
    "taxa": (1e-4, 3e-4, 1e-3, 3e-3, 1e-2),
}


def balancear(x: np.ndarray, y_bin: np.ndarray, semente: int = 42):
    """Subamostra a classe negativa até o tamanho da positiva."""
    rng = np.random.default_rng(semente)
    pos, neg = np.flatnonzero(y_bin == 1), np.flatnonzero(y_bin == 0)
    if len(pos) == 0:
        return x[:0], y_bin[:0]
    neg = rng.choice(neg, size=min(len(neg), len(pos)), replace=False)
    idx = rng.permutation(np.r_[pos, neg])
    return x[idx], y_bin[idx]


def bce(p, y):
    return torch.nn.functional.binary_cross_entropy(p.clamp(1e-6, 1 - 1e-6), y)


@dataclass
class EnsembleBinario:
    """Um classificador binário por classe, com rejeição por ``tau``."""

    tau: float = 0.5
    epocas: int = 25
    paciencia: int = 5
    lote: int = 64
    semente: int = 42
    hiper: dict = field(default_factory=lambda: {"unidades": 64, "dropout": 0.3, "densa": 64, "taxa": 1e-3})
    modelos: dict = field(default_factory=dict)

    def adicionar_classe(self, classe: int, x: np.ndarray, y: np.ndarray, hiper: dict | None = None) -> None:
        """Treina o classificador de ``classe`` sem tocar nos demais (extensibilidade)."""
        h = {**self.hiper, **(hiper or {})}
        xb, yb = balancear(x, (y == classe).astype(np.float32), self.semente)
        modelo = ClassificadorLSTM(x.shape[2], h["unidades"], h["densa"], dropout=h["dropout"], saidas=1)
        treinar(modelo, xb, yb, bce, self.epocas, self.lote, h["taxa"], self.paciencia, semente=self.semente)
        self.modelos[classe] = modelo

    def treinar(self, x: np.ndarray, y: np.ndarray, classes=None) -> "EnsembleBinario":
        for c in classes if classes is not None else sorted(set(y.tolist())):
            self.adicionar_classe(int(c), x, y)
        return self

    def escores(self, x: np.ndarray) -> np.ndarray:
        """Matriz ``(n, K)`` com o escore de cada classificador, na ordem de ``classes``."""
        return np.stack([prever(self.modelos[c], x) for c in self.classes], axis=1)

    @property
    def classes(self) -> list[int]:
        return sorted(self.modelos)

    def prever(self, x: np.ndarray) -> np.ndarray:
        s = self.escores(x)
        idx = s.argmax(1)
        return np.where(s.max(1) > self.tau, np.array(self.classes)[idx], DESCONHECIDO)


def busca_aleatoria(x, y, classe, n_combinacoes: int = 100, semente: int = 42, **kw) -> dict:
    """Busca aleatória do Apêndice D para uma classe, por acurácia balanceada na validação."""
    from ThreeWToolkit.metrics import balanced_accuracy_score

    rng = np.random.default_rng(semente)
    corte = int(len(x) * 0.8)
    melhor, melhor_h = -1.0, None
    for _ in range(n_combinacoes):
        h = {k: v[rng.integers(len(v))] for k, v in ESPACO_BUSCA.items()}
        ens = EnsembleBinario(hiper=h, semente=semente, **kw)
        ens.adicionar_classe(classe, x[:corte], y[:corte])
        p = prever(ens.modelos[classe], x[corte:]) > 0.5
        nota = balanced_accuracy_score((y[corte:] == classe).astype(int), p.astype(int))
        if nota > melhor:
            melhor, melhor_h = nota, h
    return {"hiperparametros": melhor_h, "acuracia_balanceada": float(melhor)}


def ocsvm_bruto(x_treino: np.ndarray, y_treino: np.ndarray, x_teste: np.ndarray, nu: float = 0.05) -> np.ndarray:
    """Linha de base do capítulo 8: uma OCSVM por classe no espaço bruto achatado.

    Prediz a classe cuja OCSVM dá o maior valor de decisão.
    """
    from ..cap06_novidade import ocsvm

    classes = sorted(set(y_treino.tolist()))
    decisoes = np.stack(
        [ocsvm(x_treino[y_treino == c], nu=nu).decision_function(x_teste.reshape(len(x_teste), -1)) for c in classes],
        axis=1,
    )
    return np.array(classes)[decisoes.argmax(1)]
