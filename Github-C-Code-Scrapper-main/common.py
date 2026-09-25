# =====================================================
# ERROR TAXONOMY
# =====================================================

ERROR_TAXONOMY = {
    # 1 — Erro sintático: estrutura do código viola as regras gramaticais da linguagem C
    # Ex: ponto-e-vírgula faltando, chaves não fechadas, parênteses extras
    "syntax_error": 1,

    # 2 — Erro semântico: código sintaticamente correto mas com significado errado
    # Ex: atribuição no lugar de comparação (= ao invés de ==)
    "semantic_error": 2,

    # 3 — Erro de variáveis: problemas relacionados à declaração ou uso de variáveis
    # Ex: variável não declarada, não utilizada, nome incorreto (typo)
    "variable_error": 3,

    # 4 — Erro de funções: uso incorreto de funções
    # Ex: número errado de argumentos, tipo de retorno ignorado, função não declarada
    "function_error": 4,

    # 5 — Erro de ponteiro: manipulação incorreta de ponteiros
    # Ex: ponteiro não inicializado, dereferência de NULL, aritmética de ponteiro errada
    "pointer_error": 5,

    # 6 — Erro de memória: problemas no gerenciamento dinâmico de memória
    # Ex: malloc sem free (leak), acesso fora dos limites, uso de gets()
    "memory_error": 6,

    # 7 — Erro com operadores: uso incorreto de operadores
    # Ex: operador bitwise no lugar de lógico, precedência errada, vírgula extra
    "operator_error": 7,

    # 8 — Dificuldade de abstração: código excessivamente complexo ou mal estruturado
    # Ex: excesso de scanf, falta de modularização, lógica desnecessariamente aninhada
    "abstraction_difficulty": 8,
}

# Mapeamento numérico -> nome legível em PT-BR (para o CSV e o modelo de ML)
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