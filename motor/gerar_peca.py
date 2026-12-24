#!/usr/bin/env python3
"""Cria pecas novas da biblioteca com o Gemini e valida com o motor C++.

  python motor/gerar_peca.py --motor out/desenhar --pedidos jobs/<job>/pecas.json
  pecas.json: [{"tipo": "objeto", "nome": "geladeira", "descricao": "geladeira velha, porta amassada"}]
  "refazer": true no pedido desenha de novo uma peca que ja existe (se falhar, a antiga fica).

Precisa da variavel de ambiente GEMINI_API_KEY. Peca que ja existe e pulada (nao gasta cota).
Cada peca: 1 tentativa + 2 correcoes de erro do motor + 1 revisao em que a IA olha a imagem.
--resposta e --revisao (arquivos .json) testam sem chamar a API."""
import argparse, base64, json, os, re, struct, subprocess, sys, urllib.request, zlib

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIB = os.path.join(RAIZ, "biblioteca")
PASTA = {"personagem": "personagens", "objeto": "objetos", "cenario": "cenarios"}
EXEMPLO = {"personagem": "personagens/bia", "objeto": "objetos/casa_janela_acesa", "cenario": "cenarios/corredor_predio"}
CORRECOES = 2
# tamanho em unidades da tela (576x1024), ao lado da Bia, que tem 510 de altura
MEDIDAS = """REGRAS DE DESENHO
- Proporcao (a personagem tem 510 de altura e 185 de largura): objeto de mao 40 a 130; cadeira ou mesa 180 a 260 de altura;
  geladeira ou porta 520 a 580 de altura e 240 a 300 de largura; carro ou van 250 a 300 de altura e 450 a 500 de largura.
- Comece pela silhueta grande; cada detalhe fica DENTRO dela. Puxador, botao e enfeite nao passam da borda.
- Nada abaixo da base: o ponto mais baixo do objeto e o y da ancora.
- Poucos detalhes, grandes e reconheciveis. Amassado, arranhao ou ferrugem: tracos curtos e finos ou manchas sem contorno,
  em tom um pouco mais escuro que o corpo. Nunca formas fechadas pontudas, que parecem bichos."""

def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()

def prompt(p, erro):
    regras = {"personagem": "Pés em [0,0], desenhado para cima (y negativo), cerca de 460 de altura, cabeça grande, olhos, sobrancelhas e boca em itens separados com 'parte'.",
              "objeto": "Proporcional a um personagem de 460 de altura. 'ancora' no meio da base.",
              "cenario": "Cobre a tela inteira de 576x1024. O chão começa perto de y=786. Deixe o centro livre para o personagem."}[p["tipo"]]
    texto = (f"Você desenha peças para uma animação 2D chapada com contorno grosso. Crie o {p['tipo']} \"{p['nome']}\": {p['descricao']}\n"
             f"{regras}\n{'' if p['tipo'] == 'cenario' else MEDIDAS}\nO desenho é original: não copie personagem, marca ou obra existente.\nResponda SOMENTE o JSON.\n\n"
             f"FORMATO\n{ler(os.path.join(BIB, 'FORMATO.md'))}\nEXEMPLO\n{ler(os.path.join(BIB, EXEMPLO[p['tipo']] + '.json'))}")
    if erro:
        texto += f"\n\nA tentativa anterior foi recusada pelo motor: {erro}\nCorrija."
    return texto

