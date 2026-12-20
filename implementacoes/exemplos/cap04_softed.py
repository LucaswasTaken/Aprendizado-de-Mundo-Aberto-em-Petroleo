"""SoftED e detecção antecipada, com o exemplo numérico do Capítulo 4.

Não precisa do 3W. Uso: python exemplos/cap04_softed.py
"""

from mundo_aberto.cap04_metricas import deteccao_antecipada, softed

if __name__ == "__main__":
    eventos, deteccoes, k = [1000, 5000], [1010, 5060, 3000], 100
    r = softed(eventos, deteccoes, k)
    print(f"pontuações {r.pontuacoes} | VP {r.vp:.2f} FP {r.fp:.2f} FN {r.fn:.2f}")
    print(f"precisão {r.precisao:.2f} | revocação {r.revocacao:.2f} | F1 {r.f1:.2f}")
    for k in (10, 100, 500, 1000, 5000):
        print(f"k = {k:>4}: F1 = {softed(eventos, deteccoes, k).f1:.2f}")
    print("detecção antecipada:", deteccao_antecipada([1000], [940], 100), "(antes) e",
          deteccao_antecipada([1000], [1060], 100), "(depois): o SoftED dá a mesma nota aos dois")
