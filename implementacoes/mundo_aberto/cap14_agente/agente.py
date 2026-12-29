"""Camada de explicabilidade por agente de linguagem: métricas, perfis e prompt (Capítulo 14).

O agente não recebe a série, e sim treze métricas por sensor, calculadas de forma
determinística entre o regime de base e o regime do evento, mais duas métricas entre
sensores. Os perfis de classe vêm das instâncias de treino, com remoção de extremos
por IQR em duas passagens (k = 3,0 e depois k = 1,5). O prompt pede três classes
candidatas ordenadas, justificativa, confiança e, se nada servir, um nome para o
fenômeno novo. A resposta é validada.

A chamada ao modelo é opcional e usa uma API compatível com OpenAI (o livro usou o
Qwen3.5-397B-A17B via NVIDIA NIM, temperatura 0,2, top-p 0,7, até 4096 tokens). Ela
precisa de um endereço e de uma chave do usuário, lidos de variáveis de ambiente.
"""

from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

CONFIANCAS = {"High", "Medium", "Low"}


def _inclinacao(v: np.ndarray) -> float:
    if len(v) < 2:
        return 0.0
    return float(np.polyfit(np.arange(len(v)), v, 1)[0])


def _comportamento(v: np.ndarray) -> str:
    """Descrição qualitativa da forma (heurística desta implementação)."""
    if len(v) < 4 or np.std(v) < 1e-12:
        return "flat"
    d = np.diff(v)
    trocas = np.mean(np.diff(np.sign(d)) != 0)
    if trocas > 0.4:
        return "oscillating"
    salto = np.max(np.abs(d)) / (np.std(v) + 1e-12)
    if salto > 3:
        return "step_change"
    return "monotonic_increase" if v[-1] > v[0] else "monotonic_decrease"


def _razao_oscilacao(e: np.ndarray, b: np.ndarray) -> float:
    """Energia da parte oscilatória (sem a tendência linear) do evento sobre a da base."""
    def energia(v):
        if len(v) < 3:
            return 0.0
        t = np.arange(len(v))
        resid = v - np.polyval(np.polyfit(t, v, 1), t)
        return float(np.mean(resid**2))
    return energia(e) / max(energia(b), 1e-12)


def metricas_sensor(base: np.ndarray, evento: np.ndarray) -> dict:
    """As treze métricas de um sensor (capítulo 14 e Apêndice C).

    A inclinação é por amostra, na unidade do sinal recebido. Os cortes de ``rate``
    (0,01 e 0,002) foram definidos sobre sinais normalizados; com sinais em unidade
    física, normalize antes ou recalibre os cortes. O desvio da base tem piso de 1e-6,
    para que um sensor congelado, comum no 3W, conte como estável.
    """
    b, e = np.asarray(base, float), np.asarray(evento, float)
    mb, me, sb, se = b.mean(), e.mean(), b.std(), e.std()
    delta = me - mb
    sb = max(sb, 1e-6)
    z = abs(delta) / sb
    incl = _inclinacao(e)
    return {
        "delta": float(delta),
        "pct_change": float(100 * delta / abs(mb)) if mb != 0 else float("nan"),
        "z_score": float(z),
        "direction": "increase" if delta > 0.5 * sb else "decrease" if delta < -0.5 * sb else "stable",
        "magnitude": "small" if z < 1 else "moderate" if z < 3 else "large",
        "rate": "sudden" if abs(incl) > 0.01 else "fast" if abs(incl) > 0.002 else "gradual",
        "slope": incl,
        "behavior": _comportamento(e),
        "oscillation_ratio": _razao_oscilacao(e, b),
        "noise_ratio": float(se / sb),
        "event_range": float(np.ptp(e)) if len(e) else 0.0,
        "baseline_mean": float(mb),
        "event_mean": float(me),
    }


def metricas_segmento(base: pd.DataFrame, evento: pd.DataFrame) -> dict:
    """Treze métricas por sensor e as duas métricas entre sensores."""
    por_sensor = {s: metricas_sensor(base[s].to_numpy(), evento[s].to_numpy()) for s in evento.columns}
    relacao = "one_stable_or_both_stable"
    if "P-PDG" in por_sensor and "P-TPT" in por_sensor:
        d1, d2 = por_sensor["P-PDG"]["direction"], por_sensor["P-TPT"]["direction"]
        if "stable" not in (d1, d2):
            relacao = "same_direction" if d1 == d2 else "diverging"
    dominante = max(por_sensor, key=lambda s: por_sensor[s]["z_score"]) if por_sensor else None
    return {"sensors": por_sensor, "cross_sensor": {"pdg_tpt_relation": relacao, "dominant_sensor": dominante}}


def remover_extremos_iqr(valores, passagens=(3.0, 1.5)) -> np.ndarray:
    """Remoção de extremos por IQR em duas passagens, com rigor crescente."""
    v = np.asarray(valores, float)
    v = v[np.isfinite(v)]
    for k in passagens:
        if len(v) < 4:
            break
        q1, q3 = np.percentile(v, [25, 75])
        v = v[(v >= q1 - k * (q3 - q1)) & (v <= q3 + k * (q3 - q1))]
    return v


