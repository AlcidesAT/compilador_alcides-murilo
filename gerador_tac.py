#Gerador de Codigo Intermediario (TAC)

#TAC = codigo de tres enderecos: cada instrucao faz UMA operacao, com um
#destino, ate dois operandos e um operador.
#    x = (a + b) * c;     vira     t1 = a + b
#                                  t2 = t1 * c
#                                  x = t2

#A arvore e percorrida em POS-ORDEM: primeiro os filhos, depois o no. A
#folha devolve ela mesma (5, x) e cada conta guarda o resultado num
#temporario novo: t1, t2, t3... (estrategia ingenua, o contador so aumenta).

#Cada instrucao e um dicionario {op, destino, arg1, arg2}, para o assembly
#ler os campos direto. formatar() so monta o texto para mostrar na tela.

import sys
from pathlib import Path
from analisador_sintatico import analisar
from analisador_semantico import analisar_semantica

instrucoes = []   # todas as instrucoes geradas
temporarios = 0   # ultimo tN criado
rotulos = 0       # ultimo LN criado
locais = []       # variaveis da funcao atual (no main a lista nao e usada)


def gerar_tac(arvore):
    #Primeiro o programa principal (termina com "fim"), depois as funcoes.
    global instrucoes, temporarios, rotulos, locais
    instrucoes, temporarios, rotulos, locais = [], 0, 0, []
    emitir("rotulo", "main")
    for no in arvore["filhos"]:
        if no["tipo"] != "DECL_FUNCAO":
            gerar_comando(no)
    emitir("fim")
    for no in arvore["filhos"]:
        if no["tipo"] == "DECL_FUNCAO":
            gerar_funcao(no)
    return instrucoes


def emitir(op, destino=None, arg1=None, arg2=None):
    instrucoes.append({"op": op, "destino": destino, "arg1": arg1, "arg2": arg2})


def novo_temporario():
    global temporarios
    temporarios = temporarios + 1
    locais.append(f"t{temporarios}")
    return f"t{temporarios}"


def novo_rotulo():
    global rotulos
    rotulos = rotulos + 1
    return f"L{rotulos}"


# -------------------------------- comandos --------------------------------

def gerar_comando(no):
    tipo = no["tipo"]

    if tipo == "DECL_VAR":                       # int x = 5;
        nome = no["valor"].split()[1]
        locais.append(nome)
        if no["filhos"]:
            emitir("=", nome, gerar_expressao(no["filhos"][0]))

    elif tipo == "ATRIBUICAO":                   # x = 5;
        emitir("=", no["valor"], gerar_expressao(no["filhos"][0]))

    elif tipo == "MOSTRAR":                      # mostrar(x);
        emitir("print", None, gerar_expressao(no["filhos"][0]))

    elif tipo == "RETORNA":                      # retorna x;   ou   retorna;
        valor = gerar_expressao(no["filhos"][0]) if no["filhos"] else None
        emitir("return", None, valor)

    elif tipo == "CHAMADA":                      # soma(1, 2);
        gerar_expressao(no)

    elif tipo == "SE":                           # caso_isso (c) { } se_nao_isso { }
        senao = novo_rotulo()
        emitir("ifFalse", None, gerar_expressao(no["filhos"][0]), senao)
        gerar_bloco(no["filhos"][1])
        if len(no["filhos"]) == 3:               # tem se_nao_isso
            fim = novo_rotulo()
            emitir("goto", None, fim)
            emitir("rotulo", senao)
            gerar_bloco(no["filhos"][2])
            emitir("rotulo", fim)
        else:
            emitir("rotulo", senao)

    elif tipo == "LOOP":                         # loop (c) { }
        inicio, fim = novo_rotulo(), novo_rotulo()
        emitir("rotulo", inicio)
        emitir("ifFalse", None, gerar_expressao(no["filhos"][0]), fim)
        gerar_bloco(no["filhos"][1])
        emitir("goto", None, inicio)
        emitir("rotulo", fim)


