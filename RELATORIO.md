## 1. Objetivo

O objetivo do projeto é criar, em Python, um analisador léxico para uma linguagem fictícia parecida com C/Java.

Ele deve:

* reconhecer os tokens usando expressões regulares;
* identificar e informar erros léxicos sem parar o programa;
* servir como primeira etapa do compilador, antes da análise sintática e semântica.

## 2. Linguagem utilizada

Foi escolhida uma linguagem própria em português. Ela mantém a mesma quantidade e função dos tokens pedidos no trabalho, mas usa palavras diferentes.

| Categoria        | Palavras                                                 |
| ---------------- | -------------------------------------------------------- |
| Palavras-chave   | `caso_isso`, `se_nao_isso`, `loop`, `retorna`, `mostrar` |
| Tipos            | `int`, `decim`, `texto`, `bool`, `void`                  |
| Booleanos        | `sim`, `nao`                                             |
| Identificadores  | `x`, `contador1`, `soma`                                 |
| Números inteiros | `42`, `0`, `1000`                                        |
| Números decimais | `3.14`, `9.99`                                           |
| Strings          | `"Ana"`, `"Ola, mundo"`                                  |
| Operadores       | `+ - * / ^ = == != < > <= >= && \|\|`                    |
| Símbolos         | `; , ( ) { }`                                            |
| Comentários      | `// comentário`                                          |

As variáveis possuem um tipo definido, como `int x = 10;`, e as funções também possuem tipo de retorno e parâmetros.

## 3. Estrutura do projeto

O projeto é simples e possui principalmente:

* `analisador_lexico.py` — código principal do analisador;
* `examples/` — arquivos usados para testar o programa.

Foi usado apenas o Python e bibliotecas que já vêm com ele, como `re`, `sys` e `pathlib`. 

## 4. Como o analisador funciona

O analisador utiliza um dicionário com expressões regulares para reconhecer cada tipo de token.

Em vez de separar o código apenas pelos espaços, ele percorre o texto posição por posição. Isso é importante porque símbolos podem estar juntos, como em:

`x==10`

ou:

`soma(a,b);`

Dessa forma, o programa consegue reconhecer corretamente os operadores e símbolos mesmo quando não existe espaço entre eles. 

### Ordem dos padrões

A ordem das expressões regulares é importante. Por exemplo:

* `1abc` precisa ser identificado como um identificador inválido;
* uma string fechada deve ser reconhecida antes de uma string inválida;
* `==` precisa ser reconhecido antes de `=`, para não virar dois tokens separados.

### Palavras reservadas

Palavras como `loop`, `retorna` e `mostrar` primeiro são reconhecidas como identificadores. Depois, o programa verifica se elas pertencem à lista de palavras reservadas.

Isso evita problemas como reconhecer `loopado` como `loop` + `ado`. 

### Número da linha

O programa conta as quebras de linha. Assim, quando encontra um erro, consegue informar em qual linha ele aconteceu. 

### Erros

Os erros são armazenados em uma lista e a análise continua normalmente. Assim, o programa consegue mostrar vários erros de uma vez, em vez de parar no primeiro. 

## 5. Erros tratados

O analisador identifica três principais tipos de erros:

* **Caractere inválido:** como `@`, `#` ou um `.` sozinho.
* **String não terminada:** quando falta a segunda aspas.
* **Identificador inválido:** como `1abc`, que começa com número.

Depois de encontrar um erro, o programa continua analisando o restante do código. 

## 6. Testes

Foram criados cinco arquivos para testar o analisador:

* `variaveis.mini` — testa declaração de variáveis;
* `funcoes.mini` — testa funções;
* `controle.mini` — testa estruturas de controle;
* `valido.mini` — testa um programa completo;
* `com_erros.mini` — testa os três tipos de erros.

O esperado é que os quatro primeiros não apresentem erros e que `com_erros.mini` mostre os erros de propósito. 

## 7. Principais dificuldades

As principais dificuldades foram:

* o `split()` não conseguia separar símbolos que estavam juntos ao código;
* a ordem das expressões regulares podia fazer um token ser reconhecido de forma errada;
* strings sem fechamento podiam acabar consumindo linhas seguintes.

Esses problemas foram resolvidos usando uma leitura posição por posição, ajustando a ordem dos padrões e fazendo a string inválida parar na quebra de linha. 

## 8. Como executar

O projeto usa o `uv`, e cada etapa do compilador virou um comando
(definido em `pyproject.toml`). Para executar todos os exemplos:

