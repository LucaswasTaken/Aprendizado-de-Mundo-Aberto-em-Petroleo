// Testes do site agêntico do livro. Rode da pasta site/:  node --test "tests/*.test.mjs"
// Usam o runtime real e um modelo roteirizado; não chamam nenhum provedor de LLM.
import assert from "node:assert/strict";
import { readFile, readdir } from "node:fs/promises";
import test from "node:test";
import { ActionRegistry } from "../runtime/actions.js";
import { AgentNetwork, validateNetwork } from "../runtime/kernel.js";
import { runAgent } from "../runtime/runner.js";
import { TraceBus } from "../runtime/trace.js";
import { ScriptedModel } from "./scripted_model.mjs";
import { App, PaginaLivro } from "../livro.js";
import { registerActions } from "../site-actions.js";

const NOME = "livro_mundo_aberto";
const BASE = "http://localhost:8080";

async function carregar() {
  const config = JSON.parse(await readFile(new URL(`../${NOME}.network.json`, import.meta.url), "utf8"));
  const manifest = JSON.parse(await readFile(new URL("../agent-manifest.json", import.meta.url), "utf8"));
  return { config, manifest, network: new AgentNetwork(config, NOME) };
}

async function registro() {
  const r = new ActionRegistry();
  await registerActions({ register: r.register.bind(r, { base: BASE, network: NOME }) });
  return r;
}

function ref(r, nome) {
  for (const e of r.catalog({ base: BASE, network: NOME })) {
    if (e.name === nome) return e.ref;
  }
  throw new Error(`ação ${nome} não registrada`);
}

async function executar(r, nome, args) {
  const plano = r.prepare({ kind: "action", action: ref(r, nome), arguments: args });
  const recibos = await r.execute(plano, async () => true, "teste");
  return recibos[0].result;
}

test("a rede é válida, tem quatro agentes e o front_man do manifesto", async () => {
  const l = await carregar();
  assert.deepEqual(validateNetwork(l.network).errors, []);
  assert.equal(l.network.findFrontMan(), l.manifest.networks[0].front_man);
  const nomes = l.config.tools.map((t) => t.name);
  for (const n of ["guia_do_livro", "explicador_de_metodos", "guia_de_implementacao", "tradutor_de_trechos"]) {
    assert.ok(nomes.includes(n), n);
  }
});

test("as ações registradas são exatamente as do manifesto, todas de leitura", async () => {
  const l = await carregar();
  const r = await registro();
  const cat = r.catalog({ base: BASE, network: NOME });
  assert.deepEqual(cat.map((e) => e.name).sort(), [...l.manifest.actions.agentTools].sort());
  for (const e of cat) assert.equal(e.effect, "read");
});

test("a busca acha Mahalanobis no capítulo 12 e lê a seção", async () => {
  const r = await registro();
  const busca = await executar(r, "buscar_no_livro", { consulta: "distância de Mahalanobis" });
  assert.ok(busca.ok && busca.resultados.length > 0);
  assert.ok(busca.resultados.some((x) => x.id === "12"), JSON.stringify(busca.resultados.map((x) => x.id)));
  const alvo = busca.resultados.find((x) => x.id === "12");
  const secao = await executar(r, "ler_secao", { id: "12", secao: alvo.secao });
  assert.ok(secao.ok && secao.texto.length > 200);
});

test("capítulo inexistente é recusado pelo esquema ou pela página", async () => {
  const r = await registro();
  await assert.rejects(() => executar(r, "ver_capitulo", { id: "99" }));
  assert.equal(App.page.capitulo("99").ok, false);
  assert.equal(App.page.lerSecao("12", "Seção que não existe").ok, false);
});

test("o guia usa a busca como ferramenta e responde", async () => {
  const l = await carregar();
  const r = await registro();
  const modelo = new ScriptedModel([
    { tool: "website_buscar_no_livro", arguments: { consulta: "hidrato" } },
    { text: "O livro trata disso no Capítulo 2." },
  ]);
  const ctx = {
    network: l.network, manifest: l.manifest, actions: r, baseOrigin: BASE, displayOrigin: new URL(BASE).host,
    trace: new TraceBus(), isTop: true, frontMan: l.network.findFrontMan(), history: [], llm: modelo,
    confirmWebsiteActions: async () => true,
  };
  const res = await runAgent(ctx, ctx.frontMan, "Onde o livro fala de hidrato?", null, []);
  assert.ok(modelo.toolNames(0).includes("website_buscar_no_livro"));
  assert.equal(modelo.toolResults(1)[0].status, "succeeded");
  assert.match(res.text, /Capítulo/);
});

