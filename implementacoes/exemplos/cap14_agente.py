"""Métricas e prompt da camada de linguagem (Capítulo 14) para um evento real do 3W 2.0.

Calcula as treze métricas por sensor entre a base e o evento, monta perfis de classe e
imprime o prompt. Só chama o modelo se AGENTE_ENDERECO, AGENTE_CHAVE e AGENTE_MODELO
estiverem definidos. Uso: python exemplos/cap14_agente.py --dataset CAMINHO [--rapido]
"""

import os

import numpy as np

from _comum import argumentos
from mundo_aberto.cap14_agente import chamar_modelo, metricas_segmento, montar_prompt, perfil_de_classe, validar_resposta
from mundo_aberto.comum import Escalonador, carregar_eventos


def segmento(e, esc):
    s = esc.transformar(e.sinal)
    a = e.anomalo
    # nas classes 3 e 4 não há trecho normal rotulado: a base é a primeira hora, sem rótulo
    i = int(np.argmax(a)) or e.inicio_rotulado
    if not a.any() or i < 10:
        return None
    fim = i + int(np.argmin(a[i:])) if not a[i:].all() else len(a)
    return metricas_segmento(s.iloc[max(0, i - (fim - i)) : i], s.iloc[i:fim])


if __name__ == "__main__":
    a = argumentos(__doc__)
    classes = [1, 2, 8] if a.rapido else list(range(1, 10))
    eventos = carregar_eventos(a.dataset, classes, ("real",), passo=5, max_por_classe=4 if a.rapido else None)
    esc = Escalonador("zscore").ajustar([e.sinal for e in eventos])
    # parte das instâncias reais da classe 9 só tem rótulo normal; o teste precisa de um evento
    teste = eventos.pop(max(i for i, e in enumerate(eventos) if segmento(e, esc)))
    perfis = {}
    for c in classes:
        segs = [s for s in (segmento(e, esc) for e in eventos if e.classe == c) if s]
        if segs:
            perfis[str(c)] = perfil_de_classe(segs)
    evidencia = segmento(teste, esc)
    prompt = montar_prompt(perfis, evidencia)
    print(prompt[:3000], "...\n")
    print(prompt[prompt.index("EVIDENCE") :][:600], "...\n")
    print(f"evento de teste: {teste.arquivo} (classe {teste.classe})")
    if os.environ.get("AGENTE_CHAVE"):
        print(validar_resposta(chamar_modelo(prompt), set(perfis)))
