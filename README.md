# compilador_alcides-murilo

Compilador didático desenvolvido para a disciplina de Compiladores.

**Aula 4 — Análise Léxica**: implementação de um analisador léxico (scanner)
completo, escrito em Python puro (só a biblioteca padrão), para uma
linguagem fictícia de tipagem estática com sintaxe no estilo C/Java.

**Aula 5 — Análise Sintática**: implementação de um analisador sintático
(parser) simples, de descida recursiva, que consome os tokens produzidos
pelo analisador léxico e monta a árvore sintática do programa, parando no
primeiro erro de sintaxe encontrado.

**Aula 9 — Análise Semântica**: implementação de um analisador semântico
que percorre a árvore sintática, monta a tabela de símbolos (pilha de
escopos) e verifica declarações, escopos e tipos.

**Código Intermediário (TAC)**: transforma a árvore numa lista de
instruções simples de três endereços (`t1 = a + b`).

**Geração de Assembly RISC-V (RARS)**: traduz o TAC para assembly RISC-V
(RV32IM) que roda no simulador [RARS](https://github.com/TheThirdOne/rars).
O exemplo `examples/fibonacci.mini` mostra a sequência de Fibonacci com loop
e com recursão.

O relatório com as decisões de projeto está em [`RELATORIO.md`](RELATORIO.md).

## Requisitos

- [uv](https://docs.astral.sh/uv/). Ele baixa sozinho o Python certo (versão
  em `.python-version`) e prepara o ambiente na primeira execução — não
  precisa instalar mais nada.
- Nenhuma dependência externa — só `re`, `sys` e `pathlib`, todas da
  biblioteca padrão.

## Uso

Cada etapa do compilador é um comando do uv. Sem argumento, ele roda sobre
**todos** os programas de exemplo em `examples/`, um atrás do outro — é a
forma de demonstração/teste deste projeto:

```bash
uv run lexico
uv run sintatico
uv run semantico
uv run tac
uv run riscv
```

Para analisar um arquivo específico:

```bash
uv run semantico examples/semantica.mini
uv run tac examples/funcoes.mini
uv run riscv examples/fibonacci.mini
```

### Rodando no RARS

`uv run riscv arquivo.mini` imprime o assembly e salva `arquivo.asm` ao lado
do `.mini`. No RARS: **File → Open** no `.asm`, **Run → Assemble** (F3) e
**Run → Go** (F5); a saída aparece na aba *Run I/O*. Também dá para rodar
pelo terminal: `java -jar rars.jar nc examples/fibonacci.asm`.

Como o código é organizado (cada linha do TAC vira um bloco fixo de
assembly, no estilo dos exercícios de aula):

- o programa principal (`main`) vem primeiro e termina com a chamada de
  sistema `Exit`; as funções ficam depois dele;
- as variáveis do programa principal ficam no `.data` com o próprio nome
  (`x: .word 0`): lê com `lw t0, x` e grava com `la t1, x` + `sw t0, 0(t1)`.
  Os temporários do TAC também, mas `t1` vira `temp1` (`t1` é nome de
  registrador);
- `caso_isso`/`loop` viram um desvio só: `i < 10` → `bge t0, t1, L2` (pula
  quando a condição é falsa);
- nas funções tudo fica na pilha: cada chamada reserva 400 bytes e ganha o
  seu espaço (por isso a recursão funciona);
- argumentos vão em `a0`, `a1`... e o valor de retorno volta em `a0`;
- `mostrar` usa as chamadas de sistema do RARS (`PrintInt`, `PrintString`)
  e pula linha depois; booleanos aparecem como `1`/`0`.

Limitações: o gerador não traduz `decim` (precisaria dos registradores de
ponto flutuante), `texto` fora de um `mostrar("...")` direto nem `^` (o
RISC-V não tem instrução de potência); nesses casos ele avisa a linha e
não gera o `.asm`. Além disso, uma função só enxerga os próprios
parâmetros e variáveis (não as do programa principal). Funções e variáveis
do programa principal viram rótulos no assembly, então não podem ter o
nome de um registrador (`a0`, `sp`...) nem de um rótulo do gerador (`L1`,
`texto1`, `temp1`...).

Cada etapa roda as anteriores internamente: o sintático roda o léxico, e o
semântico roda o léxico + sintático. A análise semântica só acontece se o
arquivo não tiver erro léxico nem sintático, e o TAC só é gerado se não
houver erro em nenhuma das três análises.

Os programas encerram com código de saída `0` quando não há erro em
nenhum arquivo analisado, e `1` quando há pelo menos um erro em algum deles
(a lista completa de erros é sempre impressa).

## Estrutura do projeto

```
analisador_lexico.py     dicionário `tokens`, função tokenize() e a CLI (main())
analisador_sintatico.py  gramática (BNF em comentário), uma função por regra
                          (descida recursiva), nós da árvore como dicionários
                          e a CLI (main())
analisador_semantico.py  tabela de símbolos (pilha de escopos), verificação
                          de tipos e a CLI (main())
gerador_tac.py           gera o código de três endereços (TAC) e a CLI (main())
gerador_riscv.py         traduz o TAC para assembly RISC-V (RARS) e a CLI (main())
pyproject.toml           projeto do uv: define os comandos lexico, sintatico, semantico, tac e riscv
.python-version          versão do Python que o uv usa
uv.lock                  arquivo gerado pelo uv (não editar à mão)
examples/
  valido.mini           programa completo sem erros (todos os recursos obrigatórios)
  variaveis.mini        declaração de variáveis de todos os tipos
  funcoes.mini          declaração de funções (com/sem retorno) e chamadas
  controle.mini         estruturas de controle (caso_isso / se_nao_isso / loop)
  com_erros.mini        programa com os três tipos de erro léxico propositais
  erros_sintaticos.mini programa lexicamente válido, mas com um erro de sintaxe proposital
  fibonacci.mini        sequência de Fibonacci (loop e recursão), para gerar assembly
  fibonacci.asm         assembly RISC-V gerado a partir do fibonacci.mini (abre no RARS)
  precedencia.mini      expressões que mostram a precedência/associatividade dos operadores
  semantica.mini        programa válido: escopos, sombreamento, recursão, conversão int -> decim
  erros_semanticos.mini programa correto na sintaxe, mas com erros semânticos propositais
```

## A linguagem

A linguagem usa um vocabulário próprio em português, em vez das palavras em
inglês sugeridas no enunciado (mesma quantidade e papel de cada categoria:
5 palavras-chave, 5 tipos incluindo `void`, 2 booleanos). A especificação
completa está no `RELATORIO.md`. Em resumo:

| Categoria           | Palavras da linguagem                          | Equivalente no enunciado |
|----------------------|-------------------------------------------------|----------------------------|
| Palavras-chave       | `caso_isso`, `se_nao_isso`, `loop`, `retorna`, `mostrar` | `if`, `else`, `while`, `return`, `print` |
| Tipos                | `int`, `decim`, `texto`, `bool`, `void`         | `int`, `float`, `string`, `bool`, `void` |
| Booleanos            | `sim`, `nao`                                     | `true`, `false`            |

- **Identificadores**: começam com letra ou `_`, seguidos de letras, dígitos ou `_`
- **Literais**: inteiros (`42`), ponto flutuante (`3.14`), strings (`"texto"`)
- **Operadores**: `+ - * / ^ = == != < > <= >= && ||` (`^` é potenciação,
  `&&` é o E lógico e `||` é o OU lógico)
- **Precedência** (maior → menor): `( )`, `^` (assoc. à direita), `-` unário,
  `* /`, `+ -`, comparações (`== != < > <= >=`), `&&`, `||`
- **Símbolos**: `; , ( ) { }`
- **Comentários**: de linha, iniciados por `//`
- **Blocos**: delimitados por `{` e `}` (não há indentação significativa)
