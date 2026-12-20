"""Partes comuns: dados do 3W com o 3W Toolkit e laço de treino em PyTorch (Capítulo 3)."""

from .dados import (
    COLUNA_CLASSE,
    SENSORES_LIVRO,
    Escalonador,
    Evento,
    abrir_3w,
    carregar_eventos,
    dobras_por_evento,
    dobras_por_poco,
    janelar,
    janelas_do_3w,
    janelas_temporais,
    particao_temporal,
    politica_do_livro,
    subamostrar,
)
from .treino import dispositivo, fixar_semente, prever, treinar

__all__ = [
    "COLUNA_CLASSE", "SENSORES_LIVRO", "Escalonador", "Evento", "abrir_3w",
    "carregar_eventos", "dobras_por_evento", "dobras_por_poco", "janelar", "janelas_do_3w", "janelas_temporais",
    "particao_temporal", "politica_do_livro", "subamostrar",
    "dispositivo", "fixar_semente", "prever", "treinar",
]
