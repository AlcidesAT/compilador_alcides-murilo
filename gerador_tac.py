#Gerador de Codigo Intermediario (TAC)

#TAC = codigo de tres enderecos: cada linha faz UMA operacao so.
#    x = (a + b) * c;     vira     t1 = a + b
#                                  t2 = t1 * c
#                                  x = t2

#Cada instrucao e uma linha de texto, igual aparece na tela, e o gerador de
#assembly le essas mesmas linhas. A arvore e percorrida em POS-ORDEM (primeiro
#os filhos, depois o no) e cada conta vai para um temporario novo: t1, t2...

import sys
from pathlib import Path
from analisador_sintatico import analisar
from analisador_semantico import analisar_semantica

instrucoes = []   # as linhas do TAC
temporarios = 0   # ultimo tN criado
rotulos = 0       # ultimo LN criado


def gerar_tac(arvore):
    #Primeiro o main (termina com "fim"), depois as funcoes.
    global instrucoes, temporarios, rotulos
    instrucoes, temporarios, rotulos = [], 0, 0
    emitir("funcao main")
    for no in arvore["filhos"]:
        if no["tipo"] != "DECL_FUNCAO":
            gerar_comando(no)
    emitir("fim")
    for no in arvore["filhos"]:
        if no["tipo"] == "DECL_FUNCAO":
            gerar_funcao(no)
    return instrucoes


def emitir(linha):
    #Rotulo (L1:) e funcao ficam na margem; o resto ganha 4 espacos na frente.
    if not linha.endswith(":") and not linha.startswith("funcao "):
        linha = "    " + linha
    instrucoes.append(linha)


def nova_conta(conta):
    #Guarda a conta num temporario novo e devolve o nome dele:  t1 = a + b
    global temporarios
    temporarios = temporarios + 1
    emitir(f"t{temporarios} = {conta}")
    return f"t{temporarios}"


def novo_rotulo():
    global rotulos
    rotulos = rotulos + 1
    return f"L{rotulos}"


# -------------------------------- comandos --------------------------------

def gerar_comando(no):
    tipo = no["tipo"]

    if tipo in ["DECL_VAR", "ATRIBUICAO"] and no["filhos"]:   # int x = 5;  ou  x = 5;
        nome = no["valor"].split()[-1]                          # "int x" ou "x" -> x
        emitir(f"{nome} = {gerar_expressao(no['filhos'][0])}")

    elif tipo == "MOSTRAR":                      # mostrar(x);
        emitir(f"print {gerar_expressao(no['filhos'][0])}")

    elif tipo == "RETORNA":                      # retorna x;   (retorna; vira return 0)
        valor = gerar_expressao(no["filhos"][0]) if no["filhos"] else "0"
        emitir(f"return {valor}")

    elif tipo == "CHAMADA":                      # soma(1, 2);
        gerar_expressao(no)

    elif tipo == "SE":                           # caso_isso (c) { } se_nao_isso { }
        senao = novo_rotulo()
        emitir(f"ifFalse {gerar_expressao(no['filhos'][0])} goto {senao}")
        gerar_bloco(no["filhos"][1])
        if len(no["filhos"]) == 3:               # tem se_nao_isso
            fim = novo_rotulo()
            emitir(f"goto {fim}")
            emitir(f"{senao}:")
            gerar_bloco(no["filhos"][2])
            emitir(f"{fim}:")
        else:
            emitir(f"{senao}:")

    elif tipo == "LOOP":                         # loop (c) { }
        inicio, fim = novo_rotulo(), novo_rotulo()
        emitir(f"{inicio}:")
        emitir(f"ifFalse {gerar_expressao(no['filhos'][0])} goto {fim}")
        gerar_bloco(no["filhos"][1])
        emitir(f"goto {inicio}")
        emitir(f"{fim}:")


def gerar_bloco(bloco):
    for comando in bloco["filhos"]:
        gerar_comando(comando)


def gerar_funcao(no):
    #int soma(int a, int b) { ... }  ->  funcao soma a b   (o ultimo filho e o corpo)
    parametros = [p["valor"].split()[1] for p in no["filhos"][:-1]]
    emitir(" ".join(["funcao", no["valor"].split()[1]] + parametros))
    gerar_bloco(no["filhos"][-1])
    if instrucoes[-1].split()[0] != "return":    # void sem retorna no final
        emitir("return 0")


# ------------------------------- expressoes -------------------------------

def gerar_expressao(no):
    #Devolve onde ficou o valor: o proprio numero/nome, ou um tN.
    tipo = no["tipo"]

    if tipo == "OP":                             # a + b   ->   t1 = a + b
        esquerda = gerar_expressao(no["filhos"][0])
        direita = gerar_expressao(no["filhos"][1])
        return nova_conta(f"{esquerda} {no['valor']} {direita}")

    if tipo == "NEG":                            # -x      ->   t1 = 0 - x
        return nova_conta(f"0 - {gerar_expressao(no['filhos'][0])}")

    if tipo == "CHAMADA":                        # soma(a, b) -> param a / param b / t1 = call soma, 2
        argumentos = [gerar_expressao(a) for a in no["filhos"][0]["filhos"]]   # primeiro calcula todos
        for argumento in argumentos:
            emitir(f"param {argumento}")
        return nova_conta(f"call {no['valor']}, {len(argumentos)}")

    if tipo == "BOOLEANO":                       # sim -> 1, nao -> 0
        return "1" if no["valor"] == "sim" else "0"

    return no["valor"]                           # folha: x, 5, "oi"


# ------------------------------ rodar e mostrar ------------------------------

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
            print("\n".join(gerar_tac(arvore)))
        print()
    sys.exit(0 if tudo_ok else 1)


if __name__ == "__main__":
    main()
