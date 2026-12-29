"""Escores de novidade e agrupamento (Capítulo 6).

Quatro escores: erro de reconstrução, OCSVM, distância de Mahalanobis e rejeição por
ensemble binário. Para organizar o material rejeitado: K-médias, MeanShift e DBSCAN,
avaliados por silhueta, Davies-Bouldin e Calinski-Harabasz. O agrupamento hierárquico
por DTW do 3W Toolkit (``ThreeWToolkit.clustering``) também está exposto, para eventos
inteiros.
"""

from __future__ import annotations

import numpy as np
from sklearn.cluster import DBSCAN, KMeans, MeanShift, estimate_bandwidth
from sklearn.metrics import calinski_harabasz_score, davies_bouldin_score, silhouette_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

from ..cap04_metricas import smape


def escore_reconstrucao(x: np.ndarray, x_hat: np.ndarray) -> np.ndarray:
    """SMAPE por janela entre a entrada e a reconstrução de um autoencoder."""
    eixos = tuple(range(1, np.asarray(x).ndim))
    return smape(x, x_hat, eixo=eixos)


def ocsvm(x_normal: np.ndarray, nu: float = 0.05, gamma="scale"):
    """OCSVM (Schölkopf et al., 2001) sobre janelas achatadas, com padronização.

    Usa o scikit-learn direto: o ``SklearnModelsConfig`` do toolkit não aceita a
    ``OneClassSVM``. Escore de novidade = ``-modelo.decision_function(x)``.
    """
    return make_pipeline(StandardScaler(), OneClassSVM(nu=nu, gamma=gamma, kernel="rbf")).fit(
        x_normal.reshape(len(x_normal), -1)
    )


class Mahalanobis:
    """Distância de Mahalanobis com covariância regularizada (Apêndice C)."""

    def __init__(self, lam: float = 1e-3):
        self.lam = lam

    def ajustar(self, z: np.ndarray) -> "Mahalanobis":
        z = np.asarray(z, float)
        self.media = z.mean(0)
        cov = np.cov(z, rowvar=False) + self.lam * np.eye(z.shape[1])
        self.precisao = np.linalg.pinv(cov)
        return self

    def distancia(self, z: np.ndarray) -> np.ndarray:
        d = np.asarray(z, float) - self.media
        return np.sqrt(np.einsum("ij,jk,ik->i", d, self.precisao, d).clip(min=0))


def rejeicao_ensemble(escores: np.ndarray, tau: float = 0.5) -> np.ndarray:
    """Rejeita quando nenhum classificador binário passa de ``tau``.

    ``escores`` tem forma ``(n, K)``. Devolve -1 para rejeitado, ou o índice da classe.
    """
    escores = np.asarray(escores)
    classe = escores.argmax(1)
    return np.where(escores.max(1) >= tau, classe, -1)


def agrupar(z: np.ndarray, metodo: str = "kmeans", k: int | None = None, **kw) -> np.ndarray:
    """Agrupa ``z`` com K-médias, MeanShift ou DBSCAN e devolve os rótulos."""
    if metodo == "kmeans":
        return KMeans(k or 2, n_init=10, random_state=kw.get("semente", 42)).fit_predict(z)
    if metodo == "meanshift":
        banda = kw.get("banda") or estimate_bandwidth(z, quantile=kw.get("quantil", 0.2))
        return MeanShift(bandwidth=banda).fit_predict(z)
    if metodo == "dbscan":
        return DBSCAN(eps=kw.get("eps", 0.5), min_samples=kw.get("min_amostras", 4)).fit_predict(z)
    raise ValueError("metodo deve ser 'kmeans', 'meanshift' ou 'dbscan'")


def indices_internos(z: np.ndarray, rotulos: np.ndarray) -> dict[str, float]:
    """Silhueta, Davies-Bouldin e Calinski-Harabasz (ignorando o ruído do DBSCAN)."""
    validos = rotulos != -1
    z, rotulos = z[validos], rotulos[validos]
    if len(set(rotulos)) < 2:
        return {"silhueta": float("nan"), "davies_bouldin": float("nan"), "calinski_harabasz": float("nan")}
    return {
        "silhueta": float(silhouette_score(z, rotulos)),
        "davies_bouldin": float(davies_bouldin_score(z, rotulos)),
        "calinski_harabasz": float(calinski_harabasz_score(z, rotulos)),
    }


def agrupamento_dtw(series: list, limiar: float = 0.3, passo: int = 100):
    """Agrupamento hierárquico de eventos inteiros por DTW, com o 3W Toolkit.

    ``series`` é uma lista de séries de um sensor (uma por evento, de tamanhos
    diferentes), como devolve ``ParquetDataset.load_instances_by_variable``. Segue o
    caderno 5 do recurso do 5th Workshop: filtro de qualidade, reamostragem, escala,
    distâncias DTW e corte do dendrograma em ``limiar``. Devolve os rótulos e os
    índices das séries mantidas pelo filtro.
    """
    from sklearn.pipeline import Pipeline
    from ThreeWToolkit.clustering import (
        DistanceComputer,
        HierarchicalClusterer,
        InstanceQualityFilter,
        TimeSeriesResampler,
        TimeSeriesScaler,
    )
    from ThreeWToolkit.core.base_clustering import (
        DistanceMatrixConfig,
        HierarchicalClusteringConfig,
        InstanceQualityConfig,
        ResamplingConfig,
        TimeSeriesScalingConfig,
    )
    from ThreeWToolkit.core.enums import DistanceMetricEnum

    filtro = InstanceQualityFilter(InstanceQualityConfig(max_nan_ratio=0.2, max_frozen_ratio=0.95))
    limpas = filtro.fit_transform(series)
    pipeline = Pipeline([
        ("reamostrar", TimeSeriesResampler(ResamplingConfig(step_size=passo, step_method="slice"))),
        ("escalar", TimeSeriesScaler(TimeSeriesScalingConfig())),
        ("dtw", DistanceComputer(DistanceMatrixConfig(metric=DistanceMetricEnum.DTW, n_jobs=-1))),
        ("hierarquico", HierarchicalClusterer(HierarchicalClusteringConfig())),
    ])
    pipeline.fit(limpas)
    rotulos = pipeline.named_steps["hierarquico"].get_clusters_at_threshold(limiar)
    return np.asarray(rotulos), list(filtro.kept_indices_)
