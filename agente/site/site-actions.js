// Registra as funções da página como ações do assistente. Só as que estão em
// "actions.agentTools" do agent-manifest.json viram ferramentas (website_<nome>).
// Todas só leem: o livro não tem carrinho, reserva nem cadastro.
import { App } from "./livro.js";

class AcoesDoLivro {
  static registerActions(actions) {
    actions.register(AcoesDoLivro.estado());
    actions.register(AcoesDoLivro.capitulo());
    actions.register(AcoesDoLivro.busca());
    actions.register(AcoesDoLivro.secao());
    actions.register(AcoesDoLivro.implementacoes());
    actions.register(AcoesDoLivro.implementacao());
  }

  static estado() {
    return {
      name: "ler_estado_do_livro",
      description: "Lê os dados do livro nesta página: título, autores, ISBN, licença, links do PDF, do DOI e do repositório 3W, e a lista de capítulos e apêndices com seus ids. Chame antes de responder sobre o livro, sua estrutura ou onde baixá-lo.",
      effect: "read",
      inputSchema: { type: "object", properties: {}, additionalProperties: false },
      execute: () => App.page.getState(),
    };
  }

  static capitulo() {
    return {
      name: "ver_capitulo",
      description: "Mostra os objetivos de aprendizagem e as seções de um capítulo ou apêndice, pelo id que website_ler_estado_do_livro devolve (1 a 18, ou A a E).",
      effect: "read",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        required: ["id"],
        properties: { id: { type: "string", enum: App.page.ids(), description: "Id do capítulo (1 a 18) ou do apêndice (A a E)." } },
      },
      execute: (args) => App.page.capitulo(args.id),
    };
  }

  static busca() {
    return {
      name: "buscar_no_livro",
      description: "Busca palavras no texto do livro e devolve até 5 trechos com capítulo e seção. Use para achar onde um método, métrica, evento ou termo é tratado antes de explicar.",
      effect: "read",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        required: ["consulta"],
        properties: {
          consulta: { type: "string", minLength: 2, maxLength: 120, description: "Palavras-chave em português, como 'distância de Mahalanobis' ou 'hidrato'." },
          limite: { type: "integer", minimum: 1, maximum: 5, description: "Quantos trechos devolver." },
        },
      },
      execute: (args) => App.page.buscar(args.consulta, args.limite || 5),
    };
  }

  static secao() {
    return {
      name: "ler_secao",
      description: "Lê o texto de uma seção de um capítulo, pelo id do capítulo e pelo título exato da seção que website_ver_capitulo ou website_buscar_no_livro devolveram.",
      effect: "read",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        required: ["id", "secao"],
        properties: {
          id: { type: "string", enum: App.page.ids(), description: "Id do capítulo ou apêndice." },
          secao: { type: "string", minLength: 1, maxLength: 200, description: "Título exato da seção." },
        },
      },
      execute: (args) => App.page.lerSecao(args.id, args.secao),
    };
  }
}

AcoesDoLivro.implementacoes = function () {
  return {
    name: "listar_implementacoes",
    description: "Lista as implementações em Python das técnicas do livro, para reproduzir no 3W: id, técnica, capítulo, seção, arquivo no repositório do livro e como rodar. Filtre por capítulo quando souber. Se a lista vier vazia, a pasta ainda não foi publicada.",
    effect: "read",
    inputSchema: {
      type: "object",
      additionalProperties: false,
      properties: { capitulo: { type: "string", enum: App.page.ids(), description: "Id do capítulo (1 a 18) ou do apêndice (A a E)." } },
    },
    execute: (args) => App.page.listarImplementacoes(args.capitulo),
  };
};

AcoesDoLivro.implementacao = function () {
  const ids = App.page.idsImplementacoes();
  return {
    name: "ler_implementacao",
    description: "Lê o código-fonte de uma implementação, pelo id que website_listar_implementacoes devolve, com o link do arquivo e as instruções de execução.",
    effect: "read",
    inputSchema: {
      type: "object",
      additionalProperties: false,
      required: ["id"],
      properties: {
        id: ids.length
          ? { type: "string", enum: ids, description: "Id da implementação." }
          : { type: "string", minLength: 1, maxLength: 80, description: "Id da implementação." },
      },
    },
    execute: (args) => App.page.lerImplementacao(args.id),
  };
};

export const registerActions = AcoesDoLivro.registerActions;
