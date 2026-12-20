# Agente do livro

Um site estático com um assistente que responde **só com o texto do livro**
*Aprendizado de Mundo Aberto em Poços de Petróleo*, cita capítulo e seção, diz o que não
sabe e aponta o PDF, o DOI e o repositório do 3W. Ele também lê as implementações em
Python da pasta [`../implementacoes`](../implementacoes) e explica como rodar cada
técnica no 3W.

O site publica, em JSON, uma rede de agentes e as ações que eles podem usar. Um runtime
em JavaScript roda essa rede no navegador de quem visita, com o modelo e a chave que essa
pessoa escolher. Nada roda num servidor do livro, e o site não guarda chave nenhuma.

## A rede

- `guia_do_livro` (entrada): estrutura do livro, capítulos e onde cada tema aparece;
  encaminha para os outros três.
- `explicador_de_metodos`: acha a seção, lê a seção inteira e explica, citando capítulo
  e seção.
- `guia_de_implementacao`: lê a seção da técnica e a implementação correspondente em
  `implementacoes/`, explica o código e como rodar no 3W. Adaptações sugeridas vêm
  marcadas como esboço não testado.
- `tradutor_de_trechos`: traduz uma seção exata para o inglês (ou outra língua), sem
  resumir, mantendo números, unidades e nomes de variáveis do 3W.

Todas as ações são de leitura: `ler_estado_do_livro`, `ver_capitulo`, `buscar_no_livro`
(BM25 sobre os trechos de cada seção, no navegador), `ler_secao`, `listar_implementacoes`
e `ler_implementacao`. O assistente não vende exemplares, não fala pelos autores, não
roda código e não dá orientação operacional para um poço real.

## Arquivos

| Peça | Arquivo |
|---|---|
| Página, sumário, busca, assistente e botão EN/PT | `site/index.html`, `site/livro.js`, `site/site.js`, `site/assistant.css` |
| Texto do livro em trechos por seção e as implementações | `site/dados/livro.js`, gerado por `scripts/extrair_livro.py` |
| Ações de leitura | `site/site-actions.js` |
| Rede de quatro agentes | `site/livro_mundo_aberto.hocon` → `site/livro_mundo_aberto.network.json` |
| Manifesto e arquivos de descoberta | `site/agent-manifest.json`, `site/links.json`, `site/agent-mcp.json`, `site/.well-known/` |
| Cabeçalhos para hospedagem estática | `site/_headers` |
| Runtime de navegador de referência (Apache 2.0, sem alteração) | `site/runtime/` |
| Testes do site e do extrator | `site/tests/`, `tests/` |
| Reconstrução e checagem | `scripts/montar.sh` |

## Como atualizar e testar

Pré-requisitos: Node 22 ou mais novo, git, Python 3 e pytest.

```bash
agente/scripts/montar.sh        # regenera o texto a partir deste repositório, monta a rede e testa
```

Só o texto e as implementações, sem montar a rede de novo:

```bash
python agente/scripts/extrair_livro.py --ramo NOME-DA-BRANCH
python -m pytest -q agente/tests
(cd agente/site && node --test "tests/*.test.mjs")
```

O extrator lê `implementacoes/indice.json` (id, técnica, capítulo, seção, arquivo,
descrição e como rodar). Sem o índice, ele lê cada `implementacoes/**/*.py` e usa a
primeira linha da docstring como nome e a primeira menção "Capítulo N" como capítulo.

## Como abrir

```bash
node agente/.ferramentas/agentic-web/skills/agentify-website/scripts/serve_site.mjs agente/site --port 8080
# abra http://127.0.0.1:8080/, abra as configurações do modelo e informe uma chave sua
```

O roteador de modelo padrão está em `site/agent-manifest.json` (`llm_router`) e pode ser
trocado. Em `localhost`, o runtime guarda a chave também num cookie que qualquer página
local pode ler; use uma chave com limite baixo de gasto e apague a configuração ao
terminar.

## Publicação

Qualquer hospedagem estática com HTTPS serve. Os arquivos públicos
(`agent-manifest.json`, a rede, `links.json`, `agent-mcp.json` e os de `.well-known/`)
precisam do cabeçalho `Access-Control-Allow-Origin: *`, e `runtime/sandbox-worker.js`
precisa da Content-Security-Policy de `site/_headers`. Publicar torna o assistente
público na internet, com o nome de todos os autores; vale combinar com os coautores
antes.

## Testes (20/12/2026)

- `python -m pytest -q agente/tests`: 4 testes do extrator.
- `node --test "tests/*.test.mjs"` em `agente/site`: 11 testes com o runtime real e um
  modelo roteirizado (rede válida, ações só de leitura, busca, implementações ligadas à
  seção e ao código, tradução, textos em inglês, nenhuma chave nos arquivos públicos).
- Não testado aqui: conversa com um modelo de verdade (precisa de uma chave) e a página
  aberta num navegador.

Avisos de terceiros em [`NOTICE.md`](NOTICE.md).
