"""Ciclo de mundo aberto: rejeitar, agrupar, refinar e promover a classe virtual (Capítulo 9).

Etapas, na ordem do capítulo:

1. representar as janelas no latente de um autoencoder LSTM (32 -> 8 -> 16);
2. reconhecer com voto ponderado entre um classificador binário e uma OCSVM por
   classe, rejeitando quando ``max_i S_i < tau`` (``tau = 0,65``);
3. estimar o número de grupos ``K`` do material rejeitado com uma floresta aleatória
   sobre oito atributos do próprio conjunto;
4. agrupar com K-médias e refinar cada grupo com o limiar adaptativo ``mu + k sigma``,
   com ``k`` dado pela razão ``R = mu / sigma`` e a salvaguarda de um terço;
5. promover cada grupo refinado a classe virtual, com classificador e OCSVM próprios,
   sem retreinar os existentes.

Os atributos ``avg_k`` e ``entropy_k`` do estimador de K não são definidos em detalhe
no livro; as definições abaixo são uma reconstrução, marcada como tal.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import torch
from scipy.stats import entropy
from sklearn.cluster import KMeans
from sklearn.datasets import make_blobs
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import calinski_harabasz_score, davies_bouldin_score, silhouette_score
from sklearn.svm import OneClassSVM
from torch import nn

from ..comum import prever, treinar

TAU_VOTO = 0.65
#: Pesos do voto por classe publicados no capítulo 9 (w_binário, w_OCSVM).
PESOS_LIVRO = {1: (0.65, 0.35), 2: (0.54, 0.46), 3: (0.75, 0.25), 4: (0.52, 0.48), 5: (0.58, 0.42),
               6: (0.77, 0.23), 7: (0.62, 0.38), 8: (0.53, 0.47), 9: (0.54, 0.46)}


class ClassificadorLatente(nn.Module):
    """Dense 64 -> Dropout 0,3 -> Dense 32 -> Dropout 0,2 -> Dense 1 sigmoide (Apêndice D)."""

    def __init__(self, dim: int):
        super().__init__()
        self.rede = nn.Sequential(nn.Linear(dim, 64), nn.ReLU(), nn.Dropout(0.3),
                                  nn.Linear(64, 32), nn.ReLU(), nn.Dropout(0.2), nn.Linear(32, 1))

    def forward(self, z):
        return torch.sigmoid(self.rede(z)).squeeze(-1)


def _bce(p, y):
    return nn.functional.binary_cross_entropy(p.clamp(1e-6, 1 - 1e-6), y)


@dataclass
class ReconhecedorLatente:
    """Voto ponderado ``S_i = w_b s_b + w_o s_o`` com rejeição abaixo de ``tau``."""

    tau: float = TAU_VOTO
    pesos: dict = field(default_factory=lambda: dict(PESOS_LIVRO))
    peso_padrao: tuple = (0.6, 0.4)
    epocas: int = 30
    binarios: dict = field(default_factory=dict)
    ocsvms: dict = field(default_factory=dict)
    escala_ocsvm: dict = field(default_factory=dict)

    def adicionar_classe(self, classe, z: np.ndarray, y: np.ndarray) -> None:
        rng = np.random.default_rng(0)
        pos, neg = np.flatnonzero(y == classe), np.flatnonzero(y != classe)
        neg = rng.choice(neg, size=min(len(neg), len(pos)), replace=False) if len(neg) else neg
        idx = np.r_[pos, neg]
        modelo = ClassificadorLatente(z.shape[1])
        treinar(modelo, z[idx], (y[idx] == classe).astype(np.float32), _bce, self.epocas, 64, 1e-3, 5)
        self.binarios[classe] = modelo
        oc = OneClassSVM(nu=0.05, gamma="scale").fit(z[pos])
        self.ocsvms[classe] = oc
        self.escala_ocsvm[classe] = float(np.std(oc.decision_function(z[pos])) or 1.0)

    def treinar(self, z, y, classes=None):
        for c in classes if classes is not None else sorted(set(y.tolist())):
            self.adicionar_classe(c, z, y)
        return self

    @property
    def classes(self):
        return sorted(self.binarios, key=str)

    def escores(self, z: np.ndarray) -> np.ndarray:
        """``S_i`` por classe; o escore da OCSVM vai a [0, 1] por uma sigmoide."""
        cols = []
        for c in self.classes:
            s_b = prever(self.binarios[c], z)
            d = np.clip(self.ocsvms[c].decision_function(z) / self.escala_ocsvm[c], -50, 50)
            s_o = 1 / (1 + np.exp(-d))
            w_b, w_o = self.pesos.get(c, self.peso_padrao)
            cols.append(w_b * s_b + w_o * s_o)
        return np.stack(cols, axis=1)

    def prever(self, z: np.ndarray) -> np.ndarray:
        s = self.escores(z)
        rotulos = np.array(self.classes, dtype=object)[s.argmax(1)]
        return np.where(s.max(1) >= self.tau, rotulos, None)


# ------------------------------------------------------------------ estimador de K


def _melhor_k(z, k_max, criterio):
    notas = {}
    for k in range(2, k_max + 1):
        r = KMeans(k, n_init=4, random_state=0).fit_predict(z)
        notas[k] = criterio(z, r)
    return notas


def atributos_k(z: np.ndarray, k_max: int = 8) -> np.ndarray:
    """Os oito atributos do estimador de K (capítulo 9).

    ``n``, silhueta, Davies-Bouldin, Calinski-Harabasz e inércia são calculados para o
    K-médias com o K de melhor silhueta. Reconstrução: ``avg_k`` é a média dos K
    escolhidos pela silhueta, por Davies-Bouldin e por Calinski-Harabasz; ``entropy_k``
    é ``exp(H)`` da distribuição de tamanhos dos grupos com ``k_max`` grupos (número
    efetivo de grupos); o volume é o da caixa delimitadora, em log.
    """
    k_max = max(2, min(k_max, len(z) - 1))
    sil = _melhor_k(z, k_max, silhouette_score)
    db = _melhor_k(z, k_max, davies_bouldin_score)
    ch = _melhor_k(z, k_max, calinski_harabasz_score)
    k_sil, k_db, k_ch = max(sil, key=sil.get), min(db, key=db.get), max(ch, key=ch.get)
    km = KMeans(k_sil, n_init=4, random_state=0).fit(z)
    tamanhos = np.bincount(KMeans(k_max, n_init=4, random_state=0).fit_predict(z))
    entropia_k = float(np.exp(entropy(tamanhos / tamanhos.sum())))
    volume = float(np.sum(np.log(np.ptp(z, axis=0) + 1e-9)))
    return np.array([len(z), sil[k_sil], db[k_sil], ch[k_sil], km.inertia_,
                     np.mean([k_sil, k_db, k_ch]), entropia_k, volume])


def treinar_estimador_k(n_conjuntos: int = 200, dim: int = 16, k_max: int = 8, semente: int = 0):
    """Floresta aleatória que prevê K a partir dos atributos, treinada em dados sintéticos."""
    rng = np.random.default_rng(semente)
    xs, ks = [], []
    for _ in range(n_conjuntos):
        k = int(rng.integers(2, k_max + 1))
        z, _ = make_blobs(n_samples=int(rng.integers(100, 400)), centers=k, n_features=dim,
                          cluster_std=float(rng.uniform(0.5, 3.0)), random_state=int(rng.integers(1e6)))
        xs.append(atributos_k(z, k_max))
        ks.append(k)
    return RandomForestRegressor(200, random_state=semente).fit(np.array(xs), np.array(ks))


def estimar_k(z: np.ndarray, estimador=None, k_max: int = 8) -> int:
    a = atributos_k(z, k_max)
    if estimador is None:  # equação do livro: média de avg_k e entropy_k
        return int(round((a[5] + a[6]) / 2))
    return int(round(estimador.predict(a[None])[0]))


# ------------------------------------------------------------- refino adaptativo


def k_adaptativo(R: float) -> float:
    """``k(R)`` do capítulo 9: 2 se R >= 4; 1 + (R - 2) / 2 se 2 <= R < 4; 0 se R < 2."""
    return 2.0 if R >= 4 else 1 + (R - 2) / 2 if R >= 2 else 0.0


def refinar_grupo(z: np.ndarray) -> np.ndarray:
    """Máscara das amostras mantidas no grupo após o limiar ``mu + k sigma``.

    Salvaguarda: se o critério eliminar mais de um terço do grupo, mantêm-se os dois
    terços mais próximos do centroide.
    """
    d = np.linalg.norm(z - z.mean(0), axis=1)
    mu, sigma = d.mean(), d.std() + 1e-12
    manter = d <= mu + k_adaptativo(mu / sigma) * sigma
    if manter.mean() < 2 / 3:
        manter = np.zeros(len(z), bool)
        manter[np.argsort(d)[: int(np.ceil(2 * len(z) / 3))]] = True
    return manter


def ciclo_mundo_aberto(reconhecedor: ReconhecedorLatente, z_conhecido, y_conhecido, z_novo,
                       estimador_k=None, k_max: int = 8):
    """Uma volta do ciclo sobre ``z_novo``: rejeita, agrupa, refina e promove.

    Devolve as predições finais e um dicionário com o K estimado e os tamanhos dos grupos.
    As classes virtuais recebem nomes ``"virtual-1"``, ``"virtual-2"``...
    """
    pred = reconhecedor.prever(z_novo)
    rejeitado = np.array([p is None for p in pred])
    info = {"rejeitadas": int(rejeitado.sum()), "k": 0, "grupos": []}
    if rejeitado.sum() < 10:
        return pred, info
    z_rej = z_novo[rejeitado]
    k = max(1, min(estimar_k(z_rej, estimador_k, k_max), len(z_rej) // 5))
    grupos = KMeans(k, n_init=10, random_state=0).fit_predict(z_rej) if k > 1 else np.zeros(len(z_rej), int)
    info["k"] = k
    z_aum, y_aum = z_conhecido, np.asarray(y_conhecido, dtype=object)
    for g in range(k):
        zg = z_rej[grupos == g]
        zg = zg[refinar_grupo(zg)]
        nome = f"virtual-{len([c for c in reconhecedor.classes if str(c).startswith('virtual')]) + 1}"
        z_aum = np.vstack([z_aum, zg])
        y_aum = np.r_[y_aum, np.array([nome] * len(zg), dtype=object)]
        reconhecedor.adicionar_classe(nome, z_aum, y_aum)
        info["grupos"].append(len(zg))
    return reconhecedor.prever(z_novo), info
