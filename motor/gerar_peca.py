#!/usr/bin/env python3
"""Cria pecas novas da biblioteca com o Gemini e valida com o motor C++.

  python motor/gerar_peca.py --motor out/desenhar --pedidos jobs/<job>/pecas.json
  pecas.json: [{"tipo": "objeto", "nome": "geladeira", "descricao": "geladeira velha, porta amassada"}]

Precisa da variavel de ambiente GEMINI_API_KEY. Peca que ja existe e pulada (nao gasta cota).
Cada peca tem no maximo 1 tentativa + 2 correcoes. --resposta arquivo.json testa sem chamar a API."""
import argparse, json, os, re, subprocess, sys, urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIB = os.path.join(RAIZ, "biblioteca")
PASTA = {"personagem": "personagens", "objeto": "objetos", "cenario": "cenarios"}
EXEMPLO = {"personagem": "personagens/bia", "objeto": "objetos/casa_janela_acesa", "cenario": "cenarios/corredor_predio"}
CORRECOES = 2

def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()

def prompt(p, erro):
    regras = {"personagem": "Pés em [0,0], desenhado para cima (y negativo), cerca de 460 de altura, cabeça grande, olhos, sobrancelhas e boca em itens separados com 'parte'.",
              "objeto": "Proporcional a um personagem de 460 de altura. 'ancora' no meio da base.",
              "cenario": "Cobre a tela inteira de 576x1024. O chão começa perto de y=786. Deixe o centro livre para o personagem."}[p["tipo"]]
    texto = (f"Você desenha peças para uma animação 2D chapada com contorno grosso. Crie o {p['tipo']} \"{p['nome']}\": {p['descricao']}\n"
             f"{regras}\nO desenho é original: não copie personagem, marca ou obra existente.\nResponda SOMENTE o JSON.\n\n"
             f"FORMATO\n{ler(os.path.join(BIB, 'FORMATO.md'))}\nEXEMPLO\n{ler(os.path.join(BIB, EXEMPLO[p['tipo']] + '.json'))}")
    if erro:
        texto += f"\n\nA tentativa anterior foi recusada pelo motor: {erro}\nCorrija."
    return texto

def gemini(texto):
    chave = os.environ.get("GEMINI_API_KEY")
    if not chave:
        sys.exit("erro: defina GEMINI_API_KEY")
    modelo = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    corpo = {"contents": [{"parts": [{"text": texto}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0.6, "maxOutputTokens": 65536}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
                                 data=json.dumps(corpo).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": chave})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)["candidates"][0]["content"]["parts"][0]["text"]

def catalogo():
    lista = []
    for pasta in PASTA.values():
        for arq in sorted(os.listdir(os.path.join(BIB, pasta))):
            if arq.endswith(".json"):
                d = json.loads(ler(os.path.join(BIB, pasta, arq)))
                lista.append({"peca": f"{pasta}/{arq[:-5]}", "descricao": d.get("descricao", "")})
    with open(os.path.join(BIB, "catalogo.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(lista, f, ensure_ascii=False, indent=1)
    return lista

def criar(p, motor, resposta):
    if p.get("tipo") not in PASTA or not re.fullmatch(r"[a-z0-9_]{2,40}", p.get("nome", "")):
        print("pedido invalido (tipo ou nome):", p)
        return False
    nome = f"{PASTA[p['tipo']]}/{p['nome']}"
    destino = os.path.join(BIB, nome + ".json")
    if os.path.exists(destino):
        print("ja existe:", nome)
        return True
    previa = os.path.join(RAIZ, "out", "previas", p["nome"] + ".ppm")
    os.makedirs(os.path.dirname(previa), exist_ok=True)
    erro = None
    for tentativa in range(1 + CORRECOES):
        try:
            bruto = ler(resposta) if resposta else gemini(prompt(p, erro))
            peca = json.loads(bruto[bruto.index("{"):bruto.rindex("}") + 1])
            with open(destino, "w", encoding="utf-8", newline="\n") as f:
                json.dump(peca, f, ensure_ascii=False, indent=1)
            r = subprocess.run([motor, "peca", BIB, nome, previa], capture_output=True, text=True, errors="replace", timeout=60)
            if r.returncode == 0:
                print(r.stdout.strip())
                return True
            erro = r.stderr.strip()
        except (ValueError, KeyError, IndexError, OSError, subprocess.TimeoutExpired) as e:
            erro = f"{type(e).__name__}: {e}"
        if os.path.exists(destino):
            os.remove(destino)
        print(f"tentativa {tentativa + 1} de {nome} recusada: {erro}")
    return False

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--motor", required=True)
    ap.add_argument("--pedidos", required=True)
    ap.add_argument("--resposta")
    a = ap.parse_args()
    pedidos = json.loads(ler(a.pedidos))
    if not isinstance(pedidos, list) or len(pedidos) > 10:
        sys.exit("erro: pedidos deve ser uma lista com no maximo 10 itens")
    ok = [criar(p, os.path.abspath(a.motor), a.resposta) for p in pedidos]
    print(f"{sum(ok)} de {len(ok)} pecas prontas; catalogo com {len(catalogo())} pecas")
    sys.exit(0 if all(ok) else 1)
