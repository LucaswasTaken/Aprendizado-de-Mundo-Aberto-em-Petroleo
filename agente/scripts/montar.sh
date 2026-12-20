#!/usr/bin/env bash
# Reconstrói e confere o agente do livro.
#   agente/scripts/montar.sh [/caminho/do/repositorio/do/livro] [branch-do-livro]
# Sem argumentos, usa este repositório e a branch atual.
# 1. regenera site/dados/livro.js a partir do LaTeX do livro e de implementacoes/;
# 2. roda os testes do extrator;
# 3. baixa o agentic-web na versão fixada, para usar o build oficial da rede;
# 4. gera a rede (.network.json, bridge e arquivos de descoberta) a partir do .hocon;
# 5. roda os testes do site e a verificação dos arquivos públicos num servidor local.
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
LIVRO="${1:-$(cd "$RAIZ/.." && pwd)}"
RAMO="${2:-$(git -C "$LIVRO" rev-parse --abbrev-ref HEAD 2>/dev/null || echo main)}"
VERSAO_AGENTIC_WEB="588a6b150af31d513a3a8df1be2349d51eabeb58"
FERRAMENTAS="$RAIZ/.ferramentas/agentic-web"

python3 "$RAIZ/scripts/extrair_livro.py" "$LIVRO" --ramo "$RAMO"
python3 -m pytest -q "$RAIZ/tests"   # precisa de: pip install pytest

if [ ! -d "$FERRAMENTAS/.git" ]; then
  git clone --quiet https://github.com/cognizant-ai-labs/agentic-web.git "$FERRAMENTAS"
fi
git -C "$FERRAMENTAS" fetch --quiet origin "$VERSAO_AGENTIC_WEB" || true
git -C "$FERRAMENTAS" checkout --quiet "$VERSAO_AGENTIC_WEB"
SKILL="$FERRAMENTAS/skills/agentify-website"

cd "$RAIZ/site"
node "$SKILL/scripts/build_network.mjs" livro_mundo_aberto.hocon --manifest agent-manifest.json
node --test "tests/*.test.mjs"

node "$SKILL/scripts/serve_site.mjs" . --port 8080 > "$RAIZ/.ferramentas/servidor.log" 2>&1 &
SERVIDOR=$!
trap 'kill $SERVIDOR 2>/dev/null || true' EXIT
sleep 2
( cd "$FERRAMENTAS" && node conformance/check_site.mjs http://127.0.0.1:8080/ --files-only ) || true
echo
echo "Para abrir o site:  node $SKILL/scripts/serve_site.mjs $RAIZ/site --port 8080"
