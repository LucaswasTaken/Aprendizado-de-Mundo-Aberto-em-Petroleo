#!/usr/bin/env python3
"""Envia o PDF do livro ao Zenodo como nova versão do registro existente.

Uso (no workflow de compilação, ao publicar uma tag v*):

    python3 scripts/zenodo_nova_versao.py --pdf dist/livro.pdf --versao 1.1

A chave vem da variável de ambiente ZENODO_TOKEN (um segredo do repositório).
Sem ela, o script avisa e sai sem erro, sem tocar no Zenodo.

O que ele faz:
1. encontra a versão mais recente do registro (por padrão, o da versão 1.0);
   se ela já tiver o mesmo número de versão, avisa e sai sem enviar nada;
   se já houver um rascunho de nova versão aberto no Zenodo, para com um aviso,
   sem mexer nele;
2. cria um rascunho de nova versão desse registro, sob o mesmo DOI global;
3. tira do rascunho os arquivos herdados e envia o PDF novo;
4. mantém os metadados herdados do registro e troca só a versão e a data;
5. publica a nova versão (ou deixa o rascunho, com --so-rascunho).

Só usa a biblioteca padrão do Python.
"""

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

API_PADRAO = "https://zenodo.org/api"
REGISTRO_PADRAO = "22306796"  # versão 1.0; o DOI global é 10.5281/zenodo.22306795


class Zenodo:
    def __init__(self, api, token):
        self.api = api.rstrip("/")
        self.token = token

    def pedir(self, metodo, url, dados=None, tipo="application/json"):
        if not url.startswith("http"):
            url = self.api + url
        corpo = None
        cabecalhos = {"Authorization": f"Bearer {self.token}"}
        if dados is not None:
            if tipo == "application/json":
                corpo = json.dumps(dados).encode("utf-8")
            else:
                corpo = dados
            cabecalhos["Content-Type"] = tipo
        pedido = urllib.request.Request(url, data=corpo, method=metodo, headers=cabecalhos)
        try:
            with urllib.request.urlopen(pedido, timeout=300) as resposta:
                texto = resposta.read()
        except urllib.error.HTTPError as erro:
            detalhe = erro.read().decode("utf-8", "replace")[:2000]
            raise SystemExit(f"Zenodo respondeu {erro.code} em {metodo} {url}: {detalhe}")
        return json.loads(texto) if texto else {}


def normalizar(versao):
    return "".join(str(versao or "").split()).lstrip("vV")


def versao_mais_recente(z, registro):
    """Id e número de versão da versão mais recente do mesmo registro conceitual."""
    dados = z.pedir("GET", f"/records/{registro}/versions/latest")
    metadados = dados.get("metadata", {})
    return str(dados["id"]), metadados.get("version", "")


def rascunho_aberto(z, registro):
    """Id de um rascunho de nova versão já aberto para o registro, se houver."""
    dados = z.pedir("GET", f"/deposit/depositions/{registro}")
    rascunho = dados.get("links", {}).get("latest_draft", "")
    if not rascunho:
        return None
    id_rascunho = rascunho.rstrip("/").rsplit("/", 1)[-1]
    return None if id_rascunho == str(registro) else id_rascunho


def criar_rascunho(z, registro):
    dados = z.pedir("POST", f"/deposit/depositions/{registro}/actions/newversion")
    rascunho = dados.get("links", {}).get("latest_draft")
    if rascunho:
        dados = z.pedir("GET", rascunho)
    return dados


def trocar_arquivo(z, rascunho, pdf, nome):
    for arquivo in z.pedir("GET", rascunho["links"]["files"]) or []:
        z.pedir("DELETE", arquivo["links"]["self"])
    balde = rascunho["links"]["bucket"]
    with open(pdf, "rb") as f:
        conteudo = f.read()
    destino = f"{balde}/{urllib.parse.quote(nome)}"
    z.pedir("PUT", destino, conteudo, tipo="application/octet-stream")


DATA_ISO = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
TIPOS_DE_DATA = {"Collected", "Valid", "Withdrawn"}


