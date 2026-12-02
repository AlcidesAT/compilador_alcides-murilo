#Gerador de assembly RISC-V (RARS), no estilo dos exercicios de aula. Cada linha do TAC vira um bloco fixo.
#main: as variaveis ficam no .data (x: .word 0): le com lw t0, x / grava com la t1, x + sw t0, 0(t1).
#Funcoes: tudo na pilha, 400 bytes por chamada (0(sp) = ra, 4(sp) = 1a variavel...): assim a recursao funciona.
#Registradores: t0/t1 = contas | a0, a1... = argumentos (a0 = retorno) | a7 = servico | ra = volta

import sys
from pathlib import Path
from gerador_tac import gerar_tac, ler_arvore

codigo = []       # linhas do assembly (.text)
variaveis = {}    # variavel do main -> rotulo no .data (x -> x, t1 -> temp1)
textos = []       # textos do mostrar("...") (.data)
funcao = "main"   # funcao que esta sendo traduzida
pilha = {}        # variavel da funcao atual -> lugar na pilha
argumento = 0     # proximo registrador de argumento: a0, a1...

# operador -> instrucoes (valores em t0 e t1, resultado em t0)
OPERACOES = {
    "+":  ["add  t0, t0, t1"],
    "-":  ["sub  t0, t0, t1"],
    "*":  ["mul  t0, t0, t1"],
    "/":  ["div  t0, t0, t1"],
    "&&": ["and  t0, t0, t1"],
    "||": ["or   t0, t0, t1"],
    "<":  ["slt  t0, t0, t1"],                       # slt = 1 se menor, senao 0
    ">":  ["slt  t0, t1, t0"],                       # a > b   =  b < a
    "<=": ["slt  t0, t1, t0", "xori t0, t0, 1"],     # a <= b  =  nao (b < a)
    ">=": ["slt  t0, t0, t1", "xori t0, t0, 1"],     # a >= b  =  nao (a < b)
    "==": ["sub  t0, t0, t1", "seqz t0, t0"],        # a - b == 0
    "!=": ["sub  t0, t0, t1", "snez t0, t0"],        # a - b != 0
}

# ifFalse a < b goto L1: pula quando a comparacao e FALSA, por isso usa o desvio contrario (< vira bge)
CONTRARIO = {"<": "bge", ">": "ble", "<=": "bgt", ">=": "blt", "==": "bne", "!=": "beq"}


def emitir(*linhas):
    #Uma ou mais instrucoes, recuadas:  emitir("li   a7, 10", "ecall")
    for linha in linhas:
        codigo.append("    " + linha)


def lugar(nome):
    #main: rotulo no .data (o t1 do TAC vira temp1, pois t1 e registrador)    funcao: 4(sp), 8(sp)... (0(sp) e do ra)
    if funcao == "main":
        variaveis[nome] = "temp" + nome[1:] if nome[0] == "t" and nome[1:].isdigit() else nome
        return variaveis[nome]
    return f"{pilha.setdefault(nome, 4 * len(pilha) + 4)}(sp)"


def carregar(registrador, valor):
    #Numero: li t0, 5    Variavel: lw t0, x  (numa funcao: lw t0, 4(sp))
    emitir(f"li   {registrador}, {valor}" if valor.isdigit() else f"lw   {registrador}, {lugar(valor)}")


