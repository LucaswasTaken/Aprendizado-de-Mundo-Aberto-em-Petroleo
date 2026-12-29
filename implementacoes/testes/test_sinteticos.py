"""Testes com dados sintéticos: rodam sem o 3W e sem GPU, em poucos segundos."""

import numpy as np
import pandas as pd
import pytest

from mundo_aberto.cap04_metricas import deteccao_antecipada, iou, pertinencia, smape, softed, wilson
from mundo_aberto.cap05_redes import AutoencoderLSTM, AutoencoderVariacional, ClassificadorLSTM
from mundo_aberto.cap06_novidade import Mahalanobis, agrupar, indices_internos, rejeicao_ensemble
from mundo_aberto.cap07_dual import manobras, nivel_de_risco
from mundo_aberto.cap08_binarios import DESCONHECIDO, EnsembleBinario
from mundo_aberto.cap09_mundo_aberto import ReconhecedorLatente, ciclo_mundo_aberto, k_adaptativo, refinar_grupo
from mundo_aberto.cap10_classe_escondida import indice_hidrato, temperatura_hidrato
from mundo_aberto.cap11_segmentacao import UNet1D, avaliar_segmentacao
from mundo_aberto.cap12_mahalanobis import DetectorMahalanobis
from mundo_aberto.cap14_agente import metricas_segmento, remover_extremos_iqr, validar_resposta
from mundo_aberto.comum import janelar

import torch


def test_exemplo_softed_do_capitulo_4():
    r = softed([1000, 5000], [1010, 5060, 3000], k=100)
    assert r.pontuacoes == pytest.approx([0.9, 0.4, 0.0])
    assert r.vp == pytest.approx(1.3) and r.fp == pytest.approx(1.7) and r.fn == pytest.approx(0.7)
    assert r.precisao == pytest.approx(1.3 / 3) and r.revocacao == pytest.approx(0.65)


def test_softed_e_simetrico_e_nao_premia_antecipacao():
    assert pertinencia(940, 1000, 100) == pytest.approx(pertinencia(1060, 1000, 100))
    assert deteccao_antecipada([1000], [940], 100) == 1.0
    assert deteccao_antecipada([1000], [1060], 100) == 0.0


def test_precisao_zero_com_revocacao_um_exige_sem_eventos():
    r = softed([], [10, 20], k=5)
    assert (r.precisao, r.revocacao) == (0.0, 1.0)
    r = softed([10], [10, 500, 900], k=5)
    assert r.precisao > 0


def test_wilson_e_smape():
    lo, hi = wilson(1, 14)
    assert 0 < lo < 1 / 14 < hi < 1
    assert smape([1, 2], [1, 2]) == pytest.approx(0)
    assert smape([1], [0]) == pytest.approx(200, rel=1e-6)


def test_iou():
    assert iou([0, 1, 1, 0], [0, 1, 0, 0]) == pytest.approx(0.5)


def test_motiee_exemplo_do_capitulo_10():
    p = 1015 * 6894.757293168
    assert temperatura_hidrato(p, 0.65) == pytest.approx(15.75, abs=0.05)
    assert indice_hidrato(18.0, p, 0.65) == pytest.approx(12.5, abs=0.3)


def test_k_adaptativo_e_salvaguarda():
    assert k_adaptativo(5) == 2 and k_adaptativo(3) == 1.5 and k_adaptativo(1) == 0
    z = np.r_[np.zeros((60, 2)), np.full((40, 2), 100.0)]
    assert refinar_grupo(z).mean() >= 2 / 3 - 1e-9


def test_redes_tem_formas_certas():
    x = torch.randn(3, 200, 4)
    assert AutoencoderLSTM(200, 4, (32, 8), 16)(x).shape == x.shape
    assert AutoencoderLSTM(200, 4, (16, 4), None)(x).shape == x.shape
    assert AutoencoderVariacional(200, 4)(x).shape == x.shape
    assert ClassificadorLSTM(4, penultima=64, saidas=5)(x).shape == (3, 5)
    assert UNet1D(1)(torch.randn(2, 200, 1)).shape == (2, 200)


def test_janelar_com_toolkit():
    df = pd.DataFrame({"a": np.arange(10.0), "b": np.arange(10.0)})
    x, y = janelar(df, 4, 0.5, rotulo=np.r_[np.zeros(6), np.ones(4)])
    assert x.shape == (4, 4, 2) and y.tolist() == [0, 0, 1, 1]


def _classes_sinteticas(n=60, passos=20, semente=0):
    rng = np.random.default_rng(semente)
    xs, ys = [], []
    for c, nivel in enumerate([0.0, 3.0, -3.0]):
        xs.append(rng.normal(nivel, 0.3, size=(n, passos, 2)).astype(np.float32))
        ys.append(np.full(n, c))
    return np.concatenate(xs), np.concatenate(ys)


