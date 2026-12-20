// Página do livro: dados, busca e a lista de capítulos. O assistente e a página usam as
// mesmas funções (App.page), então o que o assistente responde é o que a página mostra.
import { LIVRO } from "./dados/livro.js";

const PARADAS = new Set(["a", "o", "as", "os", "de", "da", "do", "das", "dos", "e", "em", "no", "na", "nos", "nas",
  "um", "uma", "que", "qual", "quais", "como", "para", "por", "com", "se", "ao", "the", "of", "is", "what", "how"]);

function semAcento(texto) {
  return texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}

function termos(texto) {
  return semAcento(texto).split(/[^a-z0-9]+/).filter((t) => t.length > 1 && !PARADAS.has(t));
}

function recorte(texto, termo, largura = 420) {
  const i = Math.max(0, semAcento(texto).indexOf(termo));
  const ini = Math.max(0, i - largura / 3);
  const trecho = texto.slice(ini, ini + largura).trim();
  return (ini > 0 ? "… " : "") + trecho + (ini + largura < texto.length ? " …" : "");
}

export class PaginaLivro {
  constructor(dados) {
    this.dados = dados;
    this.porId = new Map(dados.capitulos.map((c) => [c.id, c]));
  }

  ids() {
    return this.dados.capitulos.map((c) => c.id);
  }

  idsImplementacoes() {
    return (this.dados.implementacoes || []).map((i) => i.id);
  }

  getState() {
    const d = this.dados;
    return {
      titulo: d.titulo,
      subtitulo: d.subtitulo,
      autores: d.autores,
      isbn: d.isbn,
      licenca: d.licenca,
      links: { pdf: d.pdf, doi: d.doi, repositorio_livro: d.repositorio_livro, repositorio_3w: d.repositorio_3w },
      implementacoes_publicadas: (d.implementacoes || []).length,
      capitulos: d.capitulos.map((c) => ({ id: c.id, rotulo: c.rotulo, titulo: c.titulo, parte: c.parte })),
    };
  }

  capitulo(id) {
    const c = this.porId.get(String(id));
    if (!c) {
      return { ok: false, reason: `Não há capítulo ou apêndice "${id}". Use um id de website_ler_estado_do_livro.` };
    }
    return { ok: true, id: c.id, rotulo: c.rotulo, titulo: c.titulo, parte: c.parte, objetivos: c.objetivos, secoes: c.secoes };
  }

  // Recuperação para o assistente (RAG): BM25 sobre os trechos, com reforço quando o termo
  // aparece no título da seção. Roda no navegador, sem servidor e sem embeddings.
  _indexar() {
    if (this.indice) return this.indice;
    const docs = [];
    const df = new Map();
    for (const c of this.dados.capitulos) {
      for (const t of c.trechos) {
        const tf = new Map();
        const ts = termos(t.texto);
        for (const x of ts) tf.set(x, (tf.get(x) || 0) + 1);
        for (const x of new Set(ts)) df.set(x, (df.get(x) || 0) + 1);
        docs.push({ c, t, tf, n: ts.length, titulo: new Set(termos(t.secao + " " + c.titulo)) });
      }
    }
    const media = docs.reduce((a, d) => a + d.n, 0) / Math.max(docs.length, 1);
    this.indice = { docs, df, media, total: docs.length };
    return this.indice;
  }

  buscar(consulta, limite = 5) {
    const ts = [...new Set(termos(consulta || ""))];
    if (!ts.length) {
      return { ok: false, reason: "Escreva ao menos uma palavra para buscar." };
    }
    const { docs, df, media, total } = this._indexar();
    const k1 = 1.4, b = 0.75;
    const achados = [];
    for (const d of docs) {
      let s = 0;
      for (const x of ts) {
        const f = d.tf.get(x) || 0;
        if (f) {
          const idf = Math.log(1 + (total - df.get(x) + 0.5) / (df.get(x) + 0.5));
          s += idf * (f * (k1 + 1)) / (f + k1 * (1 - b + b * d.n / media));
        }
        if (d.titulo.has(x)) s += 1.5;
      }
      if (s > 0) achados.push({ s, d });
    }
    achados.sort((a, z) => z.s - a.s);
    const vistos = new Set();
    const saida = [];
    for (const { d } of achados) {
      const chave = d.c.id + "|" + d.t.secao;
      if (vistos.has(chave)) continue;
      vistos.add(chave);
      const imp = this.implementacoesDo(d.c.id, d.t.secao).map((i) => i.id);
      saida.push({ id: d.c.id, rotulo: d.c.rotulo, capitulo: d.c.titulo, secao: d.t.secao,
        trecho: recorte(d.t.texto, ts.find((x) => semAcento(d.t.texto).includes(x)) || ts[0]),
        implementacoes: imp });
      if (saida.length >= limite) break;
    }
    return { ok: true, consulta, resultados: saida };
  }

  implementacoesDo(id, secao) {
    return (this.dados.implementacoes || []).filter((i) => i.capitulo === String(id) && (!secao || !i.secao || i.secao === secao));
  }

  listarImplementacoes(capitulo) {
    const todas = this.dados.implementacoes || [];
    const lista = capitulo ? todas.filter((i) => i.capitulo === String(capitulo)) : todas;
    return {
      ok: true,
      ramo: this.dados.ramo,
      repositorio: this.dados.repositorio_livro,
      total: lista.length,
      implementacoes: lista.map(({ codigo, codigo_cortado, ...resto }) => resto),
      aviso: todas.length ? undefined : "A pasta de implementações ainda não foi publicada no repositório do livro.",
    };
  }

