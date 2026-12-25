"""Monta um visual.json inicial com os planos prontos: esqueleto.py <pasta do job> <escolhas.json>"""
import json, os, sys
raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4))
sys.path.insert(0, os.path.join(raiz, "motor"))
from planos import monta
from visual import citados

job, escolhas = sys.argv[1], sys.argv[2]
def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)
cenas = ler(os.path.join(job, "cenas3s.json"))
motor = os.path.join(raiz, "out", "desenhar.exe" if os.name == "nt" else "desenhar")
visual = monta(ler(escolhas), cenas, motor, citados(cenas))
with open(os.path.join(job, "visual.json"), "w", encoding="utf-8", newline="\n") as f:
    json.dump(visual, f, ensure_ascii=False, indent=1)
for c, v in zip(cenas, visual):
    print(c["n"], c["texto"][:50], "|", " ".join(i["peca"].split("/")[1] for i in v["itens"]))
