"""
extract_compiler_labels.py — C_ML_Trainer
Processa cada código C do dataset executando o compilador GCC:
    gcc -O0 [-fanalyzer] -Wpedantic -Wall -Wextra -fsyntax-only

Captura com precisão:
  - Número da linha de cada erro/aviso
  - Severidade (error, warning)
  - Mensagem do compilador
  - Mapeamento para a taxonomia do projeto (erro_de_variaveis, erro_de_funcoes, etc.)

Salva o resultado em:
  C_ML_Trainer/data/dataset_with_lines.csv
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
import pandas as pd

# =====================================================
# TAXONOMIA DO PROJETO
# =====================================================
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

# =====================================================
# MAPEAMENTO DE MENSAGENS DO GCC PARA TAXONOMIA
# =====================================================
CLASSIFIER_RULES = [
    # 3 — Erro de variáveis (alta prioridade para evitar confusão)
    (
        "erro_de_variaveis",
        [
            r"\bundeclared\b",
            r"\bwas not declared\b",
            r"\bunused variable\b",
            r"\bunused-variable\b",
            r"\bset but not used\b",
            r"\buninitialized\b",
            r"\bredeclaration of\b",
            r"\bredefinition of\b",
            r"\bvariable .* has initializer but incomplete type\b",
            r"\bshadows a parameter\b",
            r"\bshadows a previous local\b",
        ],
    ),
    # 5 — Erro de ponteiro
    (
        "erro_de_ponteiro",
        [
            r"\bdereferencing\b",
            r"\bpointer targets in passing argument\b",
            r"\bmakes pointer from integer\b",
            r"\bmakes integer from pointer\b",
            r"\bincompatible pointer type\b",
            r"\bsubscripted value is neither array nor pointer\b",
            r"\binvalid type argument of unary '\*'\b",
            r"\binvalid type argument of '->'\b",
            r"\bassignment to '.*' from incompatible pointer type\b",
            r"\bcomparison between pointer and integer\b",
        ],
    ),
    # 6 — Erro de memória
    (
        "erro_de_memoria",
        [
            r"\bfreeing\b",
            r"\buse-after-free\b",
            r"\bdouble-free\b",
            r"\bleak\b",
            r"\bbuffer overflow\b",
            r"\bout of bounds\b",
            r"\bwarning: the `gets' function is dangerous\b",
            r"\bargument to 'sizeof' in 'malloc'\b",
        ],
    ),
    # 4 — Erro de funções
    (
        "erro_de_funcoes",
        [
            r"\bimplicit declaration of function\b",
            r"\btoo many arguments\b",
            r"\btoo few arguments\b",
            r"\bconflicting types for\b",
            r"\bundefined reference to\b",
            r"\breturn type defaults to\b",
            r"\breturn with no value\b",
            r"\breturn with a value, in function returning void\b",
            r"\bincompatible type for argument\b",
            r"\bold-style function definition\b",
            r"\bpassing argument \d+ of .* from incompatible\b",
        ],
    ),
    # 7 — Erro com operadores
    (
        "erro_de_operadores",
        [
            r"\blvalue required\b",
            r"\binvalid operands to binary\b",
            r"\bwrong type argument to increment\b",
            r"\bwrong type argument to decrement\b",
            r"\bsuggest parentheses around '&&' within '\|\|'\b",
            r"\bsuggest parentheses around '\+' in operand of '&'\b",
            r"\boperator\b",
        ],
    ),
    # 2 — Erro semântico
    (
        "erro_semantico",
        [
            r"\bsuggest parentheses around assignment used as truth value\b",
            r"\bstatement with no effect\b",
            r"\bdivision by zero\b",
            r"\barray subscript has type 'char'\b",
            r"\bcomparison is always\b",
            r"\bself-comparison\b",
        ],
    ),
    # 1 — Erro sintático
    (
        "erro_sintatico",
        [
            r"\bexpected\b",
            r"\bsyntax error\b",
            r"\bparse error\b",
            r"\bmissing terminating\b",
            r"\bstray\b",
            r"\bunknown type name\b",
            r"\bempty character constant\b",
            r"\bexpected expression before\b",
            r"\bexpected ';' before\b",
            r"\bexpected '\)' before\b",
        ],
    ),
    # 8 — Dificuldade de abstração
    (
        "dificuldade_de_abstracao",
        [
            r"\bcontrol reaches end of non-void function\b",
            r"\bunreachable code\b",
            r"\bnested function\b",
        ],
    ),
]


def classify_message(message: str) -> str:
    """Mapeia a mensagem de erro do GCC para uma categoria da taxonomia."""
    msg_lower = message.lower()
    for label, patterns in CLASSIFIER_RULES:
        for pattern in patterns:
            if re.search(pattern, msg_lower):
                return label
    return "erro_sintatico"


# =====================================================
# DETECÇÃO DO SUPORTE A -fanalyzer NO GCC
# =====================================================
def get_gcc_flags() -> list[str]:
    """Testa se o GCC local suporta -fanalyzer.
    GCC >= 10 suporta -fanalyzer. MinGW 6.3 não aceita.
    """
    base_flags = ["-O0", "-Wpedantic", "-Wall", "-Wextra", "-fsyntax-only"]
    try:
        res = subprocess.run(
            ["gcc", "-fanalyzer", "-v"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if "unrecognized" in (res.stderr or "").lower():
            print("[extract] GCC local (v6.x) não suporta '-fanalyzer'. Usando flags suportadas: -O0 -Wpedantic -Wall -Wextra -fsyntax-only")
            return base_flags
        return ["-O0", "-fanalyzer", "-Wpedantic", "-Wall", "-Wextra", "-fsyntax-only"]
    except Exception:
        return base_flags


# =====================================================
# EXECUÇÃO DO GCC E PARSE DAS MENSAGENS
# =====================================================
GCC_MSG_REGEX = re.compile(
    r"^(?:.*?\.c):(\d+):(?:(\d+):)?\s*(error|warning|fatal error):\s*(.*)$",
    re.IGNORECASE,
)


def run_gcc_on_code(code: str, gcc_flags: list[str]) -> tuple[list[dict], str]:
    """Salva o código C em arquivo temporário, roda o GCC e retorna os erros estruturados."""
    with tempfile.NamedTemporaryFile(suffix=".c", mode="w", encoding="utf-8", delete=False) as tmp:
        tmp.write(code)
        tmp_path = tmp.name

    errors = []
    raw_output = ""

    try:
        cmd = ["gcc"] + gcc_flags + [tmp_path]
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        raw_output = res.stderr or ""

        for line in raw_output.splitlines():
            line_clean = line.strip()
            match = GCC_MSG_REGEX.search(line_clean)
            if match:
                line_num = int(match.group(1))
                col_num = int(match.group(2)) if match.group(2) else None
                severity = match.group(3).lower()
                message = match.group(4).strip()
                error_type = classify_message(message)

                errors.append({
                    "line": line_num,
                    "col": col_num,
                    "severity": severity,
                    "type": error_type,
                    "message": message,
                })
    except Exception as e:
        raw_output = f"Erro ao executar GCC: {e}"
    finally:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    return errors, raw_output


# =====================================================
# PROCESSAMENTO DO DATASET
# =====================================================
def main():
    base_dir = Path(__file__).resolve().parent
    input_csv = base_dir / "data" / "dataset.csv"
    output_csv = base_dir / "data" / "dataset_with_lines.csv"

    if not input_csv.exists():
        print(f"[extract] Erro: Arquivo de entrada {input_csv} não encontrado.")
        sys.exit(1)

    print(f"[extract] Carregando dataset original: {input_csv}")
    df = pd.read_csv(input_csv, dtype=str, keep_default_na=False)

    gcc_flags = get_gcc_flags()
    print(f"[extract] Comando GCC configurado: gcc {' '.join(gcc_flags)}")
    print(f"[extract] Processando {len(df)} amostras...")

    results = []
    total_errors_count = 0
    type_counter = Counter()

    for idx, row in df.iterrows():
        code = row.get("code", "")
        if not code.strip():
            continue

        errors, raw_output = run_gcc_on_code(code, gcc_flags)
        total_errors_count += len(errors)

        error_lines = sorted(list(set(e["line"] for e in errors)))
        error_types = sorted(list(set(e["type"] for e in errors)))

        for e in errors:
            type_counter[e["type"]] += 1

        results.append({
            "repository": row.get("repository", ""),
            "file": row.get("file", ""),
            "code": code,
            "error_lines": json.dumps(error_lines),
            "error_types": json.dumps(error_types, ensure_ascii=False),
            "errors_detail": json.dumps(errors, ensure_ascii=False),
            "raw_compiler_output": raw_output,
        })

        if (idx + 1) % 50 == 0 or (idx + 1) == len(df):
            print(f"[extract] {idx + 1}/{len(df)} códigos processados...")

    out_df = pd.DataFrame(results)
    out_df.to_csv(output_csv, index=False, encoding="utf-8")

    print("\n" + "=" * 60)
    print("EXTRAÇÃO CONCLUÍDA COM SUCESSO!")
    print("=" * 60)
    print(f"Novo dataset salvo em: {output_csv}")
    print(f"Total de códigos analisados: {len(out_df)}")
    print(f"Total de erros e alertas anotados com linha: {total_errors_count}")
    print("\nDistribuição de tipos de erro identificados nas linhas:")
    for err_type, count in type_counter.most_common():
        print(f"  {err_type:30s} : {count:>5} ocorrências")
    print("=" * 60)


if __name__ == "__main__":
    main()
