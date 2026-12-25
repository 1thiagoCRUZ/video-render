#!/usr/bin/env python3
"""Escreve o visual.json de um job (o que aparece em cada cena) com o Gemini e confere com o motor.

  python motor/visual.py jobs/<job> --motor out/desenhar

Passo 1: a IA diz que pecas faltam na biblioteca (no maximo 6) e o gerar_peca.py cria cada uma.
Passo 2: a IA escreve as cenas. Se o motor recusar, recebe o erro e corrige (no maximo 2 vezes).
Se o visual.json ja existe, nada e gerado. --resposta arquivo.json testa sem chamar a API."""
import argparse, json, os, re, subprocess, sys, unicodedata
from gerar_peca import BIB, CORRECOES, PASTA, RAIZ, catalogo, criar, gemini, ler

EXPRESSOES = ["neutro", "feliz", "bravo", "assustado", "triste", "desconfiado"]
CAMERAS = ["aproxima", "afasta", "lado", "treme"]
MAX_PECAS_NOVAS = 6

def extrai(texto):
    ini = min(i for i in (texto.find("["), texto.find("{")) if i >= 0)
    return json.loads(texto[ini:max(texto.rfind("]"), texto.rfind("}")) + 1])

def lista_de_pecas():
    """sem as partes internas (cabeca, tronco, desenhos parados): a IA usava uma no lugar do personagem"""
    def serve(nome):
        return nome != "objetos/cartao_contador" and (not nome.startswith("personagens/") or "_rig_" in nome or nome == "personagens/vigia")
    return "\n".join(f"{p['peca']}: {p['descricao']}" for p in catalogo() if serve(p["peca"]))

def poses():
    pasta = os.path.join(BIB, "poses")
    return "\n".join(f"{n[:-5]}: {json.loads(ler(os.path.join(pasta, n))).get('descricao', '')}" for n in sorted(os.listdir(pasta)))

def historia(cenas):
    return "\n".join(f"{c['n']}. ({c['dur']:.1f}s) {c['texto']}" for c in cenas)

NAO_MARCAR = {"olhos", "ondas", "clarao", "cartao", "visto", "cheiro"}  # efeitos, nao coisas citadas

def sem_acento(t):
    return unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()

def historia_marcada(cenas):
    """marca em cada fala os objetos da biblioteca que ela cita, para eles aparecerem"""
    chaves = {}
    for p in catalogo():
        pasta, nome = p["peca"].split("/", 1)
        chave = nome.split("_")[0]
        if pasta == "objetos" and chave not in NAO_MARCAR:
            chaves.setdefault(chave.rstrip("s"), p["peca"])
    linhas = []
    for c, linha in zip(cenas, historia(cenas).split("\n")):
        texto = sem_acento(c["texto"])
        citadas = [peca for chave, peca in chaves.items() if re.search(rf"\b{chave}(s|es)?\b", texto)]
        linhas.append(linha + (f" [mostrar: {', '.join(citadas)}]" if citadas else ""))
    return "\n".join(linhas)

def prompt_pecas(cenas):
    return (f"Uma animacao 2D vai ilustrar esta narracao:\n{historia(cenas)}\n\nPecas que ja existem:\n{lista_de_pecas()}\n\n"
            f"Liste os objetos e lugares concretos que a narracao cita (o que o espectador espera ver) e que ainda nao existem, "
            f"os mais importantes primeiro, no maximo {MAX_PECAS_NOVAS}. Sem pessoas. Lista vazia se nao faltar nada. "
            'Responda so JSON: [{"tipo": "objeto" ou "cenario", "nome": "minusculas_sem_acento", "descricao": "como e o desenho"}]')

def prompt_visual(cenas, erro):
    texto = (
        f"Voce dirige uma animacao 2D vertical (576x1024). Para cada uma das {len(cenas)} cenas abaixo, escreva o que aparece.\n"
        "Use apenas pecas e poses das listas. Siga o guia.\n"
        f"GUIA\n{ler(os.path.join(BIB, 'DIRECAO.md'))}\n"
        f"Cada cena: {{\"estilo\": \"dia\" ou \"noite\", \"camera\": um de {CAMERAS}, \"itens\": [...], opcional \"foco\": [x, y, zoom], "
        "opcional \"impacto\": [\"TEXTO CURTO\", x, y], opcional \"cartao\": [\"TITULO\", \"valor\"]}. O primeiro item e o cenario.\n"
        f"Expressoes: {EXPRESSOES}\n\nPECAS\n{lista_de_pecas()}\n\nPOSES\n{poses()}\n\n"
        f"EXEMPLO de outra historia (imite o formato, nao o conteudo)\n{ler(os.path.join(BIB, 'exemplos', 'visual.json'))}\n"
        f"HISTORIA\n{historia_marcada(cenas)}\n\nResponda SOMENTE uma lista JSON com exatamente {len(cenas)} objetos de cena, na ordem.")
    if erro:
        texto += f"\n\nA tentativa anterior foi recusada: {erro}\nCorrija."
    return texto

