"""Segmentação com U-Net 1-D (Capítulo 11) no 3W 2.0, avaliada por IoU e SoftED.

Treina uma U-Net por sensor em janelas de 200 passos (a cada 5 s) e avalia em eventos
de teste inteiros, a partir da primeira amostra com rótulo. Imprime cada evento, o
SoftED por classe e o efeito da tolerância k. As classes 3 e 4 ficam de fora, porque o
3W não registra o início dos seus eventos.
Uso: python exemplos/cap11_segmentacao.py --dataset CAMINHO [--rapido]
"""

import numpy as np

from _comum import argumentos
from mundo_aberto.cap04_metricas.eventos import event_onsets, softed_evaluation
from mundo_aberto.cap11_segmentacao import avaliar_segmentacao, combinar_sensores, segmentar_serie, treinar_unet
from mundo_aberto.comum import Escalonador, SENSORES_LIVRO, janelar, politica_do_livro

PASSO = 5  # segundos entre amostras


def softed_agregado(series, k):
    """SoftED somando as contagens suaves de várias séries, com tolerância ``k`` em amostras."""
    rs = [softed_evaluation(event_onsets(real), event_onsets(pred, include_initial=True), k=k) for real, pred in series]
    vp, fp, fn = (sum(getattr(r, c) for r in rs) for c in ("tp", "fp", "fn"))
    return {"eventos": round(vp + fn), "deteccoes": round(vp + fp), "precisao": round(vp / max(vp + fp, 1), 3),
            "revocacao": round(vp / max(vp + fn, 1), 3), "f1": round(2 * vp / max(2 * vp + fp + fn, 1), 3)}


if __name__ == "__main__":
    a = argumentos(__doc__)
    classes = [1, 2, 8] if a.rapido else [1, 2, 5, 6, 7, 8, 9]
    eventos = politica_do_livro(a.dataset, classes, passo=PASSO, max_por_classe=a.max_por_classe)
    eventos = [e for e in eventos if e.anomalo.any() and not e.anomalo.all()]
    rng = np.random.default_rng(42)
    rng.shuffle(eventos)
    if a.rapido:
        eventos = eventos[:12]
    corte = int(0.8 * len(eventos))
    treino, teste = eventos[:corte], eventos[corte:]
    esc = Escalonador("zscore").ajustar([e.sinal for e in treino])
    modelos = {}
    for s in SENSORES_LIVRO:
        xs, ms = [], []
        for e in treino:
            x, m = janelar(esc.transformar(e.sinal)[[s]], 200, 0.5, e.anomalo, "amostras")
            if len(x):
                xs.append(x); ms.append(m)
        modelos[s] = treinar_unet(np.concatenate(xs), np.concatenate(ms), epocas=2 if a.rapido else 40)
    por_classe = {}
    for e in teste:
        sinal = esc.transformar(e.sinal)
        pred = combinar_sensores([segmentar_serie(modelos[s], sinal[[s]].to_numpy()) for s in SENSORES_LIVRO])
        pred, real = pred[e.inicio_rotulado :], e.anomalo[e.inicio_rotulado :]
        r = avaliar_segmentacao(pred, real, k=1000 // PASSO)
        print(e.arquivo, {k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()})
        por_classe.setdefault(e.classe, []).append((real, pred))
    print("\nSoftED por classe, k = 1000 s")
    for c in sorted(por_classe):
        print(f"classe {c}:", softed_agregado(por_classe[c], 1000 // PASSO))
    todas = [s for series in por_classe.values() for s in series]
    print("\nSoftED de todas as classes, pela tolerância")
    for segundos in (100, 500, 1000, 5000):
        print(f"k = {segundos:>4} s:", softed_agregado(todas, segundos // PASSO))
    print("acurácia por amostra:", round(float(np.mean(np.concatenate([r == p for r, p in todas]))), 3))
