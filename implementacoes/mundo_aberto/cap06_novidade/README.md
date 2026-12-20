# Escores de novidade e agrupamento (Capítulo 6)

Erro de reconstrução (SMAPE), OCSVM, Mahalanobis com covariância regularizada e rejeição por ensemble; K-médias, MeanShift e DBSCAN com silhueta, Davies-Bouldin e Calinski-Harabasz; agrupamento hierárquico por DTW do 3W Toolkit.

- **Seção do livro:** Quatro escores de novidade; Agrupamento; Avaliar agrupamentos sem rótulos
- **Arquivo:** `cap06_novidade/novidade.py`
- **Como rodar:** `from mundo_aberto.cap06_novidade import Mahalanobis, agrupar, indices_internos`

## O que difere do livro

- A OCSVM usa o scikit-learn direto, porque o `SklearnModelsConfig` do toolkit não aceita a `OneClassSVM`.
- `agrupamento_dtw` segue o caderno 5 do recurso do 5th Workshop on the 3W Project.
