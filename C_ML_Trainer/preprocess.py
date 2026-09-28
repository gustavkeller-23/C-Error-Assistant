"""
preprocess.py — C_ML_Trainer
Limpeza, tokenização e vetorização do código C para treinamento do modelo de ML.
"""

import ast
import json
import os
import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import MultiLabelBinarizer

# =====================================================
# CONSTANTES
# =====================================================

# Usa preferencialmente o novo dataset com linhas e compilação anotadas
DATA_PATH = "data/dataset_with_lines.csv" if os.path.exists("data/dataset_with_lines.csv") else "data/dataset.csv"

# Mapeamento numérico → label PT-BR (deve ser igual ao common.py do scraper)
LABEL_NAMES = {
    1: "erro_sintatico",
    2: "erro_semantico",
    3: "erro_de_variaveis",
    4: "erro_de_funcoes",
    5: "erro_de_ponteiro",
    6: "erro_de_memoria",
    7: "erro_de_operadores",
    8: "dificuldade_de_abstracao",
}

ALL_LABELS = list(LABEL_NAMES.values())

# =====================================================
# LIMPEZA DE COMENTÁRIOS (replicada do scraper)
# =====================================================

_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_LINE_COMMENT  = re.compile(r"//[^\n]*")
_STRING_LIT    = re.compile(r'"(?:[^"\\]|\\.)*"')
_CHAR_LIT      = re.compile(r"'(?:[^'\\]|\\.)*'")


def strip_comments(code: str) -> str:
    """Remove comentários e literais de string/char do código C.
    Elimina ruído de comentários em outros idiomas (coreano, chinês, etc.).
    """
    code = _BLOCK_COMMENT.sub(" ", code)
    code = _LINE_COMMENT.sub(" ", code)
    code = _STRING_LIT.sub('""', code)
    code = _CHAR_LIT.sub("''", code)
    return code


# =====================================================
# TOKENIZAÇÃO DE CÓDIGO C
# =====================================================

# Palavras-chave e tokens relevantes para classificação de erros em C
_C_TOKEN_PATTERN = re.compile(
    r"""
    \b(?:int|float|double|char|void|long|short|unsigned|signed|   # tipos
        struct|union|enum|typedef|                                  # agregados
        if|else|while|for|do|switch|case|break|continue|return|    # controle
        malloc|calloc|realloc|free|                                 # memória
        printf|scanf|gets|puts|fgets|                              # I/O
        NULL|sizeof|                                               # especiais
        include|define|ifdef|ifndef|endif)                         # diretivas
    \b
    | [*&\[\]{}();,=<>!+\-/%^|]                                    # operadores e pontuação
    | \b\w+\b                                                       # identificadores
    """,
    re.VERBOSE,
)


def tokenize_c(code: str) -> str:
    """Tokeniza código C após remoção de comentários.
    Retorna uma string de tokens separados por espaço para o TF-IDF.
    """
    clean = strip_comments(code)
    tokens = _C_TOKEN_PATTERN.findall(clean)
    return " ".join(tokens)


# =====================================================
# CARREGAMENTO E PREPARAÇÃO DOS DADOS
# =====================================================

def parse_labels(raw: str) -> list[str]:
    """Converte a coluna labels do CSV (ex: '[4, 5]' ou '["erro_de_variaveis"]') em lista de strings PT-BR."""
    try:
        raw = raw.strip()
        if not raw:
            return []
        try:
            data = json.loads(raw)
        except Exception:
            data = ast.literal_eval(raw)

        if isinstance(data, (int, str)):
            data = [data]

        result = []
        for item in data:
            if isinstance(item, int) and item in LABEL_NAMES:
                result.append(LABEL_NAMES[item])
            elif isinstance(item, str):
                item_clean = item.strip().lower()
                if item_clean in ALL_LABELS:
                    result.append(item_clean)
                elif item_clean.isdigit() and int(item_clean) in LABEL_NAMES:
                    result.append(LABEL_NAMES[int(item_clean)])
        return list(dict.fromkeys(result))  # preserva ordem sem duplicatas
    except Exception:
        return []


def load_data(csv_path: str = DATA_PATH):
    """Carrega o CSV e retorna (textos tokenizados, lista de labels por amostra)."""
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)

    # Validações básicas
    assert "code" in df.columns, "Coluna 'code' não encontrada no CSV."
    assert "labels" in df.columns, "Coluna 'labels' não encontrada no CSV."

    # Remove linhas sem código ou sem labels
    df = df[df["code"].str.strip() != ""].copy()
    df["parsed_labels"] = df["labels"].apply(parse_labels)
    df = df[df["parsed_labels"].map(len) > 0].copy()

    print(f"[preprocess] Amostras carregadas: {len(df)}")
    print(f"[preprocess] Distribuição de labels:")
    from collections import Counter
    counter = Counter(lbl for labels in df["parsed_labels"] for lbl in labels)
    for label, count in sorted(counter.items(), key=lambda x: -x[1]):
        print(f"  {label:45s} {count:>4}")

    # Tokeniza o código C
    texts = df["code"].apply(tokenize_c).tolist()
    label_lists = df["parsed_labels"].tolist()

    return texts, label_lists, df


def build_features(texts: list[str], label_lists: list[list[str]], vectorizer=None, mlb=None, fit=True):
    """Constrói a matriz de features X e a matriz de labels Y.

    Args:
        texts: lista de strings tokenizadas
        label_lists: lista de listas de labels
        vectorizer: TfidfVectorizer pré-ajustado (para inferência)
        mlb: MultiLabelBinarizer pré-ajustado (para inferência)
        fit: se True, ajusta o vectorizer e mlb nos dados

    Returns:
        X (scipy sparse), Y (np.ndarray), vectorizer, mlb
    """
    if fit:
        vectorizer = TfidfVectorizer(
            analyzer="word",
            ngram_range=(1, 2),      # unigramas + bigramas de tokens
            min_df=2,                # ignora tokens raríssimos
            max_features=5000,
            sublinear_tf=True,       # escala logarítmica de TF
        )
        X = vectorizer.fit_transform(texts)

        mlb = MultiLabelBinarizer(classes=ALL_LABELS)
        Y = mlb.fit_transform(label_lists)
    else:
        X = vectorizer.transform(texts)
        Y = mlb.transform(label_lists)

    return X, Y, vectorizer, mlb
