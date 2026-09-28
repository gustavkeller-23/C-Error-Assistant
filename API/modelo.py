from pathlib import Path
import sys

# Adiciona a pasta C_ML_Trainer ao path para importar predict, preprocess e extract_compiler_labels
BASE_DIR = Path(__file__).resolve().parent.parent
ML_DIR = BASE_DIR / "C_ML_Trainer"
if str(ML_DIR) not in sys.path:
    sys.path.append(str(ML_DIR))

# pyrefly: ignore [missing-import]
from predict import load_model, predict_code
# pyrefly: ignore [missing-import]
from extract_compiler_labels import run_gcc_on_code, get_gcc_flags

# Carrega o modelo de ML e flags do GCC apenas uma vez na inicialização
MODEL_PATH = ML_DIR / "models" / "classifier.joblib"
_model, _vectorizer, _mlb = load_model(str(MODEL_PATH))
_gcc_flags = get_gcc_flags()


def analisar_codigo(codigo: str) -> dict:
    """
    Recebe o código como string e devolve a resposta no contrato esperado pelo Front-End:
        {"ERRO": str, "LINHA": int | None}
    """
    if not codigo.strip():
        return {"ERRO": "", "LINHA": None}

    # 1. Inferência com o modelo de Machine Learning
    resultado_ml = predict_code(codigo, model=_model, vectorizer=_vectorizer, mlb=_mlb)
    labels_ml = resultado_ml.get("labels", [])
    if labels_ml == ["nenhum_erro_detectado"]:
        labels_ml = []

    # 2. Análise pelo compilador GCC para captura precisa de linha e erro
    erros_gcc, _ = run_gcc_on_code(codigo, _gcc_flags)

    # Se nenhum problema for detectado nem pelo compilador nem pela ML
    if not labels_ml and not erros_gcc:
        return {"ERRO": "", "LINHA": None}

    # 3. Determinação da linha prioritária
    linha_detectada = None
    if erros_gcc:
        # Prioriza 'error' (erros fatais que impedem compilação) sobre 'warning'
        erros_fatais = [e for e in erros_gcc if e.get("severity") == "error"]
        alvo = erros_fatais[0] if erros_fatais else erros_gcc[0]
        linha_detectada = alvo.get("line")

    # 4. Formatação da mensagem para o usuário
    mensagens = []
    if erros_gcc:
        # Pega os principais erros reportados pelo compilador com número de linha
        resumo_erros = []
        for e in erros_gcc[:3]:
            tipo_formatado = e["type"].replace("_", " ").title()
            resumo_erros.append(f"Linha {e['line']}: {tipo_formatado} — {e['message']}")
        mensagens.append(" | ".join(resumo_erros))

    if labels_ml:
        labels_formatados = ", ".join(lbl.replace("_", " ").title() for lbl in labels_ml)
        if mensagens:
            mensagens.append(f"(Padrões globais aprendidos pelo modelo: {labels_formatados})")
        else:
            mensagens.append(f"Padrões de erro identificados pelo modelo: {labels_formatados}")

    mensagem_final = "\n".join(mensagens)

    # Fallback de linha para casos onde o GCC não apontou linha mas a ML detectou
    if linha_detectada is None and labels_ml:
        for idx, linha in enumerate(codigo.splitlines(), start=1):
            if ";" not in linha and any(k in linha for k in ["int ", "float ", "char ", "return "]):
                linha_detectada = idx
                break

    return {
        "ERRO": mensagem_final,
        "LINHA": linha_detectada
    }
