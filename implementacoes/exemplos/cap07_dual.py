"""Detector por autoencoder do sistema dual (Capítulo 7) sobre um evento real do 3W 2.0.

Treina no trecho normal inicial de um evento de hidrato (classe 8) e mostra quando o
escore SMAPE passa do limiar mu + 3 sigma, comparado ao início anotado.
Uso: python exemplos/cap07_dual.py --dataset CAMINHO [--rapido]
"""

import numpy as np

from _comum import argumentos
from mundo_aberto.cap07_dual import SENSORES_DUAL, DetectorDual
from mundo_aberto.comum import SENSORES_LIVRO, carregar_eventos

if __name__ == "__main__":
    a = argumentos(__doc__)
    # os cinco sensores do sistema original raramente estão completos no 3W; sem
    # eventos com os cinco, usam-se os quatro do livro
    sensores = SENSORES_DUAL
    eventos = [e for e in carregar_eventos(a.dataset, [8], ("real",), sensores, passo=10) if e.anomalo.any()]
    if not eventos:
        sensores = SENSORES_LIVRO
        eventos = [e for e in carregar_eventos(a.dataset, [8], ("real",), sensores, passo=10) if e.anomalo.any()]
    e = max(eventos, key=lambda ev: int(np.argmax(ev.anomalo)) if ev.anomalo.any() else 0)
    inicio = int(np.argmax(e.anomalo))
    normal = e.sinal.iloc[: int(inicio * 0.8)]
    det = DetectorDual(passos=50 if a.rapido else 500, epocas=5 if a.rapido else 500, sensores=list(sensores)).treinar(normal)
    r = det.avaliar(e.sinal)
    primeiro = r.loc[r.alarme, "inicio"].min()
    print(f"sensores {sensores}; evento {e.arquivo}: início anotado na amostra {inicio}; limiar {det.limiar:.2f} % de SMAPE")
    print(f"primeiro alarme na janela que começa em {primeiro}; níveis de risco: {r.risco.value_counts().to_dict()}")