def perfil_de_classe(segmentos: list[dict], conhecimento: str = "", distintivo: str = "") -> dict:
    """Perfil estatístico de uma classe a partir de ``metricas_segmento`` de seus eventos.

    Os campos de conhecimento de domínio e de características distintivas são texto
    escrito por especialista; o restante sai dos dados.
    """
    sensores = segmentos[0]["sensors"].keys() if segmentos else []
    macro = {}
    for s in sensores:
        for m in ("delta", "z_score", "slope", "noise_ratio", "pct_change"):
            v = remover_extremos_iqr([seg["sensors"][s][m] for seg in segmentos])
            if len(v):
                macro[f"{s}.{m}"] = {"median": float(np.median(v)), "p25": float(np.percentile(v, 25)),
                                     "p75": float(np.percentile(v, 75))}
        dirs = pd.Series([seg["sensors"][s]["direction"] for seg in segmentos]).value_counts(normalize=True)
        macro[f"{s}.direction"] = dirs.round(2).to_dict()
    rel = pd.Series([seg["cross_sensor"]["pdg_tpt_relation"] for seg in segmentos]).value_counts(normalize=True)
    return {"macro_behavior": macro, "pdg_tpt_relation": rel.round(2).to_dict(),
            "domain_knowledge": conhecimento, "distinctive_features": distintivo}


def montar_prompt(perfis: dict, evidencia: dict) -> str:
    """Prompt com papel, escopo, perfis, evidência, tarefa, novidade e formato."""
    return (
        "You are an expert in subsea oil well data analysis.\n"
        "Judge ONLY from the statistics provided below; do not assume anything else.\n\n"
        f"KNOWN CLASS PROFILES:\n{json.dumps(perfis, ensure_ascii=False, indent=1)}\n\n"
        f"EVIDENCE (13 metrics per sensor and cross-sensor metrics):\n{json.dumps(evidencia, indent=1)}\n\n"
        "TASK: rank the three most likely classes, justify each one using the metrics, and give a "
        "confidence (High, Medium or Low).\n"
        "NOVELTY: if no known class fits, set is_novel to true, propose a short name for the "
        "phenomenon and describe it.\n"
        'FORMAT: reply with JSON only: {"candidates": [{"class": ..., "justification": ..., '
        '"confidence": ...}, x3], "is_novel": bool, "novel_name": str|null, "novel_description": str|null}'
    )


def validar_resposta(texto: str, classes: set) -> dict:
    """Valida a saída: JSON, exatamente três candidatas, classes conhecidas e confiança válida."""
    inicio, fim = texto.find("{"), texto.rfind("}")
    dados = json.loads(texto[inicio : fim + 1])
    cand = dados.get("candidates", [])
    if len(cand) != 3:
        raise ValueError("a resposta precisa de exatamente três candidatas")
    for c in cand:
        if str(c.get("class")) not in {str(k) for k in classes}:
            raise ValueError(f"classe fora do conjunto declarado: {c.get('class')}")
        if c.get("confidence") not in CONFIANCAS:
            raise ValueError(f"confiança inválida: {c.get('confidence')}")
    return dados


def chamar_modelo(prompt: str, modelo: str | None = None, endereco: str | None = None, chave: str | None = None) -> str:
    """Chama um modelo por uma API compatível com OpenAI (``/chat/completions``).

    Lê ``AGENTE_ENDERECO``, ``AGENTE_CHAVE`` e ``AGENTE_MODELO`` do ambiente quando não
    forem passados. Nada é enviado sem endereço e chave configurados.
    """
    import requests

    endereco = endereco or os.environ.get("AGENTE_ENDERECO")
    chave = chave or os.environ.get("AGENTE_CHAVE")
    modelo = modelo or os.environ.get("AGENTE_MODELO")
    if not (endereco and chave and modelo):
        raise RuntimeError("defina AGENTE_ENDERECO, AGENTE_CHAVE e AGENTE_MODELO para chamar o modelo")
    resposta = requests.post(
        endereco.rstrip("/") + "/chat/completions",
        headers={"Authorization": f"Bearer {chave}"},
        json={"model": modelo, "messages": [{"role": "user", "content": prompt}],
              "temperature": 0.2, "top_p": 0.7, "max_tokens": 4096},
        timeout=300,
    )
    resposta.raise_for_status()
    return resposta.json()["choices"][0]["message"]["content"]


def convergencia_de_nomes(nomes: list[str]) -> float:
    """Concentração dos nomes propostos para rejeições de uma mesma classe (capítulo 15).

    Fração do nome mais frequente, após normalizar caixa e espaços. Perto de 1 indica
    estrutura reconhecível; perto de 1/n indica confabulação.
    """
    if not nomes:
        return 0.0
    s = pd.Series([" ".join(n.lower().split()) for n in nomes])
    return float(s.value_counts().iloc[0] / len(s))
