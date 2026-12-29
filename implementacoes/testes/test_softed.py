"""SoftED do 3W Toolkit nos números do livro (Capítulo 4), em casos controlados."""

import numpy as np
import pytest

import ThreeWToolkit.metrics

if not hasattr(ThreeWToolkit.metrics, "softed_evaluation"):
    pytest.skip("esta versão do 3W Toolkit ainda não tem o SoftED", allow_module_level=True)

from mundo_aberto.cap04_metricas import deteccao_antecipada
from mundo_aberto.cap04_metricas.eventos import event_onsets, marcar_instantes, softed_evaluation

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
    assert deteccao_antecipada([1000], [940], 100) == 1.0
    assert deteccao_antecipada([1000], [1060], 100) == 0.0


def test_inicio_dos_eventos_com_os_rotulos_do_3w():
    # normal, transiente (101) e regime (1) formam um só evento
    assert np.flatnonzero(event_onsets([0, 0, 101, 101, 1, 1])).tolist() == [2]


def test_evento_sem_inicio_registrado():
    # classes 3 e 4: o trecho rotulado já começa no evento
    rotulo = [np.nan, np.nan, 4, 4]
    assert event_onsets(rotulo).sum() == 0
    assert np.flatnonzero(event_onsets(rotulo, include_initial=True)).tolist() == [2]


def test_precisao_zero_com_revocacao_um_e_uma_serie_sem_evento_anotado():
    # a combinação do poço A3 (Capítulo 11), com zero_division=1
    r = softed_evaluation(marcar_instantes([], N), marcar_instantes([100], N), k=20, zero_division=1.0)
    assert (r.precision, r.recall) == (0.0, 1.0)