```bash
uv run lexico
uv run sintatico
uv run semantico
uv run tac
```

Para analisar apenas um arquivo:

```bash
uv run lexico examples/valido.mini
```

## 9. Aula 5 — Análise sintática

Depois do léxico, o passo seguinte do compilador é o analisador sintático
(`analisador_sintatico.py`), que verifica se a sequência de tokens forma um
programa válido segundo a gramática da linguagem, e monta a árvore
sintática correspondente. Ele foi feito propositalmente simples: o mínimo
necessário para reconhecer a gramática da linguagem do projeto.

### Técnica usada

Foi usada descida recursiva (recursive descent): cada regra da gramática
vira uma função Python, e uma função chama a outra na mesma ordem em que
uma regra aparece dentro da outra (`programa()` chama `declaracao()`, que
chama `bloco()`/`comando()`, que chama `expressao()`, etc). É a forma mais
direta de escrever um parser à mão, e a gramática completa (em BNF) está
comentada no topo do arquivo.

O código não usa classes, só funções. Duas variáveis no topo do arquivo
guardam onde o parser está: `lista_tokens` (os tokens vindos do léxico) e
`posicao` (o índice do token que está sendo lido). Funções pequenas leem o
token atual (`tipo_atual()`, `valor_atual()`, `linha_atual()`), passam para
o próximo (`avancar()`) ou exigem um token específico (`esperar_valor(";")`,
`esperar_tipo("IDENTIFICADOR")`).

### Precedência de operadores

As expressões respeitam a prioridade das operações da matemática. Para
isso, cada nível de prioridade virou uma função, e cada uma chama a do
nível mais forte para ler os lados da conta:

| Função        | Operadores              | Associatividade |
| ------------- | ----------------------- | --------------- |
| `expressao()` | `\|\|` OU lógico (mais fraca) | esquerda  |
| `e_logico()`  | `&&` E lógico           | esquerda        |
| `comparacao()`| `== != < > <= >=`       | esquerda        |
| `soma()`      | `+` `-`                 | esquerda        |
| `produto()`   | `*` `/`                 | esquerda        |
| `unario()`    | `-` unário (ex.: `-x`)  | direita         |
| `potencia()`  | `^` (potenciação)       | direita         |
| `termo()`     | número, nome, `( )` (mais forte) | —      |

Como `soma()` chama `produto()` para ler cada lado, a multiplicação entra
inteira dentro da soma: `2 + 3 * 4` vira `2 + (3 * 4)`. Ou seja, o operador
de maior prioridade fica mais fundo na árvore e é calculado primeiro.

Os operadores lógicos ficam nos dois níveis mais fracos, como em C/Java:
`&&` (E) vem antes de `||` (OU), e os dois vêm depois das comparações.
Assim `a > 1 || b < 2 && c == 3` vira `(a > 1) || ((b < 2) && (c == 3))`.

O `while` dentro de `expressao()`, `e_logico()`, `comparacao()`, `soma()` e
`produto()` junta várias contas do mesmo nível da esquerda para a direita
(`10 - 4 - 3` = `(10 - 4) - 3`).
A potenciação é associativa à direita, como na matemática
(`2 ^ 3 ^ 2` = `2 ^ (3 ^ 2)`): em `potencia()` o lado direito chama
`unario()` de novo, e é lá que entra a próxima potência. Ela também tem
prioridade sobre o menos unário (`-2 ^ 2` = `-(2 ^ 2)`).

### Árvore sintática

Cada função devolve um nó: um dicionário com `tipo`, `valor`, `filhos` e
`linha`, criado pela função `novo_no()`.
Ao final, a árvore inteira é impressa de forma indentada por
`imprimir_arvore()`, que percorre a árvore em **pré-ordem** (imprime o nó e
depois os filhos, por isso o pai aparece acima deles) — é a mesma ideia
das árvores de expressão/comando mostradas nos slides da Aula 5 (operador
como nó, operandos como filhos), só que aplicada à gramática real da
linguagem do projeto, e não a um exemplo abstrato.

### Tratamento de erros

Diferente do léxico, o parser para na primeira regra que não reconhecer:
assim que um token não bate com o esperado, `erro_sintatico()` faz um
`raise SyntaxError(...)` com a linha, e a análise é interrompida e volta
direto para o `except` da função `analisar()`. Essa é a parte mais simples de
implementar (não precisa de lógica de recuperação/sincronização) e é
suficiente para o nível deste exercício.