def gerar_bloco(bloco):
    for comando in bloco["filhos"]:
        gerar_comando(comando)


def gerar_funcao(no):
    #Vira um rotulo com o nome da funcao. A instrucao leva os parametros e a
    #lista de locais, que vai sendo preenchida enquanto o corpo e gerado.
    global locais
    parametros = [p["valor"].split()[1] for p in no["filhos"][:-1]]
    locais = []
    emitir("funcao", no["valor"].split()[1], parametros, locais)
    gerar_bloco(no["filhos"][-1])
    if instrucoes[-1]["op"] != "return":         # void sem retorna no final
        emitir("return")


# ------------------------------- expressoes -------------------------------

def gerar_expressao(no):
    #Devolve onde ficou o valor: o proprio numero/nome, ou um tN.
    tipo = no["tipo"]

    if tipo == "OP":                             # a + b   ->   t1 = a + b
        esquerda = gerar_expressao(no["filhos"][0])
        direita = gerar_expressao(no["filhos"][1])
        t = novo_temporario()
        emitir(no["valor"], t, esquerda, direita)
        return t

    if tipo == "NEG":                            # -x      ->   t1 = 0 - x
        valor = gerar_expressao(no["filhos"][0])
        t = novo_temporario()
        emitir("-", t, "0", valor)
        return t

    if tipo == "CHAMADA":                        # soma(a, b) -> param a / param b / t1 = call soma, 2
        argumentos = [gerar_expressao(a) for a in no["filhos"][0]["filhos"]]
        for posicao, argumento in enumerate(argumentos):   # primeiro calcula todos
            emitir("param", None, argumento, posicao)      # posicao: 0 = a0, 1 = a1...
        t = novo_temporario()
        emitir("call", t, no["valor"], len(argumentos))
        return t

    if tipo == "BOOLEANO":                       # sim -> 1, nao -> 0
        return "1" if no["valor"] == "sim" else "0"

    return no["valor"]                           # folha: x, 5, "oi"


# ------------------------------ rodar e mostrar ------------------------------

def formatar(i):
    #Monta o texto de uma instrucao (o rotulo fica sem recuo).
    op, destino, arg1, arg2 = i["op"], i["destino"], i["arg1"], i["arg2"]
    if op == "funcao":
        return f"{destino}:".ljust(20) + f"// parametros: {', '.join(arg1)}"
    if op == "rotulo":
        return f"{destino}:"
    if op == "=":
        return f"    {destino} = {arg1}"
    if op == "ifFalse":
        return f"    ifFalse {arg1} goto {arg2}"
    if op == "call":
        return f"    {destino} = call {arg1}, {arg2}"
    if op in ["goto", "param", "print", "return", "fim"]:
        return f"    {op} {arg1 or ''}".rstrip()
    return f"    {destino} = {arg1} {op} {arg2}"   # t1 = a + b


def ler_arvore(caminho):
    #Roda o lexico, o sintatico e o semantico. Devolve a arvore, ou None se tiver erro.
    print(f"---------- {caminho.name}")
    arvore, erros_lexicos, erro_sintatico = analisar(caminho.read_text(encoding="utf-8"))
    if erros_lexicos or erro_sintatico or analisar_semantica(arvore)[1]:
        print("programa com erro (veja 'uv run semantico')")
        return None
    return arvore


def main():
    # com um arquivo: so ele; sem nada: todos os exemplos
    arquivos = [Path(a) for a in sys.argv[1:]] or sorted(Path(__file__).parent.glob("examples/*.mini"))
    tudo_ok = True
    for caminho in arquivos:
        arvore = ler_arvore(caminho)
        if arvore is None:
            tudo_ok = False
        else:
            for instrucao in gerar_tac(arvore):
                print(formatar(instrucao))
        print()
    sys.exit(0 if tudo_ok else 1)


if __name__ == "__main__":
    main()
