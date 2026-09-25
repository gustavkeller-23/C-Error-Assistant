import csv
import ast
import pandas as pd

# Mapeamento de número -> label em PT-BR
LABEL_MAP = {
    1: "erro_de_sintaxe",
    2: "erro_semantico",
    3: "uso_incorreto_de_funcao",
    4: "erro_de_ponteiro",
    5: "erro_de_memoria",
    6: "erro_de_estrutura_de_controle",
    7: "dificuldade_com_mensagem_do_compilador",
    8: "erro_de_digitacao",
    9: "dificuldade_de_abstracao"
}

def convert_labels(raw_label):
    """Converte '[8]' ou '[1, 3]' para lista de strings PT-BR."""
    try:
        nums = ast.literal_eval(raw_label)
        if isinstance(nums, int):
            nums = [nums]
        return [LABEL_MAP.get(n, str(n)) for n in nums]
    except Exception:
        # Já pode ser uma string como "erro_de_digitacao"
        return [raw_label]

def clean_text(text):
    """Remove ou substitui caracteres ilegíveis, garantindo UTF-8 legível."""
    if not isinstance(text, str):
        return text
    # Tenta recodificar para limpar bytes corrompidos
    return text.encode("utf-8", errors="replace").decode("utf-8", errors="replace")

print("Lendo CSV original...")
df = pd.read_csv(
    "collected_c_code_dataset.csv",
    dtype=str,
    keep_default_na=False,
    encoding="utf-8",
    encoding_errors="replace"
)

print(f"Total de linhas: {len(df)}")
print("Colunas:", df.columns.tolist())

# 1. Converter labels para PT-BR
print("Convertendo labels para PT-BR...")
df["labels"] = df["labels"].apply(convert_labels)

# 2. Limpar caracteres ilegíveis em todas as colunas de texto
print("Limpando caracteres ilegíveis...")
for col in ["compiler_messages", "code"]:
    if col in df.columns:
        df[col] = df[col].apply(clean_text)

# 3. Salvar CSV corrigido
output_file = "collected_c_code_dataset_ptbr.csv"
print(f"Salvando em '{output_file}'...")
df.to_csv(
    output_file,
    index=False,
    quoting=csv.QUOTE_NONNUMERIC,
    escapechar='\\',
    encoding="utf-8"
)

print(f"\nConcluído! Arquivo salvo: {output_file}")
print(f"Total de registros: {len(df)}")

# Amostra dos labels convertidos
print("\nAmostra das primeiras 5 linhas (coluna labels):")
print(df["labels"].head())
