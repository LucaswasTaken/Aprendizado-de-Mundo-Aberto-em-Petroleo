"""Carga e preparação do 3W Dataset 2.0 com o 3W Toolkit (Capítulo 3 e Apêndice D).

O toolkit faz a leitura dos arquivos Parquet (``ParquetDataset``), a imputação
(``ImputeMissing``), o escalonamento (``Normalize``), o janelamento (``Windowing``) e a
partição estratificada por evento (``KFoldSplitter``). Este módulo só acrescenta o que
o livro precisa e o toolkit ainda não oferece: a política de procedência do livro, a
subamostragem, o rótulo de cada janela, a partição temporal 80/20 e a partição por poço.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np
import pandas as pd
from ThreeWToolkit.core.base_dataset import BaseDataset
from ThreeWToolkit.core.dataset_outputs import DatasetOutputs
from ThreeWToolkit.dataset import ParquetDataset, ParquetDatasetConfig
from ThreeWToolkit.feature_extraction import WindowingConfig
from ThreeWToolkit.preprocessing import ImputeMissingConfig, NormalizeConfig

#: Sensores usados na maior parte do livro (capítulos 9, 11 e 12).
SENSORES_LIVRO = ["P-PDG", "P-TPT", "T-TPT", "P-MON-CKP"]
#: Coluna de rótulo por amostra no 3W 2.0.
COLUNA_CLASSE = "class"
#: Abaixo deste número de instâncias reais, o livro completa a classe com simuladas.
MINIMO_REAIS = 30


@dataclass
class Evento:
    """Uma instância do 3W: sinal, rótulo por amostra e metadados."""

    sinal: pd.DataFrame
    rotulo: pd.Series
    classe: int
    procedencia: str
    arquivo: str
    poco: str | None = None
    metadados: dict = field(default_factory=dict)

    @property
    def anomalo(self) -> np.ndarray:
        """Máscara por amostra: 1 onde o rótulo não é normal (classe 0).

        No 3W 2.0, a primeira hora de toda instância real vem sem rótulo. Ela recebe o
        primeiro rótulo conhecido: normal na maioria das classes, e evento nas classes 3
        e 4, em que o trecho rotulado já começa no evento.
        """
        r = pd.to_numeric(self.rotulo, errors="coerce").ffill().bfill()
        return (r != 0).to_numpy(dtype=np.int8)

    @property
    def inicio_rotulado(self) -> int:
        """Posição da primeira amostra com rótulo."""
        return int(np.argmax(self.rotulo.notna().to_numpy()))


def _poco(nome: str) -> str | None:
    m = re.search(r"WELL-(\d+)", nome)
    return m.group(1) if m else None


def abrir_3w(
    caminho: str | Path,
    classes: Iterable[int] = range(10),
    procedencias: Sequence[str] = ("real",),
    sensores: Sequence[str] = SENSORES_LIVRO,
) -> ParquetDataset:
    """Abre o 3W Dataset 2.0 com o ``ParquetDataset`` do toolkit.

    ``caminho`` é a pasta ``dataset/`` de um clone do repositório do 3W; se ela não
    existir, o toolkit baixa o conjunto (o arquivo é grande).
    """
    return ParquetDataset(
        ParquetDatasetConfig(
            path=str(caminho),
            event_type=list(procedencias),
            target_class=list(classes),
            columns=list(sensores) + [COLUNA_CLASSE],
            target_column=None,
        )
    )


def subamostrar(df: pd.DataFrame, passo: int) -> pd.DataFrame:
    """Mantém uma linha a cada ``passo`` (o livro usa passo de 5 s nos caps. 11 e 12)."""
    return df.iloc[::passo] if passo > 1 else df


def carregar_eventos(
    caminho: str | Path,
    classes: Iterable[int] = range(10),
    procedencias: Sequence[str] = ("real",),
    sensores: Sequence[str] = SENSORES_LIVRO,
    passo: int = 1,
    max_por_classe: int | None = None,
) -> list[Evento]:
    """Lê os eventos, subamostra e imputa lacunas com o ``ImputeMissing`` do toolkit.

    Eventos com um sensor inteiramente ausente são descartados, porque não há valor
    para preencher (o toolkit levanta erro nesse caso).
    """
    dataset = abrir_3w(caminho, classes, procedencias, sensores)
    imputar = ImputeMissingConfig(strategy="ffill").build()
    eventos: list[Evento] = []
    por_classe: dict[int, int] = {}
    for i in range(len(dataset)):
        arquivo = dataset.files_events[i]
        classe = int(Path(arquivo).parent.name)
        if max_por_classe is not None and por_classe.get(classe, 0) >= max_por_classe:
            continue
        saida = dataset[i]
        df = subamostrar(saida.signal, passo)
        rotulo = df[COLUNA_CLASSE]
        sinal = df[list(sensores)].astype(float)
        if sinal.isna().all().any():
            continue
        try:
            sinal = imputar.transform(
                DatasetOutputs(signal=sinal, label=None, metadata={})
            ).signal.bfill()
        except RuntimeError:
            continue
        nome = Path(arquivo).name
        procedencia = str(saida.metadata.get("event_type", "")).lower() or (
            "real" if nome.startswith("WELL") else "simulated" if nome.startswith("SIMULATED") else "drawn"
        )
        eventos.append(
            Evento(sinal, rotulo, classe, procedencia, str(arquivo), _poco(nome), dict(saida.metadata))
        )
        por_classe[classe] = por_classe.get(classe, 0) + 1
    return eventos


def politica_do_livro(
    caminho: str | Path,
    classes: Iterable[int] = range(10),
    sensores: Sequence[str] = SENSORES_LIVRO,
    passo: int = 1,
    max_por_classe: int | None = None,
) -> list[Evento]:
    """Política de procedência do Apêndice D.

    Reais sempre; simuladas só nas classes com menos de 30 reais; desenhadas nunca. Com
    ``max_por_classe``, ficam os primeiros eventos de cada classe, com os reais na frente.
    """
    classes = list(classes)
    reais = carregar_eventos(caminho, classes, ("real",), sensores, passo)
    contagem = pd.Series([e.classe for e in reais]).value_counts()
    escassas = [c for c in classes if contagem.get(c, 0) < MINIMO_REAIS]
    simuladas = (
        carregar_eventos(caminho, escassas, ("simulated",), sensores, passo) if escassas else []
    )
    eventos = reais + simuladas
    if max_por_classe is None:
        return eventos
    vistos: dict[int, int] = {}
    limitados = []
    for e in eventos:
        vistos[e.classe] = vistos.get(e.classe, 0) + 1
        if vistos[e.classe] <= max_por_classe:
            limitados.append(e)
    return limitados


class EventosEmMemoria(BaseDataset):
    """Sinais já carregados, vistos como um dataset do toolkit (para ``Normalize.fit``)."""

    def __init__(self, sinais: list[pd.DataFrame]):
        self.sinais = sinais

    def __len__(self) -> int:
        return len(self.sinais)

    def __getitem__(self, i: int) -> DatasetOutputs:
        return DatasetOutputs(signal=self.sinais[i], label=None, metadata={})


class Escalonador:
    """Escalonamento ajustado só no treino.

    ``"zscore"`` usa o ``Normalize`` do toolkit (norma l2: média e desvio por sensor).
    ``"minmax"`` é Min-Max global por sensor, usado onde a saída do autoencoder é
    sigmoide (capítulo 7); o toolkit ainda não oferece Min-Max.
    """

    def __init__(self, metodo: str = "zscore"):
        if metodo not in ("zscore", "minmax"):
            raise ValueError("metodo deve ser 'zscore' ou 'minmax'")
        self.metodo = metodo
        self._norm = None
        self._min = self._max = None

    def ajustar(self, sinais: list[pd.DataFrame]) -> "Escalonador":
        if self.metodo == "zscore":
            self._norm = NormalizeConfig(norm="l2", exclude_features=[]).build()
            self._norm.fit(EventosEmMemoria(sinais))
        else:
            tudo = pd.concat(sinais)
            self._min, self._max = tudo.min(), tudo.max()
        return self

    def transformar(self, sinal: pd.DataFrame) -> pd.DataFrame:
        if self.metodo == "zscore":
            return self._norm.transform(
                DatasetOutputs(signal=sinal, label=None, metadata={})
            ).signal
        return (sinal - self._min) / (self._max - self._min).replace(0, 1.0)


def janelar(
    sinal: pd.DataFrame,
    tamanho: int,
    sobreposicao: float = 0.5,
    rotulo: Sequence | None = None,
    regra: str = "ultimo",
) -> tuple[np.ndarray, np.ndarray | None]:
    """Janelas completas de forma ``(n, tamanho, sensores)`` com o ``Windowing`` do toolkit.

    Se ``rotulo`` for dado (um valor por amostra), devolve também o rótulo de cada
    janela: ``"ultimo"`` (rótulo da última amostra, como o toolkit), ``"maioria"`` ou
    ``"amostras"`` (a máscara inteira, para segmentação).
    """
    if len(sinal) < tamanho:
        return np.empty((0, tamanho, sinal.shape[1])), None
    janelador = WindowingConfig(
        window_size=tamanho, overlap=sobreposicao, pad_start=False, label_strategy="last"
    ).build()
    saida = janelador.transform(DatasetOutputs(signal=sinal, label=None, metadata={}))
    x = saida.signal.to_numpy().reshape(-1, sinal.shape[1], tamanho).transpose(0, 2, 1)
    if rotulo is None:
        return x.astype(np.float32), None
    r = np.asarray(rotulo)
    inicios = np.arange(x.shape[0]) * janelador.step
    if regra == "ultimo":
        y = np.array([r[i + tamanho - 1] for i in inicios])
    elif regra == "maioria":
        y = np.array([pd.Series(r[i : i + tamanho]).mode().iloc[0] for i in inicios])
    elif regra == "amostras":
        y = np.stack([r[i : i + tamanho] for i in inicios])
    else:
        raise ValueError("regra deve ser 'ultimo', 'maioria' ou 'amostras'")
    return x.astype(np.float32), y


def particao_temporal(df: pd.DataFrame, fracao: float = 0.8) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Primeiros 80 % para treino e últimos 20 % para teste (capítulo 8)."""
    corte = int(len(df) * fracao)
    return df.iloc[:corte], df.iloc[corte:]


