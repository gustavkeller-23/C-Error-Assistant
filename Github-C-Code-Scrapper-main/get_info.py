import csv
import os
import re
import subprocess

import pandas as pd
import requests
from dotenv import load_dotenv
from tqdm import tqdm

from common import ERROR_TAXONOMY

# =====================================================
# CONFIGURATION
# =====================================================
load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB-TOKEN")

COLLECTION_QUERIES = [
    "language:C student exercise",
    "language:C beginner programming",
    "language:C programming assignment",
    "language:C introductory programming"
]

SEMANTIC = re.compile(r"if\s*\(.*=.*\)")
FUNCTION_MISSUE = re.compile(r"\*\w+\s*=", re.DOTALL)
POINTER = re.compile(r"\*\w+\s*=")
CONTROL = re.compile(r"while\s*\(\s*1\s*\)")

MAX_CODES = 500

HEADERS = {
    "Authorization": f"Bearer {GITHUB_TOKEN}",
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28"
}

# =====================================================
# COLLECT CODE
# =====================================================
def collect_code_references(session : requests.Session, query : str):
    url = "https://api.github.com/search/code"
    
    params = {
        "q": f"{query} extension:c",
        "per_page": 100,
    }

    response = session.get(url, params=params)

    if response.status_code != 200:
        print(response.status_code, response.text)
        return []

    return response.json().get("items", [])


def collect_source_code(session : requests.Session, item):
    raw_url = item["html_url"].replace(
            "github.com",
            "raw.githubusercontent.com"
        ).replace(
            "/blob/",
            "/"
        )

    try:
        response = session.get(
            raw_url,
            timeout=10
        )

        if response.status_code == 200:
            return response.text

    except Exception as e:
        print(e)

    return None

# =====================================================
# COLLECT COMPILER OUTPUT
# =====================================================
def collect_compiler_messages(code):
    try:
        process = subprocess.run(
            [
                "gcc",
                "-fsyntax-only",
                "-x",
                "c",
                "-"
            ],
            input=code,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=30
        )

        return process.stderr or ""

    except Exception as e:
        print("GCC não enconrado")
        return ""

# =====================================================
# PRÉ-PROCESSAMENTO
# =====================================================
_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_LINE_COMMENT  = re.compile(r"//[^\n]*")
_STRING_LIT    = re.compile(r'"(?:[^"\\]|\\.)*"')
_CHAR_LIT      = re.compile(r"'(?:[^'\\]|\\.)*'")

def strip_comments(code: str) -> str:
    """Remove comentários de bloco, de linha e literais de string/char do código C.
    Preserva a estrutura sintática (chaves, ponto-e-vírgula, operadores) intacta.
    Isso elimina ruído de comentários em outros idiomas (coreano, chinês, etc.).
    """
    code = _BLOCK_COMMENT.sub(" ", code)   # /* ... */
    code = _LINE_COMMENT.sub(" ", code)    # // ...
    code = _STRING_LIT.sub('""', code)     # "texto" -> ""
    code = _CHAR_LIT.sub("''", code)       # 'x'    -> ''
    return code