### Testes

Foi criado mais um arquivo de exemplo, `erros_sintaticos.mini`: um programa
lexicamente válido, mas com um erro de sintaxe proposital (`decim total =
;`, faltando o valor depois do `=`). Os outros quatro exemplos da Aula 4
continuam sendo usados como teste de regressão: devem gerar árvore
sintática completa e nenhum erro.

Também foi criado `precedencia.mini`, com expressões que misturam
operadores de prioridades diferentes; a árvore impressa mostra a ordem em
que cada operação seria calculada.

## 10. Aula 9 — Análise semântica

A terceira etapa (`analisador_semantico.py`) recebe a árvore sintática e
verifica se o programa faz sentido. Exemplo: `int x = sim;` está certo na
gramática, mas guardar um `bool` numa variável `int` não faz sentido.

A análise semântica só roda quando o arquivo não tem erro léxico nem
sintático: com a árvore pela metade, apareceriam erros falsos.

### Percurso da árvore

O código também não usa classes, só funções. A função principal,
`analisar_semantica()`, percorre os comandos do programa de cima para
baixo, uma vez só. Para cada comando, `analisar_comando()` olha o tipo do nó
(`DECL_VAR`, `SE`, `LOOP`...) e chama a função certa — é a ideia do
*Visitor* dos slides, feita com um `if/elif`.

O percurso é em profundidade, com os filhos visitados da esquerda para a
direita. A ordem depende do tipo de nó:

| Parte da árvore | Ordem | Onde no código | Por quê |
| --------------- | ----- | -------------- | ------- |
| Comandos (`DECL_FUNCAO`, `SE`, `LOOP`, `BLOCO`...) | **pré-ordem** | `analisar_comando()`, `analisar_funcao()`, `analisar_bloco()` | a função entra na tabela antes do corpo (recursão) e o escopo é aberto antes de visitar o bloco |
| Expressões (`OP`, `NEG`, `CHAMADA`...) | **pós-ordem** | `tipo_da_expressao()`, `tipo_da_operacao()` | o tipo do operador depende do tipo dos filhos |
| `int x = valor;` | **pós-ordem** | `analisar_declaracao()` | o valor é analisado antes de declarar o `x`, então em `int x = x;` o `x` da direita é outro, de antes |

Exemplo de pós-ordem: em `x + 2.0`, primeiro descobre que `x` é `int` e
`2.0` é `decim`, e só depois que a soma é `decim`.

Como a árvore é lida uma vez só, de cima para baixo, uma variável ou função
tem que ser declarada antes de ser usada (igual ao C). A recursão funciona
porque a função entra na tabela antes de o corpo dela ser analisado.

O andamento da análise fica em quatro variáveis no topo do arquivo
(`escopos`, `tabela`, `erros`, `funcao_atual`), que são zeradas no começo
de `analisar_semantica()` para cada arquivo analisado.

### Tabela de símbolos

É uma pilha de escopos: uma lista de dicionários `{nome: símbolo}`. Ao
entrar num bloco `{ }`, empilha um dicionário novo; ao sair, desempilha.
A busca vai do topo (escopo mais de dentro) até a base (global), por isso
uma variável de dentro pode ter o mesmo nome de uma de fora (sombreamento).
Cada símbolo guarda nome, categoria (variável, parâmetro ou função), tipo,
escopo (global, local ou aninhado), linha e, nas funções, o tipo de cada
parâmetro.

Parâmetros e corpo da função ficam no mesmo escopo, então
`int f(int a) { int a = 1; }` dá erro de nome repetido.

### Regras de tipo

| Operação              | Tipos aceitos                    | Resultado                    |
| --------------------- | -------------------------------- | ---------------------------- |
| `+ - * / ^`           | `int`/`decim`                    | `decim` se algum for `decim`, senão `int` |
| `+`                   | `texto` + `texto`                | `texto`                      |
| `< > <= >=`           | `int`/`decim`                    | `bool`                       |
| `== !=`               | dois números ou dois do mesmo tipo | `bool`                     |
| `&& \|\|`             | `bool` e `bool`                  | `bool`                       |
| `-` unário            | `int`/`decim`                    | o mesmo tipo                 |

Ao guardar um valor (declaração, atribuição, argumento ou `retorna`), o
tipo tem que ser igual. A única conversão automática é `int` → `decim`,
que não perde nada; `decim` → `int` dá erro, porque perderia a parte
decimal.

### Erros detectados

