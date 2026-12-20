# Aprendizado de Mundo Aberto em Poços de Petróleo

**Da detecção baseada em regras à explicabilidade por agentes de linguagem**

*In English: Open-World Learning in Oil Wells: from rule-based detection to explainability with language agents (translated title; the book is in Portuguese)*

Lucas Gouveia Omena Lopes · Thales Miranda de Almeida Vieira · Eduardo Toledo de Lima Junior · William Wagner Matos Lira · Pedro Esteves Aranha · Ricardo Emanuel Vaz Vargas

Laboratory of Scientific Computing and Visualization (LCCV) — Federal University of Alagoas (UFAL) · Petrobras

[![License: CC BY 4.0](https://img.shields.io/badge/license-CC%20BY%204.0-blue.svg)](LICENSE.md)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22306796.svg)](https://doi.org/10.5281/zenodo.22306796)

[Versão em português](README.md)

### ➜ **[Read the book (PDF, 249 pages, in Portuguese)](dist/Aprendizado-de-Mundo-Aberto-em-Petroleo.pdf)**

**ISBN:** 978-65-02-28836-8 · **DOI:** [10.5281/zenodo.22306796](https://doi.org/10.5281/zenodo.22306796)

The book is written in Portuguese. This README, the code in [`implementacoes/`](implementacoes/)
and the book assistant in [`agente/`](agente/) help readers who do not read Portuguese:
the assistant can translate any section of the book into English.

---

## About the book

A book on the detection, segmentation and explanation of undesirable events in oil
wells. It is not a catalogue of methods: it tells how one problem was attacked by
successive approximations over several years, and what each approximation revealed
about the previous one.

The common thread is the passage through three assumptions that practice disproves:

1. that the set of known classes is closed;
2. that detecting an event is the same as locating it in time;
3. that a correct decision without a justification is a usable decision.

**249 pages · 18 chapters in five parts · five appendices.**

| Part | Content |
|---|---|
| I — Foundations | Domain, data, machine learning, deep networks and novelty detection |
| II — The base | Dual system in operation, binary ensemble and open-world learning |
| III — The evolution | Closed-world classification, U-Net segmentation and Mahalanobis distance in latent space |
| IV — Explainability | Language models, the diagnostic agent and its results |
| V — Synthesis and practice | Reference architecture, operational requirements and research agenda |

The appendices contain a glossary, notation, a formula sheet, reproduction conditions and
an executable hands-on guide.

## Download

The compiled PDF is versioned at
[`dist/Aprendizado-de-Mundo-Aberto-em-Petroleo.pdf`](dist/Aprendizado-de-Mundo-Aberto-em-Petroleo.pdf)
and attached to each *release*. GitHub opens the file in an embedded viewer; to download
it, use the *Download raw file* button.

## Supporting material

**Appendix E** maps each concept of Part I to executable Jupyter notebooks of the
resource *Introduction to Machine Learning using the 3W Toolkit 3.2.1*, presented at the
5th Workshop on the 3W Project (November 2026). The resource is part of the official 3W
Project repository and uses the 3W Toolkit in its cells:

- 3W repository — <https://github.com/petrobras/3W>
- Teaching resource — <https://github.com/petrobras/3W/tree/main/resources/introduction_to_ml_using_3w_toolkit_v3.2.1>
- Earlier version (4th Workshop on 3W, without the toolkit) — <https://github.com/petrobras/3W/tree/main/resources/introduction_to_ml_applied_to_mts>

| Notebook | Chapters |
|---|---|
| `1_data_treatment` | Chs. 3 and 4 — provenance, scaling, split by event, windowing |
| `2_visualization_techniques` | Chs. 3 and 6 — t-SNE, UMAP and the caveats on projections |
| `3_introduction_to_unsupervised_learning` | Chs. 5, 6 and 7 — LSTM autoencoder, threshold, one-class SVM |
| `4_introduction_to_supervised_learning` | Chs. 4 and 8 — trees, SVM, MLP, metrics |
| `5_clustering_methods` | Chs. 6 and 9 — toolkit DTW hierarchical clustering, K-means, DBSCAN, MeanShift, silhouette, ARI |

## Python implementations

The [`implementacoes/`](implementacoes/) folder has one Python implementation of each
technique of chapters 3 to 14, built on the 3W Toolkit and runnable on the 3W Dataset
2.0, the dataset behind the book's results. [`implementacoes/indice.json`](implementacoes/indice.json)
lists each technique with its chapter, section, file and command, and each folder has
its own README (in Portuguese). Appendix D describes the folder.

```bash
cd implementacoes
pip install -e ".[testes]"
python -m pytest                                        # synthetic tests, no 3W needed
python exemplos/cap08_binarios.py --dataset /path/to/3W/dataset/ --rapido
```

The implementations reproduce each chapter's method, not the original experiment code,
which was not published, so their numbers may differ from the book's.

## Book assistant

The [`agente/`](agente/) folder holds a static website with an assistant that answers
only from the book's text, citing chapter and section, explains the Python
implementations and translates passages into English. It runs in the visitor's browser,
with the model and API key that the visitor chooses. See
[`agente/README.md`](agente/README.md) (in Portuguese).

## Building from source

Requires a full TeX distribution (TeX Live or MiKTeX) with `pdflatex`, `bibtex` and
`makeindex`.

```powershell
# Windows / PowerShell
.\scripts\build.ps1
```

```bash
# Linux / macOS
make -f scripts/Makefile
```

Or directly:

```bash
latexmk -pdf -outdir=build livro/main.tex
```

### Structure

```
livro/main.tex          main document, parts and appendices
livro/preambulo.tex     packages, environments and macros
livro/referencias.bib   bibliography (235 entries)
livro/frontmatter/      preface, reading guide, acronyms and notation
livro/capitulos/        chapters 1 to 18
livro/apendices/        glossary, notation, formula sheet, reproduction and practice
livro/figuras/          figures used in the book
livro/editorial/        cataloguing record and manifesto
scripts/                build commands for Windows, Linux and macOS
dist/                   versioned final PDF
docs/                   figure credits and review report
implementacoes/         one Python implementation of each technique, on 3W 2.0
agente/                 website with the book assistant
build/                  local build artifacts (ignored by Git)
```

## How to cite

Use the [`CITATION.cff`](CITATION.cff) file; GitHub offers the formatted citation in the
*Cite this repository* button. This edition is identified by the DOI
[10.5281/zenodo.22306796](https://doi.org/10.5281/zenodo.22306796) and by the ISBN
978-65-02-28836-8.

## License

Text, original figures and LaTeX source under [CC BY 4.0](LICENSE.md).

> **Note:** some figures derive from articles published in journals and conferences
> under different copyright regimes (SPE, Elsevier, Taylor & Francis, OTC). The CC BY 4.0
> license does not extend to that material. The figure-by-figure inventory is in
> [`docs/creditos-figuras.md`](docs/creditos-figuras.md); check it before redistributing
> specific figures.

The proprietary well data used in some of the case studies are not distributed with the
book. The 3W dataset is public and distributed by Petrobras.

## Zenodo archive

This edition is preserved on Zenodo under the DOI
[10.5281/zenodo.22306796](https://doi.org/10.5281/zenodo.22306796). The
[`.zenodo.json`](.zenodo.json) file keeps the metadata used in the deposit.