def confere(visual, cenas):
    """o que o motor so acusaria no meio do video"""
    if not isinstance(visual, list) or len(visual) != len(cenas):
        raise ValueError(f"esperava uma lista com {len(cenas)} cenas")
    def existe(nome):
        return re.fullmatch(r"[a-z0-9_/]+", nome) and os.path.isfile(os.path.join(BIB, nome + ".json"))
    falhas = []
    for n, v in enumerate(visual, 1):
        def erro(m):
            falhas.append(f"cena {n}: {m}")
        if v.get("estilo") not in ("dia", "noite") or v.get("camera") not in CAMERAS:
            erro("estilo ou camera invalidos")
        if not isinstance(v.get("itens"), list) or not 1 <= len(v["itens"]) <= 60:
            erro("itens: de 1 a 60")
            continue
        for it in v["itens"]:
            for chave in ("peca", "segura"):
                if chave in it and "{expressao}" not in it[chave] and not existe(it[chave]):
                    erro(f"peca inexistente: {it[chave]}")
            if it.get("expressao", "neutro") not in EXPRESSOES:
                erro(f"expressao inexistente: {it['expressao']}")
            ps = it.get("pose", [])
            for p in [{"nome": ps}] if isinstance(ps, str) else ps:
                if not existe("poses/" + p["nome"]):
                    erro(f"pose inexistente: {p['nome']}")
    if falhas:  # todos de uma vez: sao poucas correcoes
        raise ValueError("; ".join(falhas[:20]))

def eh_boneco(item):
    return "_rig_" in item.get("peca", "")

def espelha_cena(v):
    """a mesma cena vista do outro lado: descansa o olho quando o cenario se repete, sem gastar outra chamada"""
    if not all("peca" in it for it in v["itens"]):
        return
    for it in v["itens"]:
        ancora = json.loads(ler(os.path.join(BIB, it["peca"].replace("{expressao}", "neutro") + ".json"))).get("ancora", [0, 0])
        x, y = it.get("em", ancora)
        it["em"] = [576 - x, y]
        it["espelhar"] = not it.get("espelhar", False)
        if "vai" in it:
            it["vai"] = [-it["vai"][0], it["vai"][1]]
        for m in it.get("mov", []):
            for chave in ("x", "gira"):
                if chave in m:
                    m[chave] = -m[chave]
    for chave, i in (("foco", 0), ("impacto", 1)):
        if chave in v:
            v[chave][i] = 576 - v[chave][i]

def ajustar(visual):
    """conserta o que a IA erra muito: close demais, sorriso no suspense e o mesmo quadro repetido"""
    closes, ultimo_close, seguidas, fundo = 0, False, 0, None
    for n, v in enumerate(visual):
        close = False
        for it in filter(eh_boneco, v["itens"]):
            if v["estilo"] == "noite" and it.get("expressao") == "feliz":
                it["expressao"] = "neutro"
            escala = it.get("escala", 1)
            if not isinstance(escala, (int, float)) or escala <= 1.3:
                continue
            if len(v["itens"]) == 2 and not ultimo_close and closes < max(1, len(visual) // 6):
                close = True
                closes += 1
            else:
                x = it.get("em", [288, 950])[0]
                it["escala"] = 1
                it["em"] = [(170, 400)[n % 2] if 230 < x < 346 else min(max(x, 130), 446), 950]
                v.pop("foco", None)
        ultimo_close = close
        if "foco" in v:
            v["foco"][2] = min(v["foco"][2], 1.4)
        atual = v["itens"][0].get("peca")
        seguidas = seguidas + 1 if atual == fundo else 0
        fundo = atual
        if seguidas // 2 % 2:
            espelha_cena(v)
    return visual

def composicao(visual):
    """o que deixa o video pobre; vale uma correcao, mas nao derruba o render"""
    falhas = []
    com = sum(any("_rig_" in it.get("peca", "") for it in v["itens"]) for v in visual)
    if com * 3 < len(visual) * 2:
        falhas.append(f"o protagonista so aparece em {com} de {len(visual)} cenas (minimo 2 de cada 3)")
    return "; ".join(falhas[:10])

def gerar(job, motor, resposta=None):
    destino = os.path.join(job, "visual.json")
    if os.path.exists(destino):
        print("visual.json ja existe")
        return True
    cenas = json.loads(ler(os.path.join(job, "cenas3s.json")))
    if not resposta:
        try:
            for p in extrai(gemini(prompt_pecas(cenas)))[:MAX_PECAS_NOVAS]:
                p.pop("refazer", None)  # so uma pessoa pode mandar redesenhar
                criar(p, motor, None)
        except (ValueError, KeyError, IndexError, OSError) as e:
            print("sem pecas novas:", e)
    erro = reserva = None
    for tentativa in range(1 + CORRECOES):
        try:
            visual = extrai(ler(resposta) if resposta else gemini(prompt_visual(cenas, erro)))
            if isinstance(visual, list):  # os exemplos vem como {"fala","dur","cena"}; a IA pode imitar
                visual = [v.get("cena", v) for v in visual]
            confere(visual, cenas)
            ajustar(visual)
            with open(destino, "w", encoding="utf-8", newline="\n") as f:
                json.dump(visual, f, ensure_ascii=False, indent=1)
            r = subprocess.run([sys.executable, os.path.join(RAIZ, "motor", "montagem.py"), job, "--motor", motor, "--validar"],
                               capture_output=True, text=True, errors="replace", timeout=400)
            if r.returncode == 0:
                erro = composicao(visual)
                if not erro:
                    print(f"visual.json pronto: {len(visual)} cenas")
                    return True
                reserva = visual
            else:
                erro = r.stderr.strip()[-600:]
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, subprocess.TimeoutExpired) as e:
            erro = f"{type(e).__name__}: {e}"
        if os.path.exists(destino):
            os.remove(destino)
        print(f"tentativa {tentativa + 1} recusada: {erro}")
    if reserva:  # o motor aceita; melhor que voltar ao render antigo
        with open(destino, "w", encoding="utf-8", newline="\n") as f:
            json.dump(reserva, f, ensure_ascii=False, indent=1)
        print(f"visual.json pronto com ressalvas de composicao: {len(reserva)} cenas")
        return True
    return False

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("job")
    ap.add_argument("--motor", required=True)
    ap.add_argument("--resposta")
    a = ap.parse_args()
    sys.exit(0 if gerar(os.path.abspath(a.job), os.path.abspath(a.motor), a.resposta) else 1)
