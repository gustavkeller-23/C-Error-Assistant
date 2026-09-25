from pathlib import Path
import sys

# Adiciona a pasta C_ML_Trainer ao path para importar predict e preprocess
BASE_DIR = Path(__file__).resolve().parent.parent
ML_DIR = BASE_DIR / "C_ML_Trainer"
if str(ML_DIR) not in sys.path:
    sys.path.append(str(ML_DIR))

# pyrefly: ignore [missing-import]
from predict import load_model, predict_code

# Carrega o modelo apenas uma vez quando a API inicia (evita ler o disco em cada requisição)
MODEL_PATH = ML_DIR / "models" / "classifier.joblib"
_model, _vectorizer, _mlb = load_model(str(MODEL_PATH))


def analisar_codigo(codigo: str) -> dict:
    """
    Recebe o código como string e devolve a resposta no contrato esperado pelo Front-End:
        {"ERRO": str, "LINHA": int | None}
    """
    resultado = predict_code(codigo, model=_model, vectorizer=_vectorizer, mlb=_mlb)
    labels = resultado.get("labels", [])

    # Se não houver erro detectado pelo modelo
    if not labels or labels == ["nenhum_erro_detectado"]:
        return {"ERRO": "", "LINHA": None}

    # Formata os erros detectados para exibir ao usuário
    mensagens = [label.replace("_", " ").title() for label in labels]
    mensagem_final = ", ".join(mensagens)

    # Caso queira estimar a linha onde o erro ocorreu (heurística simples por sintaxe)
    linha_detectada = None
    for idx, linha in enumerate(codigo.splitlines(), start=1):
        # Exemplo simples: linha sem ponto e vírgula ou parênteses desbalanceados
        if ";" not in linha and any(k in linha for k in ["int ", "float ", "char ", "return "]):
            linha_detectada = idx
            break

    return {
        "ERRO": f"Erros identificados: {mensagem_final}",
        "LINHA": linha_detectada
    }