def traduzir(linha):
    #Uma linha do TAC -> um bloco de assembly.
    global funcao, pilha, argumento
    p = linha.split()                            # "t1 = a + b" -> ["t1", "=", "a", "+", "b"]

    if p[0].endswith(":"):                       # L1:  ->  L1:
        codigo.append(p[0])

    elif len(p) > 1 and p[1] == "=":             # x = ...  (o valor termina em t0 e vai para x)
        if p[2] == "call":                       # t1 = call fib, 1  ->  jal fib / mv t0, a0  (retorno vem em a0)
            emitir(f"jal  {p[3][:-1]}", "mv   t0, a0")   # [:-1] tira a virgula
            argumento = 0
        else:                                    # t1 = a + b  ->  lw t0, a / lw t1, b / add t0, t0, t1
            carregar("t0", p[2])
            if len(p) == 5:                      # tem operador
                carregar("t1", p[4])
                emitir(*OPERACOES[p[3]])
        if funcao == "main":                     # main: la t1, x / sw t0, 0(t1)  (t1 = endereco de x)
            emitir(f"la   t1, {lugar(p[0])}", "sw   t0, 0(t1)")
        else:                                    # funcao: sw t0, 4(sp)
            emitir(f"sw   t0, {lugar(p[0])}")

    elif p[0] == "funcao":                       # funcao soma a b  ->  soma: / reserva pilha / salva ra e parametros
        funcao, pilha = p[1], {}
        codigo.append(f"\n{funcao}:")
        if funcao != "main":                     # o main nao usa a pilha: as variaveis dele ficam no .data
            emitir("addi sp, sp, -400", "sw   ra, 0(sp)")
        for n, parametro in enumerate(p[2:]):    # parametros chegam em a0, a1...
            emitir(f"sw   a{n}, {lugar(parametro)}")

    elif p[0] == "param":                        # param x  ->  a0 (1o), a1 (2o)...
        carregar(f"a{argumento}", p[1])
        argumento = argumento + 1

    elif p[0] == "return":                       # return x  ->  a0 = x / pega ra / libera pilha / ret
        carregar("a0", p[1])
        emitir("lw   ra, 0(sp)", "addi sp, sp, 400", "ret")

    elif p[0] == "ifFalse":                      # ifFalse a < b goto L1  ->  lw t0, a / lw t1, b / bge t0, t1, L1
        carregar("t0", p[1])
        carregar("t1", p[3])
        emitir(f"{CONTRARIO[p[2]]:4} t0, t1, {p[5]}")

    elif p[0] == "goto":                         # goto L1  ->  j L1
        emitir(f"j    {p[1]}")

    elif p[0] == "print":                        # a7 = servico (1 numero, 4 texto), a0 = valor
        valor = linha.strip()[6:]                # tira o "print "
        if valor[0] in "\"'":                    # texto vai para o .data
            textos.append(f'texto{len(textos) + 1}: .asciz "{valor[1:-1]}"')
            emitir("li   a7, 4", f"la   a0, texto{len(textos)}")
        else:
            emitir("li   a7, 1")
            carregar("a0", valor)
        emitir("ecall", "li   a7, 11", "li   a0, 10", "ecall")    # mostra e pula linha ('\n' = 10, servico 11)

    elif p[0] == "fim":                          # servico 10: encerra o programa
        emitir("li   a7, 10", "ecall")


def gerar_riscv(arvore):
    #Gera o TAC, traduz linha por linha e junta: .data (variaveis do main e textos) + .text (codigo).
    global codigo, variaveis, textos
    codigo, variaveis, textos = [], {}, []
    for linha in gerar_tac(arvore):
        traduzir(linha)
    dados = [f"{rotulo}: .word 0" for rotulo in variaveis.values()]
    return "\n".join([".data"] + dados + textos + ["", ".text", ".globl main"] + codigo) + "\n"


def suportado(no):
    #So int e bool: recusa decim, texto e ^ (aceita so o mostrar("...") direto).
    if no["tipo"] == "MOSTRAR" and no["filhos"][0]["tipo"] == "STRING":
        return True
    valor = str(no["valor"])
    if no["tipo"] in ["FLOAT", "STRING"] or valor == "^" or valor.startswith(("decim ", "texto ")):
        print(f"assembly nao gerado: a linha {no['linha']} usa decim, texto ou ^")
        return False
    return all(suportado(filho) for filho in no["filhos"])


def main():
    # com um arquivo: so ele; sem nada: todos os exemplos. Salva o .asm ao lado do .mini.
    arquivos = [Path(a) for a in sys.argv[1:]] or sorted(Path(__file__).parent.glob("examples/*.mini"))
    tudo_ok = True
    for caminho in arquivos:
        arvore = ler_arvore(caminho)
        if arvore is None or not suportado(arvore):
            tudo_ok = False
        else:
            assembly = gerar_riscv(arvore)
            caminho.with_suffix(".asm").write_text(assembly, encoding="utf-8")
            print(assembly)
            print(f"salvo em {caminho.with_suffix('.asm')}")
        print()
    sys.exit(0 if tudo_ok else 1)                # 0 = sem erro, 1 = algum erro


if __name__ == "__main__":
    main()
