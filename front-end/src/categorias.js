export const CATEGORIAS = {
  erro_sintatico: {
    titulo: "Erro sintático",
    descricao: "O código não segue a gramática da linguagem C: falta ponto e vírgula, parêntese, chave ou aspas.",
    errado: `int main(void) {
    int x = 10
    return x;
}`,
    certo: `int main(void) {
    int x = 10;
    return x;
}`,
  },
  erro_semantico: {
    titulo: "Erro semântico",
    descricao: "O código compila, mas não faz o que parece: por exemplo, uma atribuição usada como condição no lugar de uma comparação.",
    errado: `int x = 3;
if (x = 5) {
    printf("x vale 5\\n");
}`,
    certo: `int x = 3;
if (x == 5) {
    printf("x vale 5\\n");
}`,
  },
  erro_de_variaveis: {
    titulo: "Erro de variáveis",
    descricao: "Uso de variável não declarada, não inicializada, declarada duas vezes ou declarada e nunca usada.",
    errado: `int soma;
for (int i = 0; i < 10; i++) {
    soma += i;
}
printf("%d\\n", total);`,
    certo: `int soma = 0;
for (int i = 0; i < 10; i++) {
    soma += i;
}
printf("%d\\n", soma);`,
  },
  erro_de_funcoes: {
    titulo: "Erro de funções",
    descricao: "Chamada com número ou tipo de argumentos errado, função usada sem ter sido declarada, ou return incompatível com o tipo da função.",
    errado: `int maior(int a, int b) {
    return a > b ? a : b;
}

int main(void) {
    int m = maior(3);
    imprimir(m);
    return 0;
}`,
    certo: `#include <stdio.h>

int maior(int a, int b) {
    return a > b ? a : b;
}

int main(void) {
    int m = maior(3, 7);
    printf("%d\\n", m);
    return 0;
}`,
  },
  erro_de_ponteiro: {
    titulo: "Erro de ponteiro",
    descricao: "Mistura de ponteiro com valor comum, tipos de ponteiro incompatíveis ou desreferência de algo que não é ponteiro.",
    errado: `int valor = 5;
int *p = valor;
printf("%d\\n", *p);`,
    certo: `int valor = 5;
int *p = &valor;
printf("%d\\n", *p);`,
  },
  erro_de_memoria: {
    titulo: "Erro de memória",
    descricao: "Uso de memória já liberada, liberação dupla, vazamento (malloc sem free) ou acesso fora dos limites de um vetor.",
    errado: `int *v = malloc(3 * sizeof(int));
v[3] = 10;
free(v);
free(v);`,
    certo: `int *v = malloc(3 * sizeof(int));
v[2] = 10;
free(v);
v = NULL;`,
  },
  erro_de_operadores: {
    titulo: "Erro de operadores",
    descricao: "Operador aplicado a tipos incompatíveis ou a algo que não pode receber valor, ou falta de parênteses que muda a precedência.",
    errado: `int a = 2, b = 3;
a + b = 10;
if (a > 1 || b > 1 && a < 5) {
    printf("ok\\n");
}`,
    certo: `int a = 2, b = 3;
int c = a + b;
if ((a > 1 || b > 1) && a < 5) {
    printf("ok\\n");
}`,
  },
  dificuldade_de_abstracao: {
    titulo: "Dificuldade de abstração",
    descricao: "Estrutura do programa mal organizada: caminhos da função sem retorno, código inalcançável ou funções aninhadas.",
    errado: `int sinal(int x) {
    if (x > 0) {
        return 1;
    } else if (x < 0) {
        return -1;
    }
}`,
    certo: `int sinal(int x) {
    if (x > 0) {
        return 1;
    } else if (x < 0) {
        return -1;
    }
    return 0;
}`,
  },
};

export function buscarCategoria(nomeExibido) {
  const chave = nomeExibido
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .trim()
    .toLowerCase()
    .replace(/\s+/g, "_");
  return CATEGORIAS[chave] || null;
}
