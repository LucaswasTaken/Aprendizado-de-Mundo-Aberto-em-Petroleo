# Protocolo da classe escondida e índice de hidrato (Capítulo 10)

Treina o ensemble sem uma classe (a 8 no livro) e mede a rejeição dessa classe; varredura do comprimento de janela; correlação de Motiee para a temperatura de formação de hidrato e o índice C_hid.

- **Seção do livro:** O experimento da classe escondida; Validação contra um modelo físico
- **Arquivo:** `cap10_classe_escondida/protocolo.py`
- **Como rodar:** `PYTHONPATH=implementacoes python implementacoes/exemplos/cap10_classe_escondida.py --dataset CAMINHO`

## O que difere do livro

- A densidade relativa do gás não está no 3W; o exemplo supõe 0,65. O índice `C_hid` depende da escala de temperatura e perde sentido perto de 0 °C.
