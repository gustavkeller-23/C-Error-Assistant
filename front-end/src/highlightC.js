const PALAVRAS_CONTROLE = new Set([
  "if", "else", "for", "while", "do", "switch", "case", "default",
  "break", "continue", "return", "goto",
]);

const PALAVRAS_TIPO = new Set([
  "int", "char", "float", "double", "void", "long", "short", "signed", "unsigned",
  "struct", "union", "enum", "typedef", "const", "static", "extern", "volatile",
  "register", "auto", "inline", "restrict", "sizeof", "_Bool", "bool",
  "size_t", "FILE", "NULL", "true", "false",
]);

const REGEX_TOKEN = new RegExp(
  [
    /(\/\*[\s\S]*?(?:\*\/|$))/.source,
    /(\/\/[^\n]*)/.source,
    /(#[ \t]*[A-Za-z]+)/.source,
    /("(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?)/.source,
    /(<[\w./]+>)/.source,
    /(\b(?:0[xX][\da-fA-F]+|\d+\.?\d*(?:[eE][+-]?\d+)?)[uUlLfF]*\b)/.source,
    /([A-Za-z_]\w*)/.source,
    /(\s+)/.source,
    /([\s\S])/.source,
  ].join("|"),
  "g"
);

function classificarIdentificador(nome, resto) {
  if (PALAVRAS_CONTROLE.has(nome)) return "controle";
  if (PALAVRAS_TIPO.has(nome)) return "tipo";
  if (/^\s*\(/.test(resto)) return "funcao";
  if (/^[A-Z][A-Z0-9_]+$/.test(nome)) return "macro";
  return "variavel";
}

function tokenizar(codigo) {
  const tokens = [];
  let ultimaDiretiva = null;
  let m;

  REGEX_TOKEN.lastIndex = 0;
  while ((m = REGEX_TOKEN.exec(codigo)) !== null) {
    const [texto, blocoComent, linhaComent, diretiva, string, header, numero, ident, espaco] = m;
    let tipo = "pontuacao";

    if (blocoComent || linhaComent) tipo = "comentario";
    else if (diretiva) tipo = "diretiva";
    else if (string) tipo = "string";
    else if (header) tipo = ultimaDiretiva === "include" ? "string" : "pontuacao";
    else if (numero) tipo = "numero";
    else if (ident) tipo = classificarIdentificador(ident, codigo.slice(REGEX_TOKEN.lastIndex, REGEX_TOKEN.lastIndex + 20));
    else if (espaco) tipo = null;

    if (header && tipo === "pontuacao") {
      // Sem #include antes, "<" é operador: reprocessa a partir do caractere seguinte.
      tokens.push({ tipo, texto: "<" });
      REGEX_TOKEN.lastIndex = m.index + 1;
      continue;
    }

    if (diretiva) ultimaDiretiva = diretiva.replace(/[#\s]/g, "");
    else if (texto.includes("\n")) ultimaDiretiva = null;

    tokens.push({ tipo, texto });
  }
  return tokens;
}

export function destacarC(codigo) {
  const linhas = [[]];
  for (const { tipo, texto } of tokenizar(codigo)) {
    const partes = texto.split("\n");
    partes.forEach((parte, i) => {
      if (i > 0) linhas.push([]);
      if (parte) linhas[linhas.length - 1].push({ tipo, texto: parte });
    });
  }
  return linhas;
}