def png(ppm):
    """converte a previa (PPM do motor) em PNG usando so a biblioteca padrao"""
    with open(ppm, "rb") as f:
        _, tam, _, dados = f.read().split(b"\n", 3)
    w, h = map(int, tam.split())
    linhas = b"".join(b"\x00" + dados[y * w * 3:(y + 1) * w * 3] for y in range(h))
    def bloco(tipo, c):
        return struct.pack(">I", len(c)) + tipo + c + struct.pack(">I", zlib.crc32(tipo + c))
    return b"\x89PNG\r\n\x1a\n" + bloco(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + bloco(b"IDAT", zlib.compress(linhas)) + bloco(b"IEND", b"")

def gemini(texto, imagem=None):
    chave = os.environ.get("GEMINI_API_KEY")
    if not chave:
        sys.exit("erro: defina GEMINI_API_KEY")
    modelo = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    partes = [{"text": texto}]
    if imagem:
        partes.append({"inlineData": {"mimeType": "image/png", "data": base64.b64encode(imagem).decode()}})
    corpo = {"contents": [{"parts": partes}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0.6, "maxOutputTokens": 65536}}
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

def extrai_objeto(bruto):
    return json.loads(bruto[bruto.index("{"):bruto.rindex("}") + 1])

def grava(destino, peca):
    with open(destino, "w", encoding="utf-8", newline="\n") as f:
        json.dump(peca, f, ensure_ascii=False, indent=1)

def desenha(motor, nome, previa):
    """(True, medidas) se o motor desenha a peca; (False, erro) se recusa"""
    r = subprocess.run([motor, "peca", BIB, nome, previa], capture_output=True, text=True, errors="replace", timeout=60)
    return r.returncode == 0, (r.stdout if r.returncode == 0 else r.stderr).strip()

def revisa(p, motor, nome, destino, previa, medidas, revisao):
    """a IA olha a imagem uma vez; a versao nova so vale se o motor aceitar, senao fica a anterior"""
    anterior = ler(destino)
    try:
        texto = (f"Esta imagem e a peca \"{p['nome']}\" ({p['descricao']}) desenhada a partir do JSON abaixo, ampliada para caber no quadro. "
                 f"Medidas reais: {medidas.split(nome)[-1].strip()}.\n{MEDIDAS}\n\nCritique com rigor: da para reconhecer o que e? algum detalhe "
                 "sai da silhueta, fica solto ou parece outra coisa? a proporcao esta certa? Se estiver bom, responda {\"ok\": true}. "
                 f"Se nao, responda SOMENTE o JSON completo da peca corrigida.\n\nJSON ATUAL\n{anterior}\nFORMATO\n{ler(os.path.join(BIB, 'FORMATO.md'))}")
        nova = extrai_objeto(ler(revisao) if revisao else gemini(texto, png(previa)))
        if "itens" not in nova:
            print("revisao: aprovada")
            return
        grava(destino, nova)
        ok, saida = desenha(motor, nome, previa)
        if ok:
            print("revisao: corrigida;", saida)
            return
        print("revisao recusada pelo motor, fica a anterior:", saida)
    except (ValueError, KeyError, IndexError, OSError, subprocess.TimeoutExpired) as e:
        print(f"revisao falhou, fica a anterior: {type(e).__name__}: {e}")
    with open(destino, "w", encoding="utf-8", newline="\n") as f:
        f.write(anterior)

def criar(p, motor, resposta, revisao=None):
    if p.get("tipo") not in PASTA or not re.fullmatch(r"[a-z0-9_]{2,40}", p.get("nome", "")):
        print("pedido invalido (tipo ou nome):", p)
        return False
    nome = f"{PASTA[p['tipo']]}/{p['nome']}"
    destino = os.path.join(BIB, nome + ".json")
    antiga = ler(destino) if os.path.exists(destino) else None
    if antiga is not None and p.get("refazer") is not True:
        print("ja existe:", nome)
        return True
    previa = os.path.join(RAIZ, "out", "previas", p["nome"] + ".ppm")
    os.makedirs(os.path.dirname(previa), exist_ok=True)
    erro = None
    for tentativa in range(1 + CORRECOES):
        try:
            grava(destino, extrai_objeto(ler(resposta) if resposta else gemini(prompt(p, erro))))
            ok, saida = desenha(motor, nome, previa)
            if ok:
                print(saida)
                if revisao or not resposta:
                    revisa(p, motor, nome, destino, previa, saida, revisao)
                return True
            erro = saida
        except (ValueError, KeyError, IndexError, OSError, subprocess.TimeoutExpired) as e:
            erro = f"{type(e).__name__}: {e}"
        if os.path.exists(destino):
            os.remove(destino)
        print(f"tentativa {tentativa + 1} de {nome} recusada: {erro}")
    if antiga is not None:
        with open(destino, "w", encoding="utf-8", newline="\n") as f:
            f.write(antiga)
    return False

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--motor", required=True)
    ap.add_argument("--pedidos", required=True)
    ap.add_argument("--resposta")
    ap.add_argument("--revisao")
    a = ap.parse_args()
    pedidos = json.loads(ler(a.pedidos))
    if not isinstance(pedidos, list) or len(pedidos) > 10:
        sys.exit("erro: pedidos deve ser uma lista com no maximo 10 itens")
    ok = [criar(p, os.path.abspath(a.motor), a.resposta, a.revisao) for p in pedidos]
    print(f"{sum(ok)} de {len(ok)} pecas prontas; catalogo com {len(catalogo())} pecas")
    sys.exit(0 if all(ok) else 1)
