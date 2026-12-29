"""SoftED do 3W Toolkit e detecção antecipada, com o exemplo numérico do Capítulo 4.

É um caso controlado: os instantes foram escolhidos para mostrar como a métrica pontua,
e não medem nenhum modelo.

Não precisa do 3W. Uso: python exemplos/cap04_softed.py
"""

from mundo_aberto.cap04_metricas import deteccao_antecipada
from mundo_aberto.cap04_metricas.eventos import marcar_instantes, softed_evaluation

if __name__ == "__main__":
    n = 10_000
    eventos = marcar_instantes([1000, 5000], n)
    deteccoes = marcar_instantes([1010, 3000, 5060], n)
    r = softed_evaluation(eventos, deteccoes, k=100)
    print("pontuações", r.detection_scores.round(2).tolist())
    print(f"VP {r.tp:.2f} | FP {r.fp:.2f} | FN {r.fn:.2f} | VN {r.tn:.2f}")
    print(f"precisão {r.precision:.2f} | revocação {r.recall:.2f} | F1 {r.f1:.2f}")
    for k in (10, 100, 500, 1000, 5000):
        print(f"k = {k:>4}: F1 = {softed_evaluation(eventos, deteccoes, k).f1:.2f}")
    evento = marcar_instantes([1000], n)
    for instante in (940, 1060):
        d = marcar_instantes([instante], n)
        print(f"detecção em {instante}: SoftED F1 = {softed_evaluation(evento, d, 100).f1:.2f}, "
              f"detecção antecipada = {deteccao_antecipada([1000], [instante], 100):.0f}")
