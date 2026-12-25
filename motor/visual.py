#!/usr/bin/env python3
"""Escreve o visual.json de um job (o que aparece em cada cena) com o Gemini e confere com o motor.

  python motor/visual.py jobs/<job> --motor out/desenhar

Passo 1: a IA diz que pecas faltam na biblioteca (no maximo 6) e o gerar_peca.py cria cada uma.
Passo 2: a IA escreve as cenas. Se o motor recusar, recebe o erro e corrige (no maximo 2 vezes).
Se o visual.json ja existe, nada e gerado. --resposta arquivo.json testa sem chamar a API."""
import argparse, json, os, re, subprocess, sys
from gerar_peca import BIB, CORRECOES, PASTA, RAIZ, catalogo, criar, gemini, ler

EXPRESSOES = ["neutro", "feliz", "bravo", "assustado", "triste", "desconfiado"]
CAMERAS = ["aproxima", "afasta", "lado", "treme"]
MAX_PECAS_NOVAS = 6
MAX_CENARIO_SEGUIDO = 4

def extrai(texto):
    ini = min(i for i in (texto.find("["), texto.find("{")) if i >= 0)
    return json.loads(texto[ini:max(texto.rfind("]"), texto.rfind("}")) + 1])

def lista_de_pecas():
    return "\n".join(f"{p['peca']}: {p['descricao']}" for p in catalogo())

def poses():
    pasta = os.path.join(BIB, "poses")
    return "\n".join(f"{n[:-5]}: {json.loads(ler(os.path.join(pasta, n))).get('descricao', '')}" for n in sorted(os.listdir(pasta)))

def historia(cenas):
    return "\n".join(f"{c['n']}. ({c['dur']:.1f}s) {c['texto']}" for c in cenas)

def prompt_pecas(cenas):
    return (f"Uma animacao 2D vai ilustrar esta narracao:\n{historia(cenas)}\n\nPecas que ja existem:\n{lista_de_pecas()}\n\n"
            f"Liste SOMENTE os cenarios e objetos indispensaveis que faltam (no maximo {MAX_PECAS_NOVAS}; lista vazia se der para contar a historia). "
            'Responda so JSON: [{"tipo": "objeto" ou "cenario", "nome": "minusculas_sem_acento", "descricao": "como e o desenho"}]')

def prompt_visual(cenas, erro):
    texto = (
        f"Voce dirige uma animacao 2D vertical (576x1024). Para cada uma das {len(cenas)} cenas abaixo, escreva o que aparece.\n"
        "Regras: mostre a acao que a fala descreve (nao so ilustre); varie o enquadramento entre cenas vizinhas. "
        "PROTAGONISTA: se a historia fala de um homem use personagens/homem_rig_frente (de frente) ou personagens/homem_rig_34 (tres quartos para a direita; espelhar para a esquerda); "
        "se fala de uma mulher use personagens/bia_rig_frente ou personagens/bia_rig_34. Use o mesmo na historia toda. Pes perto de y=950, escala 1 (close: escala 1.8 a 2.2 e y 1300). "
        "COMPOSICAO: o protagonista aparece em pelo menos 2 de cada 3 cenas, agindo. Objeto nunca flutua: fica na mao dele (\"segura\"), no chao (y perto de 940), "
        "em cima de um movel ou pendurado onde faz sentido. O cenario muda conforme o lugar da acao; "
        f"no maximo {MAX_CENARIO_SEGUIDO} cenas seguidas com o mesmo. Historia de noite ou de suspense usa estilo \"noite\" e cenarios escuros. "
        "Use apenas pecas e poses das listas. Nao cubra o topo (y<200), onde vai a legenda.\n"
        f"Cada cena: {{\"estilo\": \"dia\" ou \"noite\", \"camera\": um de {CAMERAS}, \"itens\": [...], opcional \"foco\": [x, y, zoom], "
        "opcional \"impacto\": [\"TEXTO CURTO\", x, y], opcional \"cartao\": [\"TITULO\", \"valor\"]}. O primeiro item e o cenario.\n"
        f"Expressoes: {EXPRESSOES}\n\nPECAS\n{lista_de_pecas()}\n\nPOSES\n{poses()}\n\nFORMATO DOS ITENS\n{ler(os.path.join(BIB, 'FORMATO.md'))}\n"
        f"EXEMPLOS de outra historia\n{ler(os.path.join(BIB, 'exemplos', 'visual.json'))}\n"
        f"HISTORIA\n{historia(cenas)}\n\nResponda SOMENTE uma lista JSON com exatamente {len(cenas)} objetos de cena, na ordem.")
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

def composicao(visual):
    """o que deixa o video pobre; vale uma correcao, mas nao derruba o render"""
    falhas = []
    com = sum(any("_rig_" in it.get("peca", "") for it in v["itens"]) for v in visual)
    if com * 3 < len(visual) * 2:
        falhas.append(f"o protagonista so aparece em {com} de {len(visual)} cenas (minimo 2 de cada 3)")
    fundos = [v["itens"][0].get("peca") for v in visual]
    seguidas = 1
    for n in range(1, len(fundos)):
        seguidas = seguidas + 1 if fundos[n] == fundos[n - 1] else 1
        if seguidas == MAX_CENARIO_SEGUIDO + 1:
            falhas.append(f"cena {n + 1}: cenario {fundos[n]} repetido mais de {MAX_CENARIO_SEGUIDO} vezes seguidas")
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