test("nenhum arquivo público tem chave de API", async () => {
  const publicos = ["agent-manifest.json", `${NOME}.network.json`, "links.json", "index.html", "site.js", "site-actions.js", "livro.js"];
  for (const f of publicos) {
    const t = await readFile(new URL(`../${f}`, import.meta.url), "utf8");
    assert.ok(!/\bsk-[A-Za-z0-9]{16,}/.test(t), `${f} parece ter uma chave`);
  }
  assert.ok((await readdir(new URL("../dados/", import.meta.url))).includes("livro.js"));
});

test("a busca BM25 põe a seção certa em primeiro lugar", () => {
  const r = App.page.buscar("distância de Mahalanobis como escore");
  assert.equal(r.resultados[0].id, "12");
  assert.match(r.resultados[0].secao, /Mahalanobis/);
});

test("sem implementações publicadas, a lista avisa e a leitura recusa", () => {
  const l = App.page.listarImplementacoes();
  if (l.total === 0) {
    assert.match(l.aviso, /ainda não foi publicada/);
    assert.equal(App.page.lerImplementacao("qualquer").ok, false);
  }
});

test("com implementações, a busca liga seção e código", () => {
  const dados = {
    ramo: "main", repositorio_livro: "https://github.com/x/livro",
    capitulos: [{ id: "12", rotulo: "Capítulo 12", titulo: "Novidade no espaço latente", parte: "A evolução",
      objetivos: [], secoes: ["A distância de Mahalanobis como escore"],
      trechos: [{ secao: "A distância de Mahalanobis como escore", indice: 0, texto: "A distância de Mahalanobis mede a novidade." }] }],
    implementacoes: [{ id: "mahalanobis_latente", tecnica: "Mahalanobis no espaço latente", capitulo: "12",
      secao: "A distância de Mahalanobis como escore", arquivo: "implementacoes/mahalanobis_latente.py",
      url: "https://github.com/x/livro/blob/main/implementacoes/mahalanobis_latente.py", descricao: "", como_rodar: "python -m implementacoes.mahalanobis_latente",
      codigo: "def escore(): ...", codigo_cortado: false }],
  };
  const p = new PaginaLivro(dados);
  assert.deepEqual(p.buscar("Mahalanobis").resultados[0].implementacoes, ["mahalanobis_latente"]);
  const lista = p.listarImplementacoes("12");
  assert.equal(lista.total, 1);
  assert.equal(lista.implementacoes[0].codigo, undefined);  // a lista não carrega o código
  assert.equal(p.lerImplementacao("mahalanobis_latente").codigo, "def escore(): ...");
});

test("o guia delega a tradução e o tradutor lê a seção antes", async () => {
  const l = await carregar();
  const r = await registro();
  const secao = App.page.capitulo("12").secoes[1];
  const modelo = new ScriptedModel([
    { tool: "tradutor_de_trechos", arguments: { request: `Translate chapter 12, section ${secao}` } },
    { tool: "website_ler_secao", arguments: { id: "12", secao } },
    { text: `Translation of Capítulo 12, section ${secao}: ...` },
    { text: "Here is the translation." },
  ]);
  const ctx = {
    network: l.network, manifest: l.manifest, actions: r, baseOrigin: BASE, displayOrigin: new URL(BASE).host,
    trace: new TraceBus(), isTop: true, frontMan: l.network.findFrontMan(), history: [], llm: modelo,
    confirmWebsiteActions: async () => true,
  };
  const res = await runAgent(ctx, ctx.frontMan, "Translate the Mahalanobis section into English", null, []);
  assert.ok(modelo.toolNames(0).includes("tradutor_de_trechos"));
  assert.ok(modelo.toolNames(1).includes("website_ler_secao"));
  assert.equal(modelo.toolResults(2)[0].status, "succeeded");
  assert.match(res.text, /translation/i);
});

test("a página tem as chaves de inglês para todo texto marcado", async () => {
  const { INGLES } = await import("../livro.js");
  const html = await readFile(new URL("../index.html", import.meta.url), "utf8");
  const chaves = [...html.matchAll(/data-i18n="([^"]+)"/g)].map((m) => m[1]);
  assert.ok(chaves.length >= 20);
  for (const c of chaves) assert.ok(INGLES[c], `falta a tradução de ${c}`);
});