def dobras_por_evento(caminho: str | Path, eventos: list[Evento], n_dobras: int = 3, semente: int = 42):
    """Dobras estratificadas por classe sobre eventos, com o ``KFoldSplitter`` do toolkit.

    Devolve pares de listas de índices em ``eventos``. As janelas de um evento ficam
    sempre do mesmo lado.
    """
    from ThreeWToolkit.utils import KFoldSplitter

    arquivos = [Path(e.arquivo) for e in eventos]
    lista = ParquetDataset(
        ParquetDatasetConfig(
            path=str(caminho), split="list", file_list=arquivos,
            event_type=sorted({e.procedencia for e in eventos}),
            columns=[COLUNA_CLASSE], target_column=None,
        )
    )
    posicao = {str(Path(f)): i for i, f in enumerate(lista.files_events)}
    ordem = [posicao[str(a)] for a in arquivos]
    inversa = {p: i for i, p in enumerate(ordem)}
    divisor = KFoldSplitter(num_splits=n_dobras, random_state=semente, stratify_by=["event_class"])
    for treino, teste in divisor.split_data(lista):
        yield [inversa[i] for i in treino.indices], [inversa[i] for i in teste.indices]


def dobras_por_poco(eventos: list[Evento], n_dobras: int = 3):
    """Dobras em que nenhum poço aparece no treino e no teste ao mesmo tempo.

    O toolkit ainda não oferece partição por grupo; usa-se o ``GroupKFold`` do
    scikit-learn. Eventos sem poço (simulados) ficam sempre no treino.
    """
    from sklearn.model_selection import GroupKFold

    reais = [i for i, e in enumerate(eventos) if e.poco is not None]
    outros = [i for i, e in enumerate(eventos) if e.poco is None]
    grupos = [eventos[i].poco for i in reais]
    for tr, te in GroupKFold(n_dobras).split(reais, groups=grupos):
        yield [reais[i] for i in tr] + outros, [reais[i] for i in te]


