"""Protocolo da classe escondida e índice de hidrato (Capítulo 10) no 3W 2.0.

Uso: python exemplos/cap10_classe_escondida.py --dataset CAMINHO [--rapido]
"""

from _comum import argumentos
from mundo_aberto.cap10_classe_escondida import classe_escondida, indice_hidrato
from mundo_aberto.comum import carregar_eventos, janelas_do_3w

if __name__ == "__main__":
    a = argumentos(__doc__)
    classes = [0, 1, 2, 5, 8] if a.rapido else list(range(10))
    xtr, ytr, xte, yte, _, _ = janelas_do_3w(a.dataset, classes, max_por_classe=5 if a.rapido else a.max_por_classe)
    r = classe_escondida(xtr, ytr, xte, yte, escondida=8, epocas=3 if a.rapido else 25)
    r.pop("ensemble")
    print(r)
    e = carregar_eventos(a.dataset, [8], ("real",), ["P-TPT", "T-TPT"], passo=60)[0]
    c = [indice_hidrato(t, p) for p, t in e.sinal[["P-TPT", "T-TPT"]].to_numpy()[:: max(1, len(e.sinal) // 10)]]
    print(f"C_hid ao longo de {e.arquivo} (gás com densidade relativa 0,65, suposta):", [round(float(v), 1) for v in c])
