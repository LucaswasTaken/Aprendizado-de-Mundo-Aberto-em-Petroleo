# Autoencoder LSTM, autoencoder variacional e DCN (Capítulo 5)

Autoencoder LSTM com latente denso (configurações dos capítulos 7, 9 e 12), VAE com perda de reconstrução mais KL, DCN com termo de K-médias no latente e classificador LSTM cuja penúltima camada é o latente do multiclasse.

- **Seção do livro:** Autoencoders
- **Arquivo:** `cap05_redes/redes.py`
- **Como rodar:** `from mundo_aberto.cap05_redes import AutoencoderLSTM; AutoencoderLSTM(200, 4, (32, 8), 16)`

## O que difere do livro

- O livro usou Keras sobre TensorFlow; aqui é PyTorch, que já é dependência do 3W Toolkit. As LSTM do PyTorch usam `tanh` internamente; no Capítulo 7 o sistema original usou ReLU.
