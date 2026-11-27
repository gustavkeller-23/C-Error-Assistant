import React, { useState, useRef, useEffect, useMemo } from "react";
import "./App.css";
import { destacarC } from "./highlightC";
import { buscarCategoria } from "./categorias";

const API_BASE = process.env.REACT_APP_API_URL || "http://localhost:8000";

const EXEMPLOS = [
  {
    nome: "Ponto e vírgula",
    codigo: `#include <stdio.h>

int main(void) {
    int x = 10
    printf("%d\\n", x);
    return 0;
}
`,
  },
  {
    nome: "Variável não declarada",
    codigo: `#include <stdio.h>

int main(void) {
    int soma = 0;
    for (int i = 0; i < 10; i++) {
        soma += i;
    }
    printf("%d\\n", total);
    return 0;
}
`,
  },
  {
    nome: "Ponteiro",
    codigo: `#include <stdio.h>

int main(void) {
    int valor = 5;
    int *p = valor;
    printf("%d\\n", *p);
    return 0;
}
`,
  },
  {
    nome: "Argumentos de função",
    codigo: `#include <stdio.h>

int maior(int a, int b) {
    return a > b ? a : b;
}

int main(void) {
    printf("%d\\n", maior(3));
    return 0;
}
`,
  },
  {
    nome: "Código correto",
    codigo: `#include <stdio.h>

int main(void) {
    printf("Hello, world!\\n");
    return 0;
}
`,
  },
];

const PREFIXO_ML_GLOBAL = "(Padrões globais aprendidos pelo modelo:";
const PREFIXO_ML_UNICO = "Padrões de erro identificados pelo modelo:";
const REGEX_ERRO_GCC = /^Linha (\d+): (.+?) — (.*)$/;

// Mantenha em sincronia com o formato montado em API/modelo.py (analisar_codigo).
function interpretarResposta(texto) {
  const problemas = [];
  const categoriasML = [];
  const vistos = new Set();
  let textoLivre = [];

  for (const bloco of texto.split("\n")) {
    const linha = bloco.trim();
    if (!linha) continue;

    if (linha.startsWith(PREFIXO_ML_GLOBAL) || linha.startsWith(PREFIXO_ML_UNICO)) {
      const lista = linha
        .replace(PREFIXO_ML_GLOBAL, "")
        .replace(PREFIXO_ML_UNICO, "")
        .replace(/\)$/, "");
      categoriasML.push(...lista.split(",").map((s) => s.trim()).filter(Boolean));
      continue;
    }

    for (const parte of linha.split(" | ")) {
      const m = parte.match(REGEX_ERRO_GCC);
      if (!m) {
        textoLivre.push(parte);
        continue;
      }
      const chave = parte.trim();
      if (vistos.has(chave)) continue;
      vistos.add(chave);
      problemas.push({ linha: Number(m[1]), categoria: m[2], mensagem: m[3] });
    }
  }

  return { problemas, categoriasML, textoLivre };
}

function BlocoCodigo({ codigo, variante }) {
  return (
    <pre className={`ca-bloco ca-bloco--${variante}`}>
      {destacarC(codigo).map((tokens, i) => (
        <div key={i}>
          {tokens.length === 0
            ? " "
            : tokens.map((t, j) => (
                <span key={j} className={t.tipo ? `tk-${t.tipo}` : undefined}>
                  {t.texto}
                </span>
              ))}
        </div>
      ))}
    </pre>
  );
}

function PadroesML({ titulo, categorias }) {
  const [aberta, setAberta] = useState(null);
  const info = aberta ? buscarCategoria(aberta) : null;

  return (
    <div className="ca-ml">
      <span className="ca-ml-label">{titulo} · clique para ver um exemplo</span>
      <div className="ca-ml-tags">
        {categorias.map((c) => (
          <button
            key={c}
            type="button"
            className={`ca-ml-tag${aberta === c ? " ca-ml-tag--ativa" : ""}`}
            onClick={() => setAberta(aberta === c ? null : c)}
            aria-expanded={aberta === c}
          >
            {buscarCategoria(c)?.titulo || c}
          </button>
        ))}
      </div>

      {aberta && (
        <div className="ca-exemplo">
          {info ? (
            <>
              <p className="ca-exemplo-descricao">{info.descricao}</p>
              <div className="ca-exemplo-grid">
                <div>
                  <span className="ca-exemplo-rotulo ca-exemplo-rotulo--errado">✗ Com o erro</span>
                  <BlocoCodigo codigo={info.errado} variante="errado" />
                </div>
                <div>
                  <span className="ca-exemplo-rotulo ca-exemplo-rotulo--certo">✓ Corrigido</span>
                  <BlocoCodigo codigo={info.certo} variante="certo" />
                </div>
              </div>
            </>
          ) : (
            <p className="ca-exemplo-descricao">Não há exemplo cadastrado para esta categoria.</p>
          )}
        </div>
      )}
    </div>
  );
}

