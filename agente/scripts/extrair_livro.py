"""Extrai capítulos, objetivos, seções e implementações do livro para o site agêntico.

    python agente/scripts/extrair_livro.py [/caminho/do/livro] [--ramo agente-do-livro] [--implementacoes implementacoes]

Gera site/dados/livro.js (módulo ES com os dados). Rode de novo depois de cada revisão do
livro, para o assistente responder com o texto e o código da edição atual.

Implementações em Python (uma por técnica, para reproduzir no 3W) são lidas, nesta ordem:
1. `<pasta>/indice.json`: lista de {"id", "tecnica", "capitulo", "secao", "arquivo",
   "descricao", "como_rodar"}; "arquivo" é relativo à raiz do repositório do livro;
2. sem índice, cada `<pasta>/**/*.py` que não seja teste nem __init__: a primeira linha
   da docstring vira o nome da técnica e a primeira menção "Capítulo N" vira o capítulo.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
from pathlib import Path

PARTES = {
    "Fundamentos": range(1, 7),
    "A base: da regra ao mundo aberto": range(7, 10),
    "A evolução": range(10, 13),
    "A explicabilidade": range(13, 16),
    "Síntese e prática": range(16, 19),
}
MAX_TRECHO = 1400  # caracteres por trecho de busca
MAX_CODIGO = 16000  # caracteres de código por implementação
REPO = "https://github.com/LucaswasTaken/Aprendizado-de-Mundo-Aberto-em-Petroleo"


def limpar(tex: str) -> str:
    t = re.sub(r"(?<!\\)%.*", "", tex)
    t = re.sub(r"\\begin\{(figure|table|tikzpicture|lstlisting)\*?\}.*?\\end\{\1\*?\}", " ", t, flags=re.S)
    t = re.sub(r"\\(label|ref|eqref|cref|Cref|cite|citep|citet|index|includegraphics)(\[[^\]]*\])?\{[^}]*\}", "", t)
    t = re.sub(r"\\begin\{[^}]*\}(\[[^\]]*\])?|\\end\{[^}]*\}", " ", t)
    for _ in range(3):
        t = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?\{([^{}]*)\}", r"\2", t)
    t = re.sub(r"\\item\b", "•", t)
    t = re.sub(r"\\[a-zA-Z]+\*?", " ", t)
    t = t.replace("---", "—").replace("--", "–").replace("~", " ").replace("``", "“").replace("''", "”")
    t = re.sub(r"[{}]", "", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n\n", t)
    t = re.sub(r"(?<!\n)\n(?!\n)", " ", t)
    return t.strip()


def parte_de(n: int) -> str:
    for nome, faixa in PARTES.items():
        if n in faixa:
            return nome
    return "Apêndices"


def capitulo(caminho: Path, numero: int, apendice: str | None) -> dict:
    tex = caminho.read_text(encoding="utf-8")
    titulo = limpar(re.search(r"\\chapter\*?\{([^}]*)\}", tex).group(1))
    obj = re.search(r"\\begin\{objetivos\}(.*?)\\end\{objetivos\}", tex, re.S)
    objetivos = [limpar(x) for x in re.findall(r"\\item\s+(.*?)(?=\\item|\\end\{itemize\})", obj.group(1), re.S)] if obj else []
    pedacos = re.split(r"\\section\*?\{([^}]*)\}", tex)
    secoes = []
    for i in range(1, len(pedacos), 2):
        nome = limpar(pedacos[i])
        texto = limpar(pedacos[i + 1])
        secoes.append({"titulo": nome, "texto": texto})
    ident = apendice or str(numero)
    return {
        "id": ident,
        "rotulo": f"Apêndice {apendice}" if apendice else f"Capítulo {numero}",
        "titulo": titulo,
        "parte": "Apêndices" if apendice else parte_de(numero),
        "objetivos": objetivos,
        "secoes": [s["titulo"] for s in secoes],
        "trechos": [
            {"secao": s["titulo"], "indice": j, "texto": s["texto"][k:k + MAX_TRECHO]}
            for s in secoes for j, k in enumerate(range(0, max(len(s["texto"]), 1), MAX_TRECHO))
        ],
    }


def _slug(texto: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", texto.lower()).strip("_")


def implementacoes(raiz: Path, pasta: str, ramo: str) -> list[dict]:
    base = raiz / pasta
    if not base.is_dir():
        return []
    itens: list[dict] = []
    indice = base / "indice.json"
    if indice.exists():
        brutos = json.loads(indice.read_text(encoding="utf-8"))
    else:
        brutos = []
        for f in sorted(base.rglob("*.py")):
            if f.name == "__init__.py" or f.name.startswith("test"):
                continue
            doc = ast.get_docstring(ast.parse(f.read_text(encoding="utf-8"))) or ""
            primeira = doc.strip().splitlines()[0] if doc.strip() else f.stem
            cap = re.search(r"Cap[íi]tulo\s+(\d+)", doc)
            brutos.append({"id": f.stem, "tecnica": primeira, "capitulo": cap.group(1) if cap else "",
                           "secao": "", "arquivo": str(f.relative_to(raiz)), "descricao": doc.strip()[:600],
                           "como_rodar": ""})
    for b in brutos:
        arq = raiz / b["arquivo"]
        codigo = arq.read_text(encoding="utf-8") if arq.exists() else ""
        itens.append({
            "id": _slug(str(b.get("id") or Path(b["arquivo"]).stem)),
            "tecnica": b.get("tecnica", ""),
            "capitulo": str(b.get("capitulo", "")),
            "secao": b.get("secao", ""),
            "arquivo": b["arquivo"],
            "url": f"{REPO}/blob/{ramo}/{b['arquivo']}",
            "descricao": b.get("descricao", ""),
            "como_rodar": b.get("como_rodar", ""),
            "codigo": codigo[:MAX_CODIGO],
            "codigo_cortado": len(codigo) > MAX_CODIGO,
        })
    return itens


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("livro", type=Path, nargs="?", default=Path(__file__).resolve().parents[2],
                    help="pasta do repositório do livro (padrão: este repositório)")
    ap.add_argument("--ramo", default="main", help="branch do livro de onde vêm os links do código")
    ap.add_argument("--implementacoes", default="implementacoes", help="pasta das implementações, relativa ao livro")
    ap.add_argument("--saida", type=Path, default=Path(__file__).resolve().parent.parent / "site" / "dados" / "livro.js")
    a = ap.parse_args()
    raiz = a.livro
    caps = []
    for f in sorted((raiz / "livro" / "capitulos").glob("cap*.tex")):
        caps.append(capitulo(f, int(f.name[3:5]), None))
    for f in sorted((raiz / "livro" / "apendices").glob("ap*.tex")):
        caps.append(capitulo(f, 0, f.name[2]))
    imps = implementacoes(raiz, a.implementacoes, a.ramo)
    livro = {
        "titulo": "Aprendizado de Mundo Aberto em Poços de Petróleo",
        "subtitulo": "Da detecção baseada em regras à explicabilidade por agentes de linguagem",
        "autores": ["Lucas Gouveia Omena Lopes", "Thales Miranda de Almeida Vieira", "Eduardo Toledo de Lima Junior",
                    "William Wagner Matos Lira", "Pedro Esteves Aranha", "Ricardo Emanuel Vaz Vargas"],
        "isbn": "978-65-02-28836-8",
        "doi": "https://doi.org/10.5281/zenodo.22306796",
        "licenca": "CC BY 4.0",
        "pdf": f"{REPO}/blob/main/dist/Aprendizado-de-Mundo-Aberto-em-Petroleo.pdf",
        "repositorio_livro": REPO,
        "repositorio_3w": "https://github.com/petrobras/3W",
        "ramo": a.ramo,
        "capitulos": caps,
        "implementacoes": imps,
    }
    destino = a.saida
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("// Gerado por scripts/extrair_livro.py. Não edite à mão.\nexport const LIVRO = "
                       + json.dumps(livro, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    n = sum(len(c["trechos"]) for c in caps)
    print(f"{len(caps)} capítulos e apêndices, {n} trechos, {len(imps)} implementações -> {destino} "
          f"({destino.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