def janelas_temporais(eventos: list[Evento], escalonador: Escalonador, passos: int, fracao: float = 0.8):
    """Janelas de treino e teste com a partição temporal 80/20 dentro de cada evento.

    O rótulo da janela é a classe do evento quando a janela tem amostra anômala, e 0
    (normal) quando não tem; assim o trecho normal antes do evento conta como normal.
    """
    saida = {"treino": ([], []), "teste": ([], [])}
    for e in eventos:
        sinal = escalonador.transformar(e.sinal)
        partes = particao_temporal(sinal.assign(_r=e.anomalo), fracao)
        for nome, parte in zip(("treino", "teste"), partes):
            x, m = janelar(parte.drop(columns="_r"), passos, 0.5, parte["_r"].to_numpy(), "amostras")
            if len(x):
                y = np.where(m.max(1) > 0, e.classe, 0)
                saida[nome][0].append(x)
                saida[nome][1].append(y)
    juntar = lambda par: (np.concatenate(par[0]), np.concatenate(par[1])) if par[0] else (None, None)
    return juntar(saida["treino"]), juntar(saida["teste"])


def janelas_do_3w(
    caminho: str | Path,
    classes: Iterable[int] = range(10),
    passos: int = 200,
    passo_amostragem: int = 5,
    sensores: Sequence[str] = SENSORES_LIVRO,
    max_por_classe: int | None = None,
    metodo_escala: str = "zscore",
):
    """Atalho: carrega com a política do livro, escala no treino e janela com partição 80/20.

    O escalonador é ajustado só nos 80 % iniciais de cada evento. Devolve
    ``(x_treino, y_treino, x_teste, y_teste, eventos, escalonador)``.
    """
    eventos = politica_do_livro(caminho, classes, sensores, passo_amostragem, max_por_classe)
    esc = Escalonador(metodo_escala).ajustar([particao_temporal(e.sinal)[0] for e in eventos])
    (xtr, ytr), (xte, yte) = janelas_temporais(eventos, esc, passos)
    return xtr, ytr, xte, yte, eventos, esc
