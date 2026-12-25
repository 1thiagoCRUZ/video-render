#!/usr/bin/env python3
"""Escreve o visual.json de um job (o que aparece em cada cena) com o Gemini e confere com o motor.

  python motor/visual.py jobs/<job> --motor out/desenhar

Passo 1: a IA diz que pecas faltam na biblioteca (no maximo 6) e o gerar_peca.py cria cada uma.
Passo 2: a IA escolhe um plano pronto para cada cena (motor/planos.py posiciona tudo).
Se o visual.json ja existe, nada e gerado. --resposta arquivo.json testa sem chamar a API."""
import argparse, json, os, re, subprocess, sys, unicodedata
from gerar_peca import BIB, CORRECOES, RAIZ, catalogo, criar, gemini, ler
from planos import EXPRESSOES, PLANOS, lugares, monta, objetos

MAX_PECAS_NOVAS = 6
NAO_MARCAR = {"olhos", "ondas", "clarao", "cartao", "visto", "cheiro"}  # efeitos, nao coisas citadas

def extrai(texto):
    ini = min(i for i in (texto.find("["), texto.find("{")) if i >= 0)
    return json.loads(texto[ini:max(texto.rfind("]"), texto.rfind("}")) + 1])

def descricoes(pasta, nomes):
    return "\n".join(f"{n}: {json.loads(ler(os.path.join(BIB, pasta, n + '.json'))).get('descricao', '')}" for n in nomes)

def historia(cenas):
    return "\n".join(f"{c['n']}. ({c['dur']:.1f}s) {c['texto']}" for c in cenas)

def sem_acento(t):
    return unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()

def citados(cenas):
    """para cada fala, os objetos da biblioteca que ela cita"""
    chaves = {}
    for nome in objetos():
        chave = nome.split("_")[0]
        if chave not in NAO_MARCAR:
            chaves.setdefault(chave.rstrip("s"), "objetos/" + nome)
    return [[peca for chave, peca in chaves.items() if re.search(rf"\b{chave}(s|es)?\b", sem_acento(c["texto"]))] for c in cenas]

def prompt_pecas(cenas):
    existentes = "\n".join(f"{p['peca']}: {p['descricao']}" for p in catalogo() if not p["peca"].startswith("personagens/"))
    return (f"Uma animacao 2D vai ilustrar esta narracao:\n{historia(cenas)}\n\nPecas que ja existem:\n{existentes}\n\n"
            "Liste os objetos e lugares concretos que a narracao cita (o que o espectador espera ver) e que ainda nao existem, "
            f"os mais importantes primeiro, no maximo {MAX_PECAS_NOVAS}. Sem pessoas. Lista vazia se nao faltar nada. "
            'Responda so JSON: [{"tipo": "objeto" ou "cenario", "nome": "minusculas_sem_acento", "descricao": "como e o desenho"}]')

def prompt_visual(cenas, erro):
    marcadas = [linha + (f" [mostrar: {', '.join(p.split('/')[1] for p in c)}]" if c else "")
                for linha, c in zip(historia(cenas).split("\n"), citados(cenas))]
    texto = (f"Voce dirige uma animacao 2D vertical. Para cada uma das {len(cenas)} cenas escolha um plano pronto e o que entra nele.\n\n"
             f"GUIA\n{ler(os.path.join(BIB, 'DIRECAO.md'))}\n"
             "PLANOS\n" + "\n".join(f"{k}: {v}" for k, v in PLANOS.items()) +
             f"\n\nLUGARES\n{descricoes('cenarios', lugares())}\n\nOBJETOS\n{descricoes('objetos', objetos())}\n\n"
             f"EXPRESSOES: {', '.join(EXPRESSOES)}\n\nHISTORIA\n" + "\n".join(marcadas) +
             '\n\nResponda SOMENTE um JSON: {"protagonista": "homem" ou "mulher", "estilo": "noite" ou "dia", "cenas": ['
             '{"plano": "...", "lugar": "...", "objeto": "... ou vazio", "expressao": "...", "texto": "vazio ou ate 2 palavras"}]} '
             f"com exatamente {len(cenas)} cenas, na ordem.")
    if erro:
        texto += f"\n\nA tentativa anterior foi recusada: {erro}\nCorrija."
    return texto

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
    erro = None
    for tentativa in range(1 + CORRECOES):
        try:
            escolha = extrai(ler(resposta) if resposta else gemini(prompt_visual(cenas, erro)))
            visual = monta(escolha, cenas, motor, citados(cenas))
            with open(destino, "w", encoding="utf-8", newline="\n") as f:
                json.dump(visual, f, ensure_ascii=False, indent=1)
            r = subprocess.run([sys.executable, os.path.join(RAIZ, "motor", "montagem.py"), job, "--motor", motor, "--validar"],
                               capture_output=True, text=True, errors="replace", timeout=400)
            if r.returncode == 0:
                print(f"visual.json pronto: {len(visual)} cenas")
                return True
            erro = r.stderr.strip()[-600:]
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, OSError, subprocess.TimeoutExpired) as e:
            erro = f"{type(e).__name__}: {e}"
        if os.path.exists(destino):
            os.remove(destino)
        print(f"tentativa {tentativa + 1} recusada: {erro}")
    return False

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("job")
    ap.add_argument("--motor", required=True)
    ap.add_argument("--resposta")
    a = ap.parse_args()
    sys.exit(0 if gerar(os.path.abspath(a.job), os.path.abspath(a.motor), a.resposta) else 1)