function Editor({ valor, onChange, linhasComErro, linhaFoco, onAtalhoEnviar }) {
  const textareaRef = useRef(null);
  const gutterRef = useRef(null);
  const fundoRef = useRef(null);

  const linhas = valor.split("\n");
  const totalLinhas = Math.max(linhas.length, 1);
  const linhasDestacadas = useMemo(() => destacarC(valor), [valor]);

  const sincronizarScroll = () => {
    const { scrollTop, scrollLeft } = textareaRef.current;
    gutterRef.current.scrollTop = scrollTop;
    fundoRef.current.scrollTop = scrollTop;
    fundoRef.current.scrollLeft = scrollLeft;
  };

  useEffect(() => {
    if (linhaFoco == null || !textareaRef.current) return;
    const ta = textareaRef.current;
    const alturaLinha = parseFloat(getComputedStyle(ta).lineHeight);
    ta.scrollTop = Math.max(0, (linhaFoco.linha - 3) * alturaLinha);

    const inicio = linhas.slice(0, linhaFoco.linha - 1).reduce((acc, l) => acc + l.length + 1, 0);
    const fim = inicio + (linhas[linhaFoco.linha - 1] || "").length;
    ta.focus();
    ta.setSelectionRange(inicio, fim);
    sincronizarScroll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [linhaFoco]);

  const handleKeyDown = (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      onAtalhoEnviar();
      return;
    }
    if (e.key === "Tab" && !e.shiftKey) {
      e.preventDefault();
      const ta = e.target;
      const { selectionStart, selectionEnd } = ta;
      const novo = valor.slice(0, selectionStart) + "    " + valor.slice(selectionEnd);
      onChange(novo);
      requestAnimationFrame(() => {
        ta.selectionStart = ta.selectionEnd = selectionStart + 4;
      });
    }
  };

  return (
    <div className="ca-editor">
      <div className="ca-gutter" ref={gutterRef} aria-hidden="true">
        {Array.from({ length: totalLinhas }, (_, i) => (
          <div key={i} className={linhasComErro.has(i + 1) ? "ca-gutter-line ca-gutter-line--erro" : "ca-gutter-line"}>
            {i + 1}
          </div>
        ))}
      </div>
      <div className="ca-editor-body">
        <div className="ca-editor-fundo" ref={fundoRef} aria-hidden="true">
          {linhasDestacadas.map((tokens, i) => (
            <div key={i} className={linhasComErro.has(i + 1) ? "ca-fundo-linha ca-fundo-linha--erro" : "ca-fundo-linha"}>
              {tokens.length === 0
                ? " "
                : tokens.map((t, j) => (
                    <span key={j} className={t.tipo ? `tk-${t.tipo}` : undefined}>
                      {t.texto}
                    </span>
                  ))}
            </div>
          ))}
        </div>
        <textarea
          ref={textareaRef}
          className="ca-textarea"
          value={valor}
          onChange={(e) => onChange(e.target.value)}
          onScroll={sincronizarScroll}
          onKeyDown={handleKeyDown}
          placeholder="Cole seu código C aqui ou escolha um exemplo acima..."
          spellCheck={false}
          wrap="off"
          aria-label="Código C"
        />
      </div>
    </div>
  );
}