* variável ou função não declarada;
* nome repetido no mesmo escopo (variável, parâmetro ou função);
* nome reservado do compilador: `main` (o programa principal) e `t1`,
  `t2`... (temporários do TAC);
* tipos incompatíveis em contas, comparações, declarações e atribuições;
* variável ou parâmetro do tipo `void`;
* chamada com quantidade ou tipo de argumento errado;
* chamar uma variável como função, ou usar uma função sem `( )`;
* `retorna` com tipo errado, com valor numa função `void`, sem valor numa
  função que não é `void`, ou fora de função;
* função que não é `void` sem nenhum `retorna`;
* condição de `caso_isso`/`loop` que não é `bool`;
* `mostrar` de uma função `void`;
* função declarada dentro de um bloco.

Como no léxico, o analisador anota o erro e continua. Uma expressão com
erro recebe o tipo `erro`, que é aceito em qualquer lugar: assim um único
erro não gera uma cascata de erros falsos. Os erros saem ordenados pela
linha, no formato `linha 16: variavel 'z' nao declarada`.

Para ter a linha nas mensagens, o analisador sintático guarda a linha em
cada nó da árvore (`no["linha"]`).

### Testes

* `semantica.mini` — programa válido, baseado na simulação da aula
  (escopos global, local e aninhado), com sombreamento, recursão, função
  chamando outra função, conversão `int` → `decim` e os operadores `&&`/`||`;
* `erros_semanticos.mini` — um erro de cada tipo, com um comentário em
  cada linha dizendo qual é o erro esperado.

Os exemplos das aulas anteriores continuam passando sem erro.

Para executar:

```bash
uv run semantico
uv run semantico examples/semantica.mini
```

## 11. Código intermediário (TAC)

O `gerador_tac.py` transforma a árvore em **código de três endereços**:
uma lista de instruções simples, uma por linha, cada uma fazendo uma só
operação (destino, até dois operandos e um operador). Só roda se o programa
não tiver nenhum erro.

A árvore é percorrida em **pós-ordem**: a folha devolve ela mesma (`5`,
`x`) e cada operação guarda o resultado num temporário novo:

```
x = (a + b) * c;      t1 = a + b
                      t2 = t1 * c
                      x = t2
```

| Código fonte        | TAC                                          |
| ------------------- | -------------------------------------------- |
| `mostrar(x);`       | `print x`                                    |
| `soma(a, b)`        | `param a` / `param b` / `t1 = call soma, 2`  |
| `retorna x;`        | `return x` (`retorna;` vira `return 0`)      |
| `int soma(int a, int b) {` | `funcao soma a b`                     |
| `caso_isso`, `loop` | `ifFalse a < b goto L1` (ou `ifFalse x != 0 goto L1`), `goto L2`, rótulos `L1:` |
| `sim` / `nao`       | `1` / `0`                                    |
| `-x`                | `t1 = 0 - x` (o assembly não precisa de um caso só para ele) |

### Decisões pensando no assembly

* Cada instrução é **uma linha de texto**, igual aparece na tela; o
  gerador de assembly lê essas mesmas linhas.
* **Temporários** (estratégia ingênua): `nova_conta()` usa um contador que
  dá `t1`, `t2`, `t3`... e nunca repete um nome. Esses nomes são reservados:
  o semântico não deixa declarar uma variável `t1`, que se misturaria com o
  temporário.
* **Ordem**: primeiro o programa principal (`funcao main`, por isso `main`
  é um nome reservado), que termina com `fim`; depois as funções. Assim o
  assembly começa pelo main e nunca entra numa função sem ela ser chamada.
  Se uma função não termina com `return`, o gerador coloca um `return 0`.
* **Chamadas**: todos os argumentos são calculados antes dos `param`, para
  os `param` de `soma(3, dobro(4))` não se misturarem com os de `dobro`.
* **Condições** (`gerar_condicao()`): a condição do `caso_isso` e do
  `loop` fica inteira no desvio (`ifFalse i < 10 goto L2`), sem
  temporário; no assembly isso vira uma instrução só (`bge`). Se não for
  uma comparação (`ativo`, `a && b`), vira `ifFalse ativo != 0 goto L2`.
* `&&` e `||` são contas normais (sem curto-circuito).
* Versão simples, para apresentação: o TAC não renomeia variáveis
  sombreadas (um `x` declarado dentro de um bloco usa o mesmo nome do `x`
  de fora).

```bash
uv run tac
uv run tac examples/semantica.mini
```

