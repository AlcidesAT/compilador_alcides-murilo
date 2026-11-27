#Gerador de assembly RISC-V (para o simulador RARS)

#Le o TAC de cima para baixo e troca CADA instrucao por um bloco fixo de
#assembly. O padrao e sempre: carregar os valores em t0 e t1, fazer a
#conta e guardar o resultado de volta na memoria.

#Onde as variaveis ficam:
#    programa principal -> secao .data (x vira v_x)
#    dentro de funcao   -> na pilha: 0(sp) = ra, 4(sp) = 1a variavel, 8(sp) = 2a...
#                          cada chamada tem o seu espaco, por isso a recursao funciona

import sys
from pathlib import Path
from gerador_tac import gerar_tac, ler_arvore

texto = []      # linhas do codigo (.text)
dados = []      # variaveis e textos (.data)
pilha = {}      # variavel da funcao atual -> posicao na pilha (vazio no main)
tamanho = 0     # tamanho do espaco da funcao atual na pilha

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
    texto.append("    " + linha)


def endereco(nome):
    #Variavel da funcao: posicao na pilha. Senao: v_nome em .data.
    if nome in pilha:
        return f"{pilha[nome]}(sp)"
    if f"v_{nome}: .word 0" not in dados:
        dados.append(f"v_{nome}: .word 0")
    return f"v_{nome}"


def carregar(registrador, valor):
    #Numero: li (load immediate).   Variavel: lw (load word).
    if valor.isdigit():
        emitir(f"li   {registrador}, {valor}")
    else:
        emitir(f"lw   {registrador}, {endereco(valor)}")


def guardar(registrador, nome):
    #sw (store word). Em .data o RARS usa o t2 para calcular o endereco.
    auxiliar = "" if nome in pilha else ", t2"
    emitir(f"sw   {registrador}, {endereco(nome)}{auxiliar}")


def traduzir(i):
    #Uma instrucao do TAC -> um bloco fixo de assembly.
    global pilha, tamanho
    op, destino, arg1, arg2 = i["op"], i["destino"], i["arg1"], i["arg2"]

    if op == "rotulo":                       # L1:
        texto.append(f"{destino}:")

    elif op == "=":                          # x = y
        carregar("t0", arg1)
        guardar("t0", destino)

    elif op == "goto":                       # goto L1
        emitir(f"j    {arg1}")

    elif op == "ifFalse":                    # ifFalse x goto L1  (pula se x == 0)
        carregar("t0", arg1)
        emitir(f"beqz t0, {arg2}")

    elif op == "print":                      # ecall: a0 = valor, a7 = servico
        if arg1[0] in "\"'":                 # texto: servico 4
            rotulo = f"str_{len(dados)}"
            dados.append(f'{rotulo}: .asciz "{arg1[1:-1]}"')
            emitir(f"la   a0, {rotulo}")
            emitir("li   a7, 4")
        else:                                # numero: servico 1
            carregar("a0", arg1)
            emitir("li   a7, 1")
        emitir("ecall")
        emitir("li   a0, 10")                # pula linha: caractere 10 ('\n'), servico 11
        emitir("li   a7, 11")
        emitir("ecall")

    elif op == "fim":                        # fim do programa: servico 10
        emitir("li   a7, 10")
        emitir("ecall")

    elif op == "funcao":                     # fib:  reserva o espaco na pilha
        variaveis = arg1 + arg2              # parametros + locais
        pilha = {nome: 4 * (n + 1) for n, nome in enumerate(variaveis)}
        tamanho = 4 * (len(variaveis) + 1)   # +1 para guardar o ra
        texto.append(f"\nf_{destino}:")
        emitir(f"addi sp, sp, -{tamanho}")
        emitir("sw   ra, 0(sp)")
        for n, parametro in enumerate(arg1):     # a0, a1... vao para a pilha
            emitir(f"sw   a{n}, {pilha[parametro]}(sp)")

    elif op == "param":                      # param x  ->  a0 (1o), a1 (2o)...
        carregar(f"a{arg2}", arg1)

    elif op == "call":                       # pula para a funcao; o resultado volta em a0
        emitir(f"jal  f_{arg1}")
        guardar("a0", destino)

    elif op == "return":                     # resultado em a0, devolve a pilha e volta
        if arg1:
            carregar("a0", arg1)
        emitir("lw   ra, 0(sp)")
        emitir(f"addi sp, sp, {tamanho}")
        emitir("ret")

    else:                                    # t1 = a + b
        carregar("t0", arg1)
        carregar("t1", arg2)
        for linha in OPERACOES[op]:
            emitir(linha)
        guardar("t0", destino)


def gerar_riscv(arvore):
    global texto, dados, pilha
    texto, dados, pilha = [], [], {}
    for instrucao in gerar_tac(arvore):
        traduzir(instrucao)
    return "\n".join([".data"] + dados + ["", ".text"] + texto) + "\n"


def suportado(no, pai=None):
    #O gerador nao traduz decim, texto (fora do mostrar) nem ^.
    valor = str(no["valor"])
    if (no["tipo"] == "FLOAT" or valor.startswith(("decim ", "texto ")) or valor == "^"
            or (no["tipo"] == "STRING" and pai["tipo"] != "MOSTRAR")):
        print(f"assembly nao gerado: a linha {no['linha']} usa decim, texto ou ^")
        return False
    return all(suportado(filho, no) for filho in no["filhos"])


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