  lerImplementacao(id) {
    const imp = (this.dados.implementacoes || []).find((i) => i.id === id);
    if (!imp) {
      return { ok: false, reason: `Não há implementação "${id}". Use um id de website_listar_implementacoes.` };
    }
    return { ok: true, ...imp };
  }

  lerSecao(id, secao) {
    const c = this.porId.get(String(id));
    if (!c) {
      return { ok: false, reason: `Não há capítulo ou apêndice "${id}".` };
    }
    const partes = c.trechos.filter((t) => t.secao === secao);
    if (!partes.length) {
      return { ok: false, reason: `O ${c.rotulo} não tem a seção "${secao}". Seções: ${c.secoes.join("; ")}` };
    }
    const texto = partes.sort((a, b) => a.indice - b.indice).map((t) => t.texto).join("");
    return { ok: true, id: c.id, rotulo: c.rotulo, capitulo: c.titulo, secao, texto: texto.slice(0, 7000), cortado: texto.length > 7000 };
  }
}

// Textos da página em inglês. O sumário e os trechos ficam em português, como o livro;
// o assistente traduz trechos quando pedem.
export const INGLES = {
  "nav.conteudo": "Content", "nav.capitulos": "Chapters", "nav.assistente": "Assistant", "nav.materiais": "Materials",
  "nav.fonte": "Source",
  "hero.sobre": "Open book · 2026 edition",
  "hero.sub": "From rule-based detection to explainability with language agents (book in Portuguese)",
  "hero.perguntar": "Ask the book", "hero.pdf": "Download PDF",
  "conteudo.h": "One problem, five approaches",
  "conteudo.p1": "This book follows the detection, segmentation and explanation of undesirable events in oil wells over several years. Each approach reveals the limits of the previous one.",
  "conteudo.p2": "Its common thread is the fall of three assumptions that practice disproves:",
  "hip.1": "that the set of known classes is closed;",
  "hip.2": "that detecting an event is the same as locating it in time;",
  "hip.3": "that a correct decision without a justification is a usable decision.",
  "org.h": "How the book is organized",
  "cap.sobre": "Contents", "cap.h": "Chapters and appendices (titles in Portuguese)",
  "busca.label": "Search the book's text (Portuguese keywords work best)", "busca.botao": "Search",
  "assist.h": "Ask the book",
  "assist.p": "The assistant answers from the book's text: what each chapter covers, where each method appears, how to reproduce the techniques on the public 3W dataset, and passages translated into English. It always cites chapter and section.",
  "assist.nota": "Your messages and the passages the assistant reads go to the model provider you choose in the settings below.",
  "mat.sobre": "Publishing and research", "mat.h": "Additional materials",
};

export class Idioma {
  static atual = "pt";
  static originais = new Map();

  static aplicar(lang) {
    Idioma.atual = lang;
    document.documentElement.lang = lang === "en" ? "en" : "pt-BR";
    for (const el of document.querySelectorAll("[data-i18n]")) {
      const chave = el.getAttribute("data-i18n");
      if (!Idioma.originais.has(chave)) Idioma.originais.set(chave, el.textContent);
      el.textContent = lang === "en" && INGLES[chave] ? INGLES[chave] : Idioma.originais.get(chave);
    }
    const botao = document.querySelector("#idioma");
    if (botao) {
      botao.textContent = lang === "en" ? "PT" : "EN";
      botao.setAttribute("aria-label", lang === "en" ? "Ler esta página em português" : "Read this page in English");
    }
  }

  static iniciar() {
    const botao = document.querySelector("#idioma");
    if (botao) botao.addEventListener("click", () => Idioma.aplicar(Idioma.atual === "en" ? "pt" : "en"));
    const pedido = new URLSearchParams(location.search).get("lang");
    if (pedido === "en" || (!pedido && (navigator.language || "").toLowerCase().startsWith("en"))) {
      Idioma.aplicar("en");
    }
  }
}

export class App {
  static page = new PaginaLivro(LIVRO);

  static render() {
    const lista = document.querySelector("#lista-capitulos");
    if (lista) {
      lista.textContent = "";
      for (const c of App.page.getState().capitulos) {
        const item = document.createElement("li");
        item.textContent = `${c.rotulo}: ${c.titulo} (${c.parte})`;
        lista.append(item);
      }
    }
    const form = document.querySelector("#busca-form");
    if (form) {
      form.addEventListener("submit", App.onBuscar);
    }
  }

  static onBuscar(evento) {
    evento.preventDefault();
    const campo = document.querySelector("#busca-termo");
    const saida = document.querySelector("#busca-resultados");
    const r = App.page.buscar(campo.value);
    saida.textContent = "";
    if (!r.ok) {
      saida.textContent = r.reason;
      return;
    }
    if (!r.resultados.length) {
      saida.textContent = Idioma.atual === "en" ? "Nothing found." : "Nada encontrado.";
      return;
    }
    for (const a of r.resultados) {
      const item = document.createElement("li");
      item.textContent = `${a.rotulo}, ${a.secao}: ${a.trecho}`;
      saida.append(item);
    }
  }
}

if (typeof document !== "undefined" && document.querySelector) {
  App.render();
  Idioma.iniciar();
}