# =====================================================
# CLASSIFICATION
# =====================================================
def classify_code(code):

    labels = set()

    # Roda o compilador no código ORIGINAL (com comentários) para capturar
    # mensagens reais de erro — o GCC também os ignora, mas manter é mais seguro
    compiler_output = collect_compiler_messages(code)

    # Remove comentários e strings antes da análise de padrões de texto
    # para evitar falsos positivos causados por comentários em outros idiomas
    clean = strip_comments(code)
    text = clean.lower()

    # 1 — Erro sintático: padrões do compilador indicando problemas de sintaxe
    syntax_patterns = [
        "expected",
        "missing",
        "syntax error",
        "parse error",
        "before '",
        "stray",
    ]
    if any(pattern in compiler_output.lower() for pattern in syntax_patterns):
        labels.add(ERROR_TAXONOMY["syntax_error"])

    # 2 — Erro semântico: atribuição dentro de condição (= no lugar de ==)
    if SEMANTIC.search(code) and "==" not in code:
        labels.add(ERROR_TAXONOMY["semantic_error"])

    # 3 — Erro de variáveis: variável não declarada / typos em nomes
    variable_patterns = [
        "undeclared",
        "undeclared identifier",
        "was not declared",
        "unused variable",
        "unused-variable",
    ]
    typo_patterns = [
        "pritnf", "prtinf", "prntf",           # printf
        "scnaf", "sacnf", "scnaff",             # scanf
        "mian", "amain",                        # main
        "inlcude", "incldue",                   # include
        "reutrn", "retrun",                     # return
    ]
    if any(p in compiler_output.lower() for p in variable_patterns):
        labels.add(ERROR_TAXONOMY["variable_error"])
    if any(typo in text for typo in typo_patterns):
        labels.add(ERROR_TAXONOMY["variable_error"])

    # 4 — Erro de funções: argumentos errados, função não declarada, main sem void
    function_patterns = [
        "too many arguments",
        "too few arguments",
        "implicit declaration",
        "conflicting types",
        "undefined reference",
    ]
    if any(p in compiler_output.lower() for p in function_patterns):
        labels.add(ERROR_TAXONOMY["function_error"])
    if FUNCTION_MISSUE.search(text) and "return" not in text:
        labels.add(ERROR_TAXONOMY["function_error"])
    if text.count("main(") and "void" not in text:
        labels.add(ERROR_TAXONOMY["function_error"])

    # 5 — Erro de ponteiro: atribuição/dereferência incorreta
    if POINTER.search(text):
        labels.add(ERROR_TAXONOMY["pointer_error"])
    pointer_msg_patterns = [
        "dereferencing pointer",
        "null pointer",
        "incompatible pointer",
    ]
    if any(p in compiler_output.lower() for p in pointer_msg_patterns):
        labels.add(ERROR_TAXONOMY["pointer_error"])

    # 6 — Erro de memória: malloc sem free, gets(), buffer overflow
    if ("malloc(" in text and "free(" not in text) or "gets(" in text:
        labels.add(ERROR_TAXONOMY["memory_error"])
    memory_patterns = [
        "stack smashing",
        "buffer overflow",
        "invalid free",
        "use after free",
    ]
    if any(p in compiler_output.lower() for p in memory_patterns):
        labels.add(ERROR_TAXONOMY["memory_error"])

    # 7 — Erro de operadores: while(1) suspeito, bitwise no lugar de lógico, vírgula extra
    if CONTROL.search(text):
        labels.add(ERROR_TAXONOMY["operator_error"])
    operator_patterns = [
        "invalid operands",
        "used in boolean",
        "suggest parentheses",
    ]
    if any(p in compiler_output.lower() for p in operator_patterns):
        labels.add(ERROR_TAXONOMY["operator_error"])

    # 8 — Dificuldade de abstração: excesso de scanf, código sem modularização
    if text.count("scanf") > 5:
        labels.add(ERROR_TAXONOMY["abstraction_difficulty"])

    return list(labels), compiler_output

# =====================================================
# COLLECT DATASET
# =====================================================
def collect_dataset():
    records = []

    with requests.Session() as query_session, requests.Session() as raw_session:
        query_session.headers.update(HEADERS)
        for query in COLLECTION_QUERIES:
            collected = 0
            print(f"\nCollecting: {query}")

            references = collect_code_references(query_session, query)
            
            for item in tqdm(references):
                if collected > MAX_CODES:
                    break

                code = collect_source_code(raw_session, item)

                if not code:
                    continue

                labels, messages = classify_code(code)

                if labels:
                    records.append({
                        "repository":
                        item["repository"]["full_name"],

                        "file":
                        item["name"],

                        "labels":
                        labels,

                        "compiler_messages":
                        messages,

                        "code":
                        code
                    })
                    collected += 1

    return pd.DataFrame(records)

# =====================================================
# EXECUTION
# =====================================================
dataset = collect_dataset()
dataset.to_csv(
    "collected_c_code_dataset.csv",
    index=False,
    quoting=csv.QUOTE_NONNUMERIC,
    escapechar='\\'
)

print("\nCollection completed.")
print(f"Total collected: {len(dataset)}")
