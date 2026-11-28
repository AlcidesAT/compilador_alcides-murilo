#Gerador de assembly RISC-V (para o simulador RARS)

#Le o TAC linha por linha e troca CADA linha por um bloco fixo de assembly.
#O padrao e sempre: carregar os valores em t0 e t1, fazer a conta e guardar
#o resultado de volta na memoria.

#Toda variavel fica na PILHA. Cada funcao (o main tambem) reserva 400 bytes
#quando comeca: 0(sp) = ra (endereco de volta), 4(sp) = 1a variavel,
#8(sp) = 2a... Cada chamada tem o seu espaco, por isso a recursao funciona.

import sys
from pathlib import Path
from gerador_tac import gerar_tac, ler_arvore

codigo = []     # linhas do assembly (.text)
textos = []     # textos do mostrar("...") (.data)
pilha = {}      # variavel da funcao atual -> lugar na pilha
argumento = 0   # proximo registrador de argumento: a0, a1, a2...

# operador -> instrucoes. Os valores ja estao em t0 e t1; o resultado fica em t0.
OPERACOES = {
    "+":  ["add  t0, t0, t1"],
    "-":  ["sub  t0, t0, t1"],
    "*":  ["mul  t0, t0, t1"],
    "/":  ["div  t0, t0, t1"],
    "&&": ["and  t0, t0, t1"],
    "||": ["or   t0, t0, t1"],
    "<":  ["slt  t0, t0, t1"],                       # slt = "menor que"
    ">":  ["slt  t0, t1, t0"],                       # a > b   =  b < a
    "<=": ["slt  t0, t1, t0", "xori t0, t0, 1"],     # a <= b  =  nao (b < a)
    ">=": ["slt  t0, t0, t1", "xori t0, t0, 1"],     # a >= b  =  nao (a < b)
    "==": ["sub  t0, t0, t1", "seqz t0, t0"],        # a - b == 0
    "!=": ["sub  t0, t0, t1", "snez t0, t0"],        # a - b != 0
}


def emitir(linha):
    codigo.append("    " + linha)


def lugar(nome):
    #Lugar da variavel na pilha. Na primeira vez ela ganha o proximo livre.
    if nome not in pilha:
        pilha[nome] = 4 * (len(pilha) + 1)       # 4(sp), 8(sp)... (0(sp) e do ra)
    return f"{pilha[nome]}(sp)"


def carregar(registrador, valor):
    #Numero: li (load immediate).   Variavel: lw (load word).
    if valor.isdigit():
        emitir(f"li   {registrador}, {valor}")
    else:
        emitir(f"lw   {registrador}, {lugar(valor)}")


def traduzir(linha):
    #Uma linha do TAC -> um bloco fixo de assembly.
    global pilha, argumento
    p = linha.split()                            # "t1 = a + b" -> ["t1", "=", "a", "+", "b"]

    if p[0].endswith(":"):                       # L1:
        codigo.append(p[0])

    elif len(p) > 1 and p[1] == "=":             # x = ...
        if p[2] == "call":                       # t1 = call fib, 1  (o [:-1] tira a virgula)
            emitir(f"jal  {p[3][:-1]}")          # pula para a funcao; o resultado volta em a0
            argumento = 0
            emitir(f"sw   a0, {lugar(p[0])}")
        else:                                    # x = y   ou   t1 = a + b
            carregar("t0", p[2])
            if len(p) == 5:                      # tem conta: o 2o valor vai em t1
                carregar("t1", p[4])
                for instrucao in OPERACOES[p[3]]:
                    emitir(instrucao)
            emitir(f"sw   t0, {lugar(p[0])}")

    elif p[0] == "funcao":                       # funcao fib n:  reserva o espaco na pilha
        pilha = {}
        codigo.append(f"\n{p[1]}:")
        emitir("addi sp, sp, -400")
        emitir("sw   ra, 0(sp)")
        for n, parametro in enumerate(p[2:]):    # os parametros chegam em a0, a1...
            emitir(f"sw   a{n}, {lugar(parametro)}")

    elif p[0] == "param":                        # param x  ->  a0 (1o), a1 (2o)...
        carregar(f"a{argumento}", p[1])
        argumento = argumento + 1

    elif p[0] == "return":                       # resultado em a0, devolve a pilha e volta
        carregar("a0", p[1])
        emitir("lw   ra, 0(sp)")
        emitir("addi sp, sp, 400")
        emitir("ret")

    elif p[0] == "ifFalse":                      # ifFalse x goto L1  (pula se x == 0)
        carregar("t0", p[1])
        emitir(f"beqz t0, {p[3]}")

    elif p[0] == "goto":                         # goto L1
        emitir(f"j    {p[1]}")

    elif p[0] == "print":                        # ecall: a0 = valor, a7 = servico
        valor = linha.strip()[6:]                # o que vem depois de "print "
        if valor[0] in "\"'":                    # texto: servico 4
            rotulo = f"texto{len(textos) + 1}"
            textos.append(f'{rotulo}: .asciz "{valor[1:-1]}"')
            emitir(f"la   a0, {rotulo}")
            emitir("li   a7, 4")
        else:                                    # numero: servico 1
            carregar("a0", valor)
            emitir("li   a7, 1")
        emitir("ecall")
        emitir("li   a0, 10")                    # pula linha: caractere 10 ('\n'), servico 11
        emitir("li   a7, 11")
        emitir("ecall")

    elif p[0] == "fim":                          # fim do programa: servico 10
        emitir("li   a7, 10")
        emitir("ecall")


def gerar_riscv(arvore):
    global codigo, textos
    codigo, textos = [], []
    for linha in gerar_tac(arvore):
        traduzir(linha)
    return "\n".join([".data"] + textos + ["", ".text"] + codigo) + "\n"


def suportado(no):
    #O assembly so trabalha com int e bool: recusa decim, texto e ^
    #(o unico texto aceito e o mostrar("...") direto).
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
    sys.exit(0 if tudo_ok else 1)


if __name__ == "__main__":
    main()
