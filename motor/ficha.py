#!/usr/bin/env python3
"""python motor/ficha.py <motor desenhar> [saida.png] -> ficha da Bia: 2 vistas e 6 expressoes. Precisa de opencv."""
import os, subprocess, sys
import cv2, numpy as np
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
motor, saida = os.path.abspath(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else os.path.join(RAIZ, "out", "ficha_bia.png")
EXPR = ["neutro", "feliz", "bravo", "assustado", "triste", "desconfiado"]
tmp = os.path.join(RAIZ, "out", "ficha.ppm")

def peca(nome, expr="neutro", pose=None):
    subprocess.run([motor, "peca", os.path.join(RAIZ, "biblioteca"), nome, tmp, "dia", expr] + ([pose] if pose else []), check=True, capture_output=True)
    return cv2.imread(tmp)

def rotulo(im, texto):
    im = cv2.copyMakeBorder(im, 0, 34, 0, 0, cv2.BORDER_REPLICATE)
    cv2.putText(im, texto, (10, im.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, .7, (20, 16, 23), 2, cv2.LINE_AA)
    return im

linhas = []
corpos = [rotulo(peca("personagens/bia_rig_frente", pose="parado"), "frente"), rotulo(peca("personagens/bia_rig_34", pose="parado_34"), "tres quartos")]
linha = np.hstack([cv2.resize(c, (864, 864)) for c in corpos])
linhas.append(linha)
for nome, vista in (("personagens/bia_cabeca_frente", "frente"), ("personagens/bia_cabeca_34", "3/4")):
    linhas.append(np.hstack([rotulo(cv2.resize(peca(nome, e), (288, 288), interpolation=cv2.INTER_AREA), f"{e} ({vista})") for e in EXPR]))
os.remove(tmp)
cv2.imwrite(saida, np.vstack(linhas))
print(saida)