def datas_validas(datas):
    """Separa as datas que a API de depósito aceita das que ela recusa.

    O Zenodo devolve no rascunho datas herdadas do registro num formato que a mesma
    API recusa ao salvar ("Invalid date provided."). Ficam só as entradas com início
    ou fim em AAAA, AAAA-MM ou AAAA-MM-DD e um tipo aceito.
    """
    aceitas, recusadas = [], []
    for item in datas or []:
        if not isinstance(item, dict):
            recusadas.append(item)
            continue
        limpo = {k: item[k] for k in ("start", "end", "type", "description") if item.get(k)}
        limites = [limpo.get("start"), limpo.get("end")]
        ok = (any(limites)
              and all(DATA_ISO.match(str(x)) for x in limites if x)
              and limpo.get("type") in TIPOS_DE_DATA)
        (aceitas if ok else recusadas).append(limpo if ok else item)
    return aceitas, recusadas


def atualizar_metadados(z, rascunho, versao, data):
    metadados = dict(rascunho.get("metadata", {}))
    metadados.pop("doi", None)  # o Zenodo atribui o DOI da nova versão
    metadados.pop("prereserve_doi", None)
    if "dates" in metadados:
        aceitas, recusadas = datas_validas(metadados.pop("dates"))
        if aceitas:
            metadados["dates"] = aceitas
        if recusadas:
            print(f"::warning::{len(recusadas)} data(s) herdada(s) fora do formato aceito "
                  f"ficaram fora da nova versão: {json.dumps(recusadas, ensure_ascii=False)}")
    metadados["version"] = versao
    metadados["publication_date"] = data
    z.pedir("PUT", rascunho["links"]["self"], {"metadata": metadados})
    return metadados


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--pdf", required=True, help="PDF a enviar")
    p.add_argument("--versao", required=True, help="número da versão, por exemplo 1.1")
    p.add_argument("--nome", default="Aprendizado-de-Mundo-Aberto-em-Petroleo.pdf",
                   help="nome do arquivo no Zenodo")
    p.add_argument("--registro", default=os.environ.get("ZENODO_REGISTRO", REGISTRO_PADRAO),
                   help="id de qualquer versão do registro (padrão: a 1.0)")
    p.add_argument("--data", default=dt.date.today().isoformat(), help="data de publicação")
    p.add_argument("--so-rascunho", action="store_true",
                   help="deixa a nova versão como rascunho, sem publicar")
    args = p.parse_args(argv)

    token = os.environ.get("ZENODO_TOKEN", "").strip()
    if not token:
        print("::warning::ZENODO_TOKEN não configurado; nada foi enviado ao Zenodo.")
        return 0
    if not os.path.isfile(args.pdf):
        raise SystemExit(f"PDF não encontrado: {args.pdf}")

    versao = normalizar(args.versao)
    z = Zenodo(os.environ.get("ZENODO_API", API_PADRAO), token)

    atual, versao_atual = versao_mais_recente(z, args.registro)
    print(f"Versão mais recente no Zenodo: registro {atual}, versão {versao_atual or '?'}")
    if normalizar(versao_atual) == versao:
        print(f"::warning::A versão {versao} já está publicada no Zenodo; nada foi enviado.")
        return 0
    aberto = rascunho_aberto(z, atual)
    if aberto:
        print(f"::error::Já existe um rascunho de nova versão aberto no Zenodo ({aberto}). "
              "Publique ou descarte esse rascunho no site do Zenodo e rode de novo; "
              "nada foi enviado e o rascunho não foi alterado.")
        return 1
    rascunho = criar_rascunho(z, atual)
    print(f"Rascunho da nova versão: {rascunho.get('id')}")
    trocar_arquivo(z, rascunho, args.pdf, args.nome)
    atualizar_metadados(z, rascunho, versao, args.data)

    if args.so_rascunho:
        print("Rascunho pronto no Zenodo, sem publicar.")
        return 0
    publicado = z.pedir("POST", rascunho["links"]["publish"])
    print(f"Versão {versao} publicada: DOI {publicado.get('doi', '?')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
