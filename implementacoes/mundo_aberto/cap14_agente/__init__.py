"""Métricas, perfis e prompt da camada de linguagem (Capítulo 14)."""

from .agente import (
    chamar_modelo,
    convergencia_de_nomes,
    metricas_segmento,
    metricas_sensor,
    montar_prompt,
    perfil_de_classe,
    remover_extremos_iqr,
    validar_resposta,
)

__all__ = ["chamar_modelo", "convergencia_de_nomes", "metricas_segmento", "metricas_sensor", "montar_prompt",
           "perfil_de_classe", "remover_extremos_iqr", "validar_resposta"]
