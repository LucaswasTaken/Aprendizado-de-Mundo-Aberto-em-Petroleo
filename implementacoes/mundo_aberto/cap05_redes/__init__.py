"""Redes profundas: autoencoder LSTM, VAE, DCN e classificador LSTM (Capítulo 5)."""

from .redes import (
    AutoencoderLSTM,
    AutoencoderVariacional,
    ClassificadorLSTM,
    PilhaLSTM,
    RedeAgrupamentoProfundo,
    extrair_latente,
)

__all__ = ["AutoencoderLSTM", "AutoencoderVariacional", "ClassificadorLSTM", "PilhaLSTM",
           "RedeAgrupamentoProfundo", "extrair_latente"]
