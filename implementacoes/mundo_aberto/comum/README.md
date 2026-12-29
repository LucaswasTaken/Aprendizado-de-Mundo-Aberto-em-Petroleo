# Carga e preparação do 3W 2.0 com o 3W Toolkit (Capítulo 3)

Lê o 3W Dataset 2.0 com ParquetDataset, imputa com ImputeMissing, escala com Normalize, janela com Windowing e particiona por evento com KFoldSplitter. Acrescenta a política de procedência do livro (reais sempre, simuladas só em classes com menos de 30 reais, desenhadas nunca), a partição temporal 80/20 e a partição por poço.

- **Seção do livro:** Três procedências; Desbalanceamento; Vazamento temporal e vazamento entre poços
- **Arquivo:** `comum/dados.py`
- **Como rodar:** `from mundo_aberto.comum import janelas_do_3w; janelas_do_3w('dataset/', classes=range(10))`

## O que difere do livro

- Eventos com um dos sensores pedidos inteiramente vazio são descartados, porque o `ImputeMissing` do toolkit não tem como preenchê-los. Com os quatro sensores do livro (P-PDG, P-TPT, T-TPT e P-MON-CKP), isso tira vários eventos reais; em 20/12/2026, por exemplo, sobraram 8 dos 14 eventos reais da classe 8 e 6 dos 22 da classe 2.
- No 3W 2.0, a primeira hora (3600 amostras) de toda instância real vem sem rótulo. O módulo dá a esse trecho o primeiro rótulo conhecido. Nas classes 3 e 4 ele é o do evento, porque o trecho rotulado já começa nele: o início desses eventos não está registrado.
- O 3W Toolkit ainda não tem Min-Max nem partição por poço; o Min-Max está em `Escalonador` e a partição por poço usa o `GroupKFold` do scikit-learn.