## 12. Assembly RISC-V (RARS)

O `gerador_riscv.py` lê o TAC linha por linha, separa as palavras
(`split()`) e troca **cada linha por um bloco fixo de assembly** (um `if`
por tipo de instrução, função `traduzir()`), no mesmo estilo dos
exercícios de aula: carrega os valores em `t0`/`t1`, faz a conta em `t0` e
guarda o resultado na variável.

| TAC (no main)          | Assembly                                   | Linhas |
| ---------------------- | ------------------------------------------ | ------ |
| `x = y`                | `lw t0, y` / `la t1, x` / `sw t0, 0(t1)`   | 3 |
| `t1 = a + b`           | `lw t0, a` / `lw t1, b` / `add t0, t0, t1` / `la t1, temp1` / `sw t0, 0(t1)` | 5 |
| `t1 = a <= b`          | `lw` / `lw` / `slt` / `xori` / `la` / `sw` | 6 |
| `ifFalse a < b goto L1`| `lw t0, a` / `lw t1, b` / `bge t0, t1, L1` | 3 |
| `goto L1`              | `j L1`                                     | 1 |
| `param x`              | `lw a0, x` (2º param em `a1`...)           | 1 |
| `t1 = call f, n`       | `jal f` / `mv t0, a0` / `la t1, temp1` / `sw t0, 0(t1)` | 4 |
| `return x`             | `lw a0, x` / `lw ra` / `addi sp` / `ret`   | 4 |
| `fim`                  | `li a7, 10` / `ecall` (encerra o programa) | 2 |
| `print x`              | `li a7, 1` / `lw a0, x` / `ecall` + pular linha (3) | 6 |
| `funcao f a b`         | `addi sp, sp, -400` / `sw ra` / um `sw` por parâmetro | 2 + n |

* **Variáveis do programa principal ficam no `.data`** com o próprio nome
  (`x: .word 0`), igual aos exercícios: lê com `lw t0, x` e grava com
  `la t1, x` (endereço de `x` em `t1`) + `sw t0, 0(t1)`. A função `lugar()`
  anota cada nome novo para o `.data`. Os temporários do TAC também ficam
  lá, mas `t1` vira `temp1`, porque `t1` já é o nome de um registrador.
* **Nas funções tudo fica na pilha**. Cada função reserva 400 bytes quando
  começa: `0(sp)` guarda o `ra` (endereço de volta) e as variáveis ganham
  `4(sp)`, `8(sp)`... na ordem em que aparecem (lê com `lw t0, 4(sp)`,
  grava com `sw t0, 4(sp)`). Cada chamada ganha o seu pedaço da pilha, por
  isso a recursão (`fib`) funciona: se o `n` do `fib` ficasse no `.data`, a
  chamada de dentro apagaria o `n` da chamada de fora. O tamanho é fixo
  para não precisar contar as variáveis antes (cabem 99 por função,
  contando os temporários).
* Os argumentos vão em `a0`, `a1`...: o gerador conta os `param` e zera a
  conta no `call`. O resultado volta em `a0` e vai para `t0`
  (`mv t0, a0`), para ser guardado igual a uma conta.
* As contas ficam numa tabela só (`OPERACOES`): operador → instruções. O
  RISC-V só tem `slt` ("menor que"), então quando uma comparação é
  guardada (`bool ok = a >= b;`) `>`, `<=`, `>=`, `==` e `!=` são montados
  a partir dele (ou de `sub` + teste de zero).
* Nos desvios o RISC-V já tem a comparação pronta. O `ifFalse` pula quando
  a condição é **falsa**, então usa o desvio contrário (tabela
  `CONTRARIO`): `<` → `bge`, `>` → `ble`, `<=` → `bgt`, `>=` → `blt`,
  `==` → `bne`, `!=` → `beq`. Ex.: `loop (i < 10)` → `bge t0, t1, L2`.
* Constantes usam `li` em vez de `lw`.
* Não traduz `decim`, `texto` fora de `mostrar("...")` nem `^`: nesses
  casos avisa a linha e não gera o `.asm`.
* Uma função só enxerga os próprios parâmetros e variáveis: usar dentro
  dela uma variável do programa principal não funciona no assembly.
* Funções e variáveis do programa principal viram rótulos no assembly,
  então não podem ter o nome de um registrador (`a0`, `sp`...) nem de um
  rótulo do gerador (`L1`, `texto1`, `temp1`...).

```bash
uv run riscv examples/fibonacci.mini
```