def test_ensemble_rejeita_classe_nunca_vista():
    # normal: os dois sensores baixos; classe 1: só o sensor 0 alto; classe 2: só o
    # sensor 1 alto. Desconhecida: os dois altos. Cada binário vê nela um traço de outra
    # classe, e nenhum a reivindica.
    rng = np.random.default_rng(0)
    def classe(n0, n1, n=60):
        x = rng.normal(0, 0.3, size=(n, 20, 2)).astype(np.float32)
        x[..., 0] += n0
        x[..., 1] += n1
        return x
    x = np.r_[classe(0, 0), classe(3, 0), classe(0, 3)]
    y = np.r_[np.zeros(60, int), np.ones(60, int), np.full(60, 2)]
    ens = EnsembleBinario(epocas=30, paciencia=None).treinar(x, y)
    assert np.mean(ens.prever(classe(3, 0)) == 1) > 0.9
    assert np.mean(ens.prever(classe(3, 3)) == DESCONHECIDO) > 0.5


def test_risco_de_espaco_aberto_do_capitulo_6():
    # Fronteiras ilimitadas: um evento muito além da classe 1 ainda é atribuído a ela.
    x, y = _classes_sinteticas()
    ens = EnsembleBinario(epocas=15, paciencia=None).treinar(x[y != 2], y[y != 2])
    longe = np.full((10, 20, 2), 30.0, dtype=np.float32)
    assert np.mean(ens.prever(longe) == 1) > 0.9


def test_mahalanobis_detecta_novidade():
    rng = np.random.default_rng(0)
    z = np.r_[rng.normal(0, 1, (200, 3)), rng.normal(6, 1, (200, 3))]
    y = np.r_[np.zeros(200), np.ones(200)]
    det = DetectorMahalanobis().ajustar(z, y)
    assert det.novidade(rng.normal(-8, 1, (50, 3))).mean() > 0.9
    assert det.novidade(z).mean() == pytest.approx(0.05, abs=0.01)


def test_ciclo_mundo_aberto_promove_classe_virtual():
    rng = np.random.default_rng(1)
    z = np.r_[rng.normal(0, 0.5, (100, 4)), rng.normal(5, 0.5, (100, 4))].astype(np.float32)
    y = np.r_[np.zeros(100, int), np.ones(100, int)]
    rec = ReconhecedorLatente(epocas=20).treinar(z, y)
    novo = rng.normal(-5, 0.5, (60, 4)).astype(np.float32)
    pred, info = ciclo_mundo_aberto(rec, z, y, novo)
    assert info["rejeitadas"] > 30
    assert any(str(c).startswith("virtual") for c in rec.classes)


def test_agrupamento_e_indices():
    rng = np.random.default_rng(0)
    z = np.r_[rng.normal(0, 0.3, (50, 2)), rng.normal(4, 0.3, (50, 2))]
    r = agrupar(z, "kmeans", 2)
    assert indices_internos(z, r)["silhueta"] > 0.8
    assert rejeicao_ensemble(np.array([[0.1, 0.2], [0.9, 0.1]]), 0.5).tolist() == [-1, 0]
    assert Mahalanobis().ajustar(z).distancia(z).shape == (100,)


def test_avaliacao_de_segmentacao():
    real = np.r_[np.zeros(100), np.ones(50), np.zeros(50)].astype(int)
    pred = np.r_[np.zeros(95), np.ones(55), np.zeros(50)].astype(int)
    r = avaliar_segmentacao(pred, real, k=20)
    assert r["iou"] > 0.9 and r["deteccao_antecipada"] == 1.0


def test_metricas_do_agente():
    base = pd.DataFrame({"P-PDG": np.full(50, 200.0) + np.random.default_rng(0).normal(0, 0.5, 50),
                         "P-TPT": np.full(50, 100.0) + np.random.default_rng(1).normal(0, 0.5, 50)})
    ev = pd.DataFrame({"P-PDG": np.full(50, 205.0), "P-TPT": np.full(50, 90.0)})
    m = metricas_segmento(base, ev)
    assert len(m["sensors"]["P-PDG"]) == 13
    assert m["cross_sensor"]["pdg_tpt_relation"] == "diverging"
    assert m["sensors"]["P-PDG"]["magnitude"] == "large"
    assert len(remover_extremos_iqr([1, 2, 3, 4, 5, 1000])) == 5
    ok = '{"candidates":[{"class":"2","justification":"x","confidence":"High"},' \
         '{"class":"8","justification":"x","confidence":"Low"},{"class":"9","justification":"x","confidence":"Low"}],' \
         '"is_novel":false,"novel_name":null,"novel_description":null}'
    assert validar_resposta(ok, {2, 8, 9})["is_novel"] is False


def test_nivel_de_risco_e_manobras():
    assert [nivel_de_risco(v) for v in (10, 50, 90)] == ["baixo", "medio", "alto"]
    df = pd.DataFrame({"ESTADO-W1": [1, 1, 0, 0, 1]})
    assert manobras(df).tolist() == [2, 4]