export default function App() {
  const [codigo, setCodigo] = useState("");
  const [nomeArquivo, setNomeArquivo] = useState(null);
  const [carregando, setCarregando] = useState(false);
  const [resultado, setResultado] = useState(null);
  const [codigoAnalisado, setCodigoAnalisado] = useState(null);
  const [falhaConexao, setFalhaConexao] = useState(null);
  const [statusAPI, setStatusAPI] = useState("verificando");
  const [linhaFoco, setLinhaFoco] = useState(null);
  const fileInputRef = useRef(null);

  useEffect(() => {
    let ativo = true;
    const verificar = () =>
      fetch(`${API_BASE}/health`)
        .then((r) => ativo && setStatusAPI(r.ok ? "online" : "offline"))
        .catch(() => ativo && setStatusAPI("offline"));
    verificar();
    const id = setInterval(verificar, 15000);
    return () => {
      ativo = false;
      clearInterval(id);
    };
  }, []);

  const analise = useMemo(
    () => (resultado && resultado.ERRO.trim() ? interpretarResposta(resultado.ERRO) : null),
    [resultado]
  );

  const resultadoDesatualizado = resultado && codigoAnalisado !== codigo;
  const apenasML = analise && analise.problemas.length === 0 && analise.textoLivre.length === 0;

  const linhasComErro = useMemo(() => {
    // Sem erro do GCC, a LINHA da API vem de uma heurística em modelo.py, não de um erro real.
    if (!resultado || resultadoDesatualizado || apenasML) return new Set();
    const set = new Set(analise ? analise.problemas.map((p) => p.linha) : []);
    if (resultado.LINHA != null) set.add(resultado.LINHA);
    return set;
  }, [resultado, analise, resultadoDesatualizado, apenasML]);

  const atualizarCodigo = (novo) => {
    setCodigo(novo);
    if (nomeArquivo) setNomeArquivo(null);
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (event) => {
      setCodigo(event.target.result);
      setNomeArquivo(file.name);
    };
    reader.onerror = () => setFalhaConexao("Não foi possível ler o arquivo selecionado.");
    reader.readAsText(file);
  };

  const limparArquivo = () => {
    setNomeArquivo(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const carregarExemplo = (exemplo) => {
    setCodigo(exemplo.codigo);
    setNomeArquivo(null);
    setResultado(null);
    setFalhaConexao(null);
  };

  const enviarParaAPI = async () => {
    if (!codigo.trim() || carregando) return;

    setCarregando(true);
    setResultado(null);
    setFalhaConexao(null);

    try {
      const response = await fetch(`${API_BASE}/analisar`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ CODIGO: codigo }),
      });
      if (!response.ok) throw new Error(`A API respondeu com status ${response.status}.`);

      const data = await response.json();
      setResultado({ ERRO: data.ERRO ?? "", LINHA: data.LINHA ?? null });
      setCodigoAnalisado(codigo);
      setStatusAPI("online");
    } catch (err) {
      const semConexao = err instanceof TypeError;
      if (semConexao) setStatusAPI("offline");
      setFalhaConexao(
        semConexao
          ? `Não foi possível conectar à API em ${API_BASE}. Verifique se o servidor (uvicorn) está rodando.`
          : err.message
      );
    } finally {
      setCarregando(false);
    }
  };

  const totalLinhas = codigo ? codigo.split("\n").length : 0;

  return (
    <div className="ca-page">
      <div className="ca-container">
        <header className="ca-header">
          <div className="ca-brand">
            <div className="ca-logo" aria-hidden="true">C</div>
            <div>
              <h1 className="ca-title">C Error Assistant</h1>
              <p className="ca-subtitle">
                Detecção de erros em código C combinando o compilador GCC com um modelo de Machine Learning.
              </p>
            </div>
          </div>
          <span className={`ca-status ca-status--${statusAPI}`} title={API_BASE}>
            <span className="ca-status-dot" />
            {statusAPI === "online" ? "API online" : statusAPI === "offline" ? "API offline" : "Verificando API"}
          </span>
        </header>

        <section className="ca-card">
          <div className="ca-toolbar">
            <div className="ca-toolbar-group">
              <span className="ca-toolbar-label">Exemplos</span>
              {EXEMPLOS.map((ex) => (
                <button key={ex.nome} type="button" className="ca-chip" onClick={() => carregarExemplo(ex)}>
                  {ex.nome}
                </button>
              ))}
            </div>
            <div className="ca-toolbar-group">
              {nomeArquivo && (
                <span className="ca-file-tag">
                  {nomeArquivo}
                  <button onClick={limparArquivo} className="ca-file-tag-remove" aria-label="Remover arquivo" type="button">
                    ×
                  </button>
                </span>
              )}
              <label className="ca-button-secondary">
                Abrir arquivo .c
                <input ref={fileInputRef} type="file" accept=".c,.h,.txt" onChange={handleFileChange} hidden />
              </label>
              {codigo && (
                <button type="button" className="ca-button-ghost" onClick={() => carregarExemplo({ codigo: "" })}>
                  Limpar
                </button>
              )}
            </div>
          </div>

          <Editor
            valor={codigo}
            onChange={atualizarCodigo}
            linhasComErro={linhasComErro}
            linhaFoco={linhaFoco}
            onAtalhoEnviar={enviarParaAPI}
          />

          <div className="ca-action-row">
            <span className="ca-meta">
              {totalLinhas} {totalLinhas === 1 ? "linha" : "linhas"} · {codigo.length} caracteres
              <span className="ca-kbd-hint">
                <kbd>Ctrl</kbd> + <kbd>Enter</kbd> para analisar
              </span>
            </span>
            <button
              onClick={enviarParaAPI}
              disabled={!codigo.trim() || carregando}
              className="ca-submit-button"
              type="button"
            >
              {carregando && <span className="ca-spinner" aria-hidden="true" />}
              {carregando ? "Analisando..." : "Analisar código"}
            </button>
          </div>
        </section>

        <div aria-live="polite">
          {falhaConexao && (
            <div className="ca-result ca-result--warn">
              <div className="ca-result-header">
                <span className="ca-result-icon">!</span>
                <strong>Falha na comunicação</strong>
              </div>
              <p className="ca-result-text">{falhaConexao}</p>
            </div>
          )}

          {resultado && !analise && (
            <div className="ca-result ca-result--ok">
              <div className="ca-result-header">
                <span className="ca-result-icon">✓</span>
                <strong>Nenhum erro encontrado</strong>
              </div>
              <p className="ca-result-text">Nem o compilador nem o modelo identificaram problemas no código enviado.</p>
            </div>
          )}

          {apenasML && (
            <div className="ca-result ca-result--warn">
              <div className="ca-result-header">
                <span className="ca-result-icon">!</span>
                <strong>Compilou sem erros</strong>
              </div>
              <p className="ca-result-text">
                O GCC não encontrou problemas. O modelo de ML sugere os padrões abaixo, mas sem um erro de compilação
                que os confirme, podem ser falsos positivos.
              </p>
              {resultadoDesatualizado && (
                <p className="ca-stale">O código foi alterado depois da análise. Analise novamente para atualizar.</p>
              )}
              <PadroesML key={analise.categoriasML.join()} titulo="Padrões sugeridos pelo modelo de ML" categorias={analise.categoriasML} />
            </div>
          )}

          {analise && !apenasML && (
            <div className="ca-result ca-result--error">
              <div className="ca-result-header">
                <span className="ca-result-icon">×</span>
                <strong>
                  {analise.problemas.length > 0
                    ? `${analise.problemas.length} ${analise.problemas.length === 1 ? "problema encontrado" : "problemas encontrados"}`
                    : "Possíveis problemas encontrados"}
                </strong>
                {resultado.LINHA != null && <span className="ca-result-badge">Linha principal: {resultado.LINHA}</span>}
              </div>

              {resultadoDesatualizado && (
                <p className="ca-stale">O código foi alterado depois da análise. Analise novamente para atualizar.</p>
              )}

              {analise.problemas.length > 0 && (
                <ul className="ca-issues">
                  {analise.problemas.map((p, i) => (
                    <li key={i}>
                      <button
                        type="button"
                        className={`ca-issue${p.linha === resultado.LINHA ? " ca-issue--principal" : ""}`}
                        onClick={() => setLinhaFoco({ linha: p.linha, t: Date.now() })}
                        disabled={resultadoDesatualizado}
                        title="Ir para a linha no editor"
                      >
                        <span className="ca-issue-line">L{p.linha}</span>
                        <span className="ca-issue-body">
                          <span className="ca-issue-category">{p.categoria}</span>
                          <code className="ca-issue-message">{p.mensagem}</code>
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}

              {analise.textoLivre.length > 0 && <p className="ca-result-text">{analise.textoLivre.join(" ")}</p>}

              {analise.categoriasML.length > 0 && (
                <PadroesML key={analise.categoriasML.join()} titulo="Padrões identificados pelo modelo de ML" categorias={analise.categoriasML} />
              )}
            </div>
          )}
        </div>

        <footer className="ca-footer">Análise: GCC (-Wall -Wextra -Wpedantic) + classificador SVM multi-rótulo (TF-IDF)</footer>
      </div>
    </div>
  );
}
