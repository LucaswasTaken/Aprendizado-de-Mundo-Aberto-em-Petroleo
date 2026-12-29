"""SoftED do 3W Toolkit nos números do livro (Capítulos 4 e 11), com dados sintéticos."""

import numpy as np
import pytest

import ThreeWToolkit.metrics

if not hasattr(ThreeWToolkit.metrics, "softed_evaluation"):
    pytest.skip("esta versão do 3W Toolkit ainda não tem o SoftED", allow_module_level=True)

from mundo_aberto.cap04_metricas.eventos import (
    deteccao_antecipada,
    event_onsets,
    marcar_instantes,
    softed_evaluation,
)
from mundo_aberto.cap11_segmentacao import avaliar_segmentacao

N = 10_000


def test_exemplo_softed_em_numeros_do_capitulo_4():
    r = softed_evaluation(marcar_instantes([1000, 5000], N), marcar_instantes([1010, 3000, 5060], N), k=100)
    assert r.detection_scores == pytest.approx([0.9, 0.0, 0.4])
    assert (r.tp, r.fp, r.fn) == pytest.approx((1.3, 1.7, 0.7))
    assert r.tn == pytest.approx(N - 2 - 1.7)
    assert (r.precision, r.recall) == pytest.approx((1.3 / 3, 0.65))


def test_exercicio_do_capitulo_4_com_a_terceira_deteccao_em_940():
    # 940 e 1010 disputam o evento de 1000: só a mais próxima pontua
    r = softed_evaluation(marcar_instantes([1000, 5000], N), marcar_instantes([940, 1010, 5060], N), k=100)
    assert r.detection_scores == pytest.approx([0.0, 0.9, 0.4])


def test_softed_e_simetrico_e_a_deteccao_antecipada_nao():
    evento = marcar_instantes([1000], N)
    antes, depois = marcar_instantes([940], N), marcar_instantes([1060], N)
    assert softed_evaluation(evento, antes, k=100).f1 == pytest.approx(softed_evaluation(evento, depois, k=100).f1)
    assert deteccao_antecipada(evento, antes, 100) == 1.0
    assert deteccao_antecipada(evento, depois, 100) == 0.0


def test_inicio_dos_eventos_com_os_rotulos_do_3w():
    # normal, transiente (101) e regime (1) formam um só evento
    assert np.flatnonzero(event_onsets([0, 0, 101, 101, 1, 1])).tolist() == [2]


def test_evento_sem_inicio_registrado():
    # classes 3 e 4: o trecho rotulado já começa no evento
    rotulo = [np.nan, np.nan, 4, 4]
    assert event_onsets(rotulo).sum() == 0
    assert np.flatnonzero(event_onsets(rotulo, include_initial=True)).tolist() == [2]


def test_avaliacao_de_segmentacao():
    real = np.r_[np.zeros(100), np.ones(50), np.zeros(50)].astype(int)
    pred = np.r_[np.zeros(95), np.ones(55), np.zeros(50)].astype(int)
    r = avaliar_segmentacao(pred, real, k=20)
    assert r["iou"] > 0.9 and r["deteccao_antecipada"] == 1.0
    assert r["softed_f1"] == pytest.approx(0.75)


def test_precisao_zero_com_revocacao_um_e_uma_serie_sem_evento_anotado():
    # a combinação do poço A3 (Capítulo 11)
    pred = np.r_[np.zeros(100), np.ones(100)].astype(int)
    r = avaliar_segmentacao(pred, np.zeros(200, int), k=20)
    assert (r["softed_precisao"], r["softed_revocacao"], r["eventos_anotados"]) == (0.0, 1.0, 0)
