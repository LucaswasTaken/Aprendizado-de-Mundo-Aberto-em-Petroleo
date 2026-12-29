# Métricas, perfis e prompt da camada de linguagem (Capítulo 14)

Treze métricas por sensor entre base e evento, relação P-PDG x P-TPT e sensor dominante, perfis de classe com IQR em duas passagens, prompt com três candidatas e novidade, validação da resposta e chamada opcional a um modelo por API compatível com OpenAI.

- **Seção do livro:** As treze métricas; Perfis de classe; O prompt
- **Arquivo:** `cap14_agente/agente.py`
- **Como rodar:** `PYTHONPATH=implementacoes python implementacoes/exemplos/cap14_agente.py --dataset CAMINHO`

## O que difere do livro

- Nas classes 3 e 4 o 3W não tem trecho normal rotulado; o exemplo usa como base a primeira hora, que vem sem rótulo.
- A chamada ao modelo só acontece com `AGENTE_ENDERECO`, `AGENTE_CHAVE` e `AGENTE_MODELO` definidos. O livro usou o Qwen3.5-397B-A17B via NVIDIA NIM; o identificador exato do endpoint não está documentado.
- A métrica `behavior` é uma heurística desta implementação, porque o livro só a descreve como "descrição qualitativa da forma".
- Os cortes de `rate` (0,01 e 0,002) foram definidos sobre sinais normalizados; o exemplo normaliza antes.
