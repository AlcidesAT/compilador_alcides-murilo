#Gerador de assembly RISC-V (RARS)
#Cada linha do TAC vira um bloco fixo: valores em t0/t1, a conta, resultado de volta na pilha.
#Pilha: cada funcao (o main tambem) reserva 400 bytes. 0(sp) = ra, 4(sp) = 1a variavel, 8(sp) = 2a...
#Registradores: t0/t1 = contas | a0, a1... = argumentos (a0 = retorno) | a7 = servico | ra = volta
#Obs: t1, t2... do TAC sao variaveis na pilha, nao os registradores t0/t1.

import sys
from pathlib import Path
from gerador_tac import gerar_tac, ler_arvore

codigo = []     # linhas do assembly (.text)
textos = []     # textos do mostrar("...") (.data)
pilha = {}      # variavel da funcao atual -> lugar na pilha
argumento = 0   # proximo registrador de argumento: a0, a1...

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


def emitir(linha):
    codigo.append("    " + linha)


def lugar(nome):
    #Lugar da variavel na pilha; variavel nova ganha o proximo: 4(sp), 8(sp)...
    if nome not in pilha:
        pilha[nome] = 4 * (len(pilha) + 1)       # 0(sp) e do ra
    return f"{pilha[nome]}(sp)"


def carregar(registrador, valor):
    #Numero: li t0, 5    Variavel: lw t0, 4(sp)
    if valor.isdigit():
        emitir(f"li   {registrador}, {valor}")
    else:
        emitir(f"lw   {registrador}, {lugar(valor)}")


def traduzir(linha):
    #Uma linha do TAC -> um bloco de assembly.
    global pilha, argumento
    p = linha.split()                            # "t1 = a + b" -> ["t1", "=", "a", "+", "b"]

    if p[0].endswith(":"):                       # L1:  ->  L1:
        codigo.append(p[0])

    elif len(p) > 1 and p[1] == "=":             # x = ...
        if p[2] == "call":                       # t1 = call fib, 1  ->  jal fib / sw a0, t1
            emitir(f"jal  {p[3][:-1]}")          # [:-1] tira a virgula
            argumento = 0
            emitir(f"sw   a0, {lugar(p[0])}")
        else:                                    # t1 = a + b  ->  lw t0, a / lw t1, b / add / sw t0, t1
            carregar("t0", p[2])
            if len(p) == 5:                      # tem operador
                carregar("t1", p[4])
                for instrucao in OPERACOES[p[3]]:
                    emitir(instrucao)
            emitir(f"sw   t0, {lugar(p[0])}")

    elif p[0] == "funcao":                       # funcao soma a b  ->  soma: / reserva pilha / salva ra
        pilha = {}
        codigo.append(f"\n{p[1]}:")
        emitir("addi sp, sp, -400")
        emitir("sw   ra, 0(sp)")
        for n, parametro in enumerate(p[2:]):    # parametros chegam em a0, a1...
            emitir(f"sw   a{n}, {lugar(parametro)}")

    elif p[0] == "param":                        # param x  ->  a0 (1o), a1 (2o)...
        carregar(f"a{argumento}", p[1])
        argumento = argumento + 1

    elif p[0] == "return":                       # return x  ->  a0 = x / pega ra / libera pilha / ret
        carregar("a0", p[1])
        emitir("lw   ra, 0(sp)")
        emitir("addi sp, sp, 400")
        emitir("ret")

    elif p[0] == "ifFalse":                      # ifFalse x goto L1  ->  beqz t0, L1  (pula se 0)
        carregar("t0", p[1])
        emitir(f"beqz t0, {p[3]}")

    elif p[0] == "goto":                         # goto L1  ->  j L1
        emitir(f"j    {p[1]}")

    elif p[0] == "print":                        # a0 = valor, a7 = servico (1 numero, 4 texto)
        valor = linha.strip()[6:]                # tira o "print "
        if valor[0] in "\"'":                    # texto vai para o .data
            rotulo = f"texto{len(textos) + 1}"
            textos.append(f'{rotulo}: .asciz "{valor[1:-1]}"')
            emitir(f"la   a0, {rotulo}")
            emitir("li   a7, 4")
        else:
            carregar("a0", valor)
            emitir("li   a7, 1")
        emitir("ecall")
        emitir("li   a0, 10")                    # pula linha: '\n' com o servico 11
        emitir("li   a7, 11")
        emitir("ecall")

    elif p[0] == "fim":                          # servico 10: encerra o programa
        emitir("li   a7, 10")
        emitir("ecall")


def gerar_riscv(arvore):
    #Gera o TAC, traduz linha por linha e junta: .data (textos) + .text (codigo).
    global codigo, textos
    codigo, textos = [], []
    for linha in gerar_tac(arvore):
        traduzir(linha)
    return "\n".join([".data"] + textos + ["", ".text"] + codigo) + "\n"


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
