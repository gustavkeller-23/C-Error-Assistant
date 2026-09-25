"""
predict.py — C_ML_Trainer
Inferência: recebe código C e retorna os tipos de erro detectados.

Uso via terminal:
    python predict.py                    → modo interativo
    python predict.py --file codigo.c    → lê de um arquivo
    python predict.py --stdin            → lê do stdin (pipe)

Uso como módulo:
    from predict import predict_code
    resultado = predict_code("int main() { int x = 1 x; }")
"""

import argparse
import sys
import joblib

from preprocess import strip_comments, tokenize_c

MODEL_PATH = "models/classifier.joblib"


# =====================================================
# INFERÊNCIA
# =====================================================

def load_model(model_path: str = MODEL_PATH):
    """Carrega o modelo, vectorizer e mlb salvos pelo train.py."""
    try:
        bundle = joblib.load(model_path)
        return bundle["model"], bundle["vectorizer"], bundle["mlb"]
    except FileNotFoundError:
        print(f"[predict] ERRO: Modelo não encontrado em '{model_path}'.")
        print("[predict] Execute 'python train.py' primeiro para treinar o modelo.")
        sys.exit(1)


def predict_code(code: str, model=None, vectorizer=None, mlb=None) -> dict:
    """
    Classifica um trecho de código C e retorna os erros detectados.

    Args:
        code: string com o código C bruto
        model, vectorizer, mlb: componentes do modelo (carregados automaticamente se None)

    Returns:
        dict com:
            - 'labels': lista de labels detectados em PT-BR
            - 'codigo_limpo': código após remoção de comentários
    """
    if model is None:
        model, vectorizer, mlb = load_model()

    # Pré-processamento
    tokenized = tokenize_c(code)
    X = vectorizer.transform([tokenized])

    # Predição
    Y_pred = model.predict(X)           # shape: (1, n_labels)
    detected = mlb.inverse_transform(Y_pred)[0]  # tupla de labels detectados

    return {
        "labels": list(detected) if detected else ["nenhum_erro_detectado"],
        "codigo_limpo": strip_comments(code).strip(),
    }


def format_result(code: str, result: dict) -> str:
    """Formata o resultado para exibição no terminal."""
    labels = result["labels"]
    separator = "=" * 60

    lines = [
        separator,
        "RESULTADO DA CLASSIFICAÇÃO — C Error Classifier",
        separator,
        "",
        "Erros detectados:",
    ]

    if labels == ["nenhum_erro_detectado"]:
        lines.append("  ✔  Nenhum padrão de erro reconhecido.")
    else:
        for i, label in enumerate(labels, 1):
            lines.append(f"  {i}. {label.replace('_', ' ').upper()}")

    lines += ["", separator]
    return "\n".join(lines)


# =====================================================
# INTERFACE DE LINHA DE COMANDO
# =====================================================

def main():
    parser = argparse.ArgumentParser(
        description="C Error Classifier — detecta tipos de erro em código C"
    )
    parser.add_argument("--file",  "-f", help="Arquivo .c a classificar")
    parser.add_argument("--stdin", "-s", action="store_true", help="Lê código do stdin")
    args = parser.parse_args()

    model, vectorizer, mlb = load_model()

    if args.file:
        with open(args.file, "r", encoding="utf-8", errors="replace") as f:
            code = f.read()
        print(f"\n[predict] Classificando arquivo: {args.file}\n")

    elif args.stdin:
        print("[predict] Lendo código do stdin (Ctrl+Z para finalizar)...")
        code = sys.stdin.read()

    else:
        # Modo interativo
        print("=" * 60)
        print("C Error Classifier — Modo Interativo")
        print("=" * 60)
        print("Cole o código C abaixo e pressione Enter duas vezes:\n")
        lines = []
        try:
            while True:
                line = input()
                lines.append(line)
        except EOFError:
            pass
        code = "\n".join(lines)

    result = predict_code(code, model, vectorizer, mlb)
    print(format_result(code, result))


if __name__ == "__main__":
    main()
