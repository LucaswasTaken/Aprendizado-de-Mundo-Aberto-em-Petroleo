"""Testa o extrator com um livro de mentira: capítulos, seções e as duas formas de achar implementações."""
import importlib.util
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("extrair", RAIZ / "scripts" / "extrair_livro.py")
extrair = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extrair)

CAP = r"""\chapter{Novidade no espaço latente}
\begin{objetivos}
\begin{itemize}
  \item usar a distância de Mahalanobis;
\end{itemize}
\end{objetivos}
\section{A distância de Mahalanobis como escore}
Texto com \emph{ênfase} e uma citação \cite{x}.
"""


def _livro(tmp: Path, com_indice: bool) -> Path:
    (tmp / "livro" / "capitulos").mkdir(parents=True)
    (tmp / "livro" / "apendices").mkdir(parents=True)
    (tmp / "livro" / "capitulos" / "cap12_mahalanobis.tex").write_text(CAP, encoding="utf-8")
    imp = tmp / "implementacoes"
    imp.mkdir()
    (imp / "mahalanobis_latente.py").write_text('"""Mahalanobis no espaço latente.\n\nCapítulo 12.\n"""\nx = 1\n', encoding="utf-8")
    (imp / "test_algo.py").write_text("def test(): pass\n", encoding="utf-8")
    if com_indice:
        (imp / "indice.json").write_text(json.dumps([{
            "id": "maha", "tecnica": "Mahalanobis", "capitulo": "12",
            "secao": "A distância de Mahalanobis como escore",
            "arquivo": "implementacoes/mahalanobis_latente.py", "descricao": "d", "como_rodar": "python x.py"}]),
            encoding="utf-8")
    return tmp


def test_capitulo_limpa_latex(tmp_path):
    c = extrair.capitulo(_livro(tmp_path, False) / "livro" / "capitulos" / "cap12_mahalanobis.tex", 12, None)
    assert c["titulo"] == "Novidade no espaço latente" and c["parte"] == "A evolução"
    assert c["objetivos"] == ["usar a distância de Mahalanobis;"]
    assert "ênfase" in c["trechos"][0]["texto"] and "cite" not in c["trechos"][0]["texto"]


def test_implementacoes_pela_docstring(tmp_path):
    imps = extrair.implementacoes(_livro(tmp_path, False), "implementacoes", "main")
    assert [i["id"] for i in imps] == ["mahalanobis_latente"]  # o arquivo de teste fica de fora
    assert imps[0]["capitulo"] == "12" and imps[0]["tecnica"] == "Mahalanobis no espaço latente."
    assert imps[0]["url"].endswith("/blob/main/implementacoes/mahalanobis_latente.py")
    assert "x = 1" in imps[0]["codigo"]


def test_implementacoes_pelo_indice(tmp_path):
    imps = extrair.implementacoes(_livro(tmp_path, True), "implementacoes", "revisao-edicao-impressa")
    assert imps[0]["id"] == "maha" and imps[0]["secao"].startswith("A distância")
    assert "/blob/revisao-edicao-impressa/" in imps[0]["url"]


def test_sem_pasta(tmp_path):
    assert extrair.implementacoes(tmp_path, "implementacoes", "main") == []
