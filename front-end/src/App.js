import React, { useState, useRef } from "react";
import "./App.css";

// ============================================================
// CONFIGURAÇÃO
// ============================================================
// Troque pela URL real da sua API REST.
// Espera-se: POST { CODIGO: string } -> resposta { ERRO: string, LINHA: number }
const API_URL = "http://localhost:8000/analisar";

export default function App() {
  const [codigo, setCodigo] = useState("");
  const [nomeArquivo, setNomeArquivo] = useState(null);
  const [carregando, setCarregando] = useState(false);
  const [resultado, setResultado] = useState(null); // { ERRO, LINHA }
  const [falhaConexao, setFalhaConexao] = useState(null);
  const fileInputRef = useRef(null);

  // -------------------- Upload de arquivo --------------------
  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = (event) => {
      setCodigo(event.target.result);
      setNomeArquivo(file.name);
    };
    reader.onerror = () => {
      setFalhaConexao("Não foi possível ler o arquivo selecionado.");
    };
    reader.readAsText(file);
  };

  const limparArquivo = () => {
    setNomeArquivo(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  // -------------------- Envio para a API --------------------
  const enviarParaAPI = async () => {
    if (!codigo.trim()) return;

    setCarregando(true);
    setResultado(null);
    setFalhaConexao(null);

    try {
      const response = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ CODIGO: codigo }),
      });

      if (!response.ok) {
        throw new Error(`A API respondeu com status ${response.status}`);
      }

      const data = await response.json();
      // Normaliza o payload esperado: { ERRO: string, LINHA: number }
      setResultado({
        ERRO: data.ERRO ?? "",
        LINHA: data.LINHA ?? null,
      });
    } catch (err) {
      setFalhaConexao(
        err.message === "Failed to fetch"
          ? "Não foi possível conectar à API. Verifique se ela está no ar e se o endereço está correto."
          : err.message
      );
    } finally {
      setCarregando(false);
    }
  };

  const temErro = resultado && resultado.ERRO && resultado.ERRO.trim() !== "";
  const semErro = resultado && !temErro;

  return (
    <div className="ca-page">
      <div className="ca-container">
        <header className="ca-header">
          <h1 className="ca-title">Analisador de Código</h1>
          <p className="ca-subtitle">
            Cole um trecho de código ou envie um arquivo para análise pelo
            modelo.
          </p>
        </header>

        {/* Upload de arquivo */}
        <div className="ca-upload-row">
          <label className="ca-upload-button">
            Escolher arquivo
            <input
              ref={fileInputRef}
              type="file"
              accept=".py,.js,.ts,.java,.c,.cpp,.cs,.go,.rb,.php,.txt"
              onChange={handleFileChange}
              style={{ display: "none" }}
            />
          </label>
          {nomeArquivo && (
            <span className="ca-file-tag">
              {nomeArquivo}
              <button
                onClick={limparArquivo}
                className="ca-file-tag-remove"
                aria-label="Remover arquivo"
                type="button"
              >
                ×
              </button>
            </span>
          )}
        </div>

        {/* Editor / textarea */}
        <textarea
          className="ca-textarea"
          value={codigo}
          onChange={(e) => {
            setCodigo(e.target.value);
            if (nomeArquivo) setNomeArquivo(null);
          }}
          placeholder="Cole seu código aqui..."
          spellCheck={false}
        />

        {/* Ação */}
        <div className="ca-action-row">
          <span className="ca-char-count">{codigo.length} caracteres</span>
          <button
            onClick={enviarParaAPI}
            disabled={!codigo.trim() || carregando}
            className="ca-submit-button"
            type="button"
          >
            {carregando ? "Analisando..." : "Analisar código"}
          </button>
        </div>

        {/* Resultado */}
        {falhaConexao && (
          <div className="ca-result-box ca-result-box--warn">
            <strong className="ca-result-label">Falha na comunicação</strong>
            <p className="ca-result-text">{falhaConexao}</p>
          </div>
        )}

        {semErro && (
          <div className="ca-result-box ca-result-box--ok">
            <strong className="ca-result-label">
              Nenhum erro encontrado
            </strong>
            <p className="ca-result-text">
              O modelo não identificou problemas no código enviado.
            </p>
          </div>
        )}

        {temErro && (
          <div className="ca-result-box ca-result-box--error">
            <strong className="ca-result-label">Erro encontrado</strong>
            <p className="ca-result-text">{resultado.ERRO}</p>
            {resultado.LINHA != null && (
              <p className="ca-result-line">Linha: {resultado.LINHA}</p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}