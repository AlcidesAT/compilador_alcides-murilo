#Gerador de Codigo Intermediario (TAC)
#TAC: cada linha faz UMA operacao.   x = (a + b) * c;  ->  t1 = a + b / t2 = t1 * c / x = t2
#A arvore e percorrida em pos-ordem (filhos antes do no); cada conta ganha um temporario novo.

import sys
from pathlib import Path
from analisador_sintatico import analisar
from analisador_semantico import analisar_semantica

instrucoes = []   # linhas do TAC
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
    #Adiciona uma linha. Rotulos e funcoes ficam na margem; o resto e recuado.
    if not linha.endswith(":") and not linha.startswith("funcao "):
        linha = "    " + linha
    instrucoes.append(linha)


def nova_conta(conta):
    #"a + b"  ->  escreve "t1 = a + b" e devolve "t1"
    global temporarios
    temporarios = temporarios + 1
    emitir(f"t{temporarios} = {conta}")
    return f"t{temporarios}"


def novo_rotulo():
    #L1, L2... (pontos para onde o codigo pode pular)
    global rotulos
    rotulos = rotulos + 1
    return f"L{rotulos}"


# ------------------- comandos (nao tem valor, so escrevem linhas) -------------------

def gerar_comando(no):
    tipo = no["tipo"]

    if tipo in ["DECL_VAR", "ATRIBUICAO"] and no["filhos"]:   # int x = 5;  ->  x = 5
        nome = no["valor"].split()[-1]                          # "int x" -> x
        emitir(f"{nome} = {gerar_expressao(no['filhos'][0])}")

    elif tipo == "MOSTRAR":                      # mostrar(x);  ->  print x
        emitir(f"print {gerar_expressao(no['filhos'][0])}")

    elif tipo == "RETORNA":                      # retorna x;  ->  return x   (sem valor: return 0)
        valor = gerar_expressao(no["filhos"][0]) if no["filhos"] else "0"
        emitir(f"return {valor}")

    elif tipo == "CHAMADA":                      # soma(1, 2);   (resultado descartado)
        gerar_expressao(no)

    elif tipo == "SE":                           # ifFalse c goto L1 / A / goto L2 / L1: / B / L2:
        senao = novo_rotulo()
        emitir(f"ifFalse {gerar_condicao(no['filhos'][0])} goto {senao}")
        gerar_bloco(no["filhos"][1])
        if len(no["filhos"]) == 3:               # com se_nao_isso
            fim = novo_rotulo()
            emitir(f"goto {fim}")
            emitir(f"{senao}:")
            gerar_bloco(no["filhos"][2])
            emitir(f"{fim}:")
        else:
            emitir(f"{senao}:")

    elif tipo == "LOOP":                         # L1: / ifFalse c goto L2 / A / goto L1 / L2:
        inicio, fim = novo_rotulo(), novo_rotulo()
        emitir(f"{inicio}:")
        emitir(f"ifFalse {gerar_condicao(no['filhos'][0])} goto {fim}")
        gerar_bloco(no["filhos"][1])
        emitir(f"goto {inicio}")
        emitir(f"{fim}:")


def gerar_bloco(bloco):
    #{ ... }: gera cada comando de dentro
    for comando in bloco["filhos"]:
        gerar_comando(comando)


def gerar_funcao(no):
    #int soma(int a, int b) { ... }  ->  funcao soma a b   (o ultimo filho e o corpo)
    parametros = [p["valor"].split()[1] for p in no["filhos"][:-1]]   # "int a" -> a
    emitir(" ".join(["funcao", no["valor"].split()[1]] + parametros))
    gerar_bloco(no["filhos"][-1])
    if instrucoes[-1].split()[0] != "return":    # void sem retorna: return 0 para voltar
        emitir("return 0")


# ------------------- expressoes (devolvem onde ficou o valor) -------------------

def gerar_expressao(no):
    tipo = no["tipo"]

    if tipo == "OP":                             # a + b  ->  t1 = a + b
        esquerda = gerar_expressao(no["filhos"][0])
        direita = gerar_expressao(no["filhos"][1])
        return nova_conta(f"{esquerda} {no['valor']} {direita}")

    if tipo == "NEG":                            # -x  ->  t1 = 0 - x
        return nova_conta(f"0 - {gerar_expressao(no['filhos'][0])}")

    if tipo == "CHAMADA":                        # soma(a, b)  ->  param a / param b / t1 = call soma, 2
        argumentos = [gerar_expressao(a) for a in no["filhos"][0]["filhos"]]   # calcula todos antes
        for argumento in argumentos:
            emitir(f"param {argumento}")
        return nova_conta(f"call {no['valor']}, {len(argumentos)}")

    if tipo == "BOOLEANO":                       # sim -> 1, nao -> 0
        return "1" if no["valor"] == "sim" else "0"

    return no["valor"]                           # x, 5, "oi"


def gerar_condicao(no):
    #Condicao sempre vira comparacao (no assembly e um desvio so: bge):  a < b  /  ativo -> ativo != 0
    if no["valor"] in ["<", ">", "<=", ">=", "==", "!="]:
        return f"{gerar_expressao(no['filhos'][0])} {no['valor']} {gerar_expressao(no['filhos'][1])}"
    return f"{gerar_expressao(no)} != 0"


# ------------------- rodar e mostrar -------------------

def ler_arvore(caminho):
    #Roda lexico, sintatico e semantico. Devolve a arvore, ou None se tiver erro.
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
    sys.exit(0 if tudo_ok else 1)                # 0 = sem erro, 1 = algum erro


if __name__ == "__main__":
    main()
