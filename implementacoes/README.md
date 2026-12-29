# Implementações das técnicas do livro

Esta pasta traz uma implementação em Python de cada técnica do livro *Aprendizado de
Mundo Aberto em Poços de Petróleo*, para rodar sobre o **3W Dataset 2.0**, o mesmo
conjunto dos resultados do livro. Sempre que possível, o código usa o **3W Toolkit**
(`ThreeWToolkit` no PyPI) para carregar, imputar, escalar, janelar, particionar e medir,
no mesmo estilo do recurso *Introduction to Machine Learning using the 3W Toolkit 3.2.1*,
apresentado no 5th Workshop on the 3W Project. O que o toolkit ainda não oferece está
implementado aqui e marcado como tal.

Os módulos reproduzem o **método** de cada capítulo. Eles não são o código original dos
experimentos, que não está publicado, e por isso os números que produzem podem diferir
dos do livro (veja "O que esperar" abaixo).

## Mapa

O arquivo [`indice.json`](indice.json) lista cada técnica com capítulo, seção, arquivo,
descrição e comando. Cada pasta tem o seu README.

| Pasta | Técnica | Capítulo |
|---|---|---|
| `mundo_aberto/comum` | Carga do 3W 2.0 com o toolkit, política de procedência, partições, janelas, treino | 3 e Apêndice D |
| `mundo_aberto/cap04_metricas` | Métricas, SoftED do toolkit, detecção antecipada, intervalo de Wilson | 4 |
| `mundo_aberto/cap05_redes` | Autoencoder LSTM, VAE, DCN, classificador LSTM | 5 |
| `mundo_aberto/cap06_novidade` | Escores de novidade, agrupamento, índices internos, DTW do toolkit | 6 |
| `mundo_aberto/cap07_dual` | Detector por autoencoder do sistema dual, com reinício por manobra | 7 |
| `mundo_aberto/cap08_binarios` | Ensemble binário um-contra-todos com rejeição | 8 |
| `mundo_aberto/cap09_mundo_aberto` | Ciclo de mundo aberto e classes virtuais | 9 |
| `mundo_aberto/cap10_classe_escondida` | Classe escondida, varredura de janela, índice de hidrato | 10 |
| `mundo_aberto/cap11_segmentacao` | U-Net 1-D e IoU | 11 |
| `mundo_aberto/cap12_mahalanobis` | Mahalanobis em três espaços de representação | 12 |
| `mundo_aberto/cap14_agente` | Métricas, perfis, prompt e validação da camada de linguagem | 14 |
| `exemplos/` | Um script por capítulo, sobre o 3W | 4 a 14 |
| `testes/` | Testes com dados sintéticos, sem o 3W | — |

## Instalação

Python 3.10 ou mais recente. A partir desta pasta:

```bash
python -m venv .venv
source .venv/bin/activate          # no Windows: .venv\Scripts\activate
pip install -e ".[testes]"
python -m pytest                   # testes sintéticos, alguns segundos, sem GPU
```

**Versão do 3W Toolkit.** A pasta roda com o toolkit 3.4.1, exceto o exemplo de SoftED
do Capítulo 4. Ele precisa de uma versão que tenha `softed_evaluation` em
`ThreeWToolkit.metrics`, o que a 3.4.1 ainda não tem. Com uma versão sem o SoftED, os
testes dele são pulados e o exemplo avisa o que falta. Para conferir a sua:

```bash
python -c "from ThreeWToolkit.metrics import softed_evaluation"
```

O 3W Dataset 2.0 fica na pasta `dataset/` de um clone do repositório do 3W
(<https://github.com/petrobras/3W>). Indique o caminho com `--dataset` ou com a
variável `THREEW_DATASET`; se a pasta não existir, o toolkit baixa o conjunto, que é
grande.

```bash
export THREEW_DATASET=/caminho/para/3W/dataset/
python exemplos/cap04_softed.py               # não precisa do 3W
python exemplos/cap08_binarios.py --rapido    # confere que tudo roda, em poucos minutos
python exemplos/cap08_binarios.py             # experimento completo
python exemplos/cap12_mahalanobis.py --max-por-classe 30   # menos eventos, para CPU
```

A opção `--rapido` usa poucos eventos e poucas épocas: serve para conferir a instalação,
e os números que ela imprime não valem como resultado.

## O que esperar

- **Dados.** Todos os módulos usam o 3W 2.0, como o livro. A exceção é o Capítulo 7,
  cujos resultados vêm de dados de um operador; o módulo mostra o método sobre o 3W.
- **Sensores.** O livro usa P-PDG, P-TPT, T-TPT e P-MON-CKP. Eventos com um desses
  sensores inteiramente vazio são descartados, o que reduz algumas classes.
- **Rótulos.** No 3W 2.0, a primeira hora de toda instância real vem sem rótulo, e os
  eventos das classes 3 e 4 não têm o início registrado. O código dá a esse trecho o
  primeiro rótulo conhecido.
- **Procedência.** A política é a do Apêndice D: reais sempre, simuladas só nas classes
  com menos de 30 reais, desenhadas nunca. O recurso do workshop usa outra política
  (treino com real e simulado, teste só com real); as duas são defensáveis.
- **Framework.** O livro usou Keras sobre TensorFlow; aqui é PyTorch, que já vem com o
  3W Toolkit. Pequenas diferenças de inicialização e de ativação mudam os números.
- **Reconstruções.** Onde o livro não detalha um passo, o README da pasta diz qual
  escolha o código fez.
- **Tempo.** Os exemplos completos treinam vários modelos e levam de dezenas de minutos
  a horas em CPU; com GPU, bem menos. A camada de linguagem do Capítulo 14 só chama um
  modelo com endereço e chave seus (variáveis `AGENTE_ENDERECO`, `AGENTE_CHAVE` e
  `AGENTE_MODELO`).

## Pendências

- **SoftED nos outros exemplos.** Por enquanto, o SoftED aparece só em casos controlados:
  o exemplo numérico do Capítulo 4 e os testes. Eles mostram como a métrica pontua, e não
  medem os modelos. Falta aplicá-la às saídas dos modelos, a começar pela U-Net do
  Capítulo 11, em que a primeira rodada deu resultado ruim e precisa ser investigada.

## Licença

O código segue a licença do repositório do livro. O 3W Dataset e o 3W Toolkit têm as
licenças do repositório do 3W.
