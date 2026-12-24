#!/usr/bin/env python3
"""Uso: python motor/palavras.py jobs/<job>
Le alignment.json (ElevenLabs /with-timestamps) e grava na pasta do job:
  palavras.json  -> cada palavra com inicio e fim em segundos
  legendas.srt   -> uma entrada por palavra
  cenas3s.json   -> cortes de 2 a 3 s, sempre no inicio de uma palavra"""
import json, sys, os

def palavras(al):
    al = al.get("alignment") or al.get("normalized_alignment") or al
    ch, a, b = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    out, ini = [], None
    for i, x in enumerate(ch + [" "]):
        if x.isspace():
            if ini is not None:
                out.append({"palavra": "".join(ch[ini:i]), "inicio": round(a[ini], 3), "fim": round(b[i - 1], 3)})
                ini = None
        elif ini is None:
            ini = i
    return out

def cenas(ws, minimo=2.0, maximo=3.0):
    """Programacao dinamica: cenas o mais perto de 2,5 s, preferindo cortar em pontuacao."""
    n, fim_total = len(ws), ws[-1]["fim"]
    tempo = [0.0] + [round((ws[i - 1]["fim"] + ws[i]["inicio"]) / 2, 3) for i in range(1, n)] + [fim_total]
    melhor, volta = [float("inf")] * (n + 1), [0] * (n + 1)
    melhor[0] = 0.0
    for j in range(1, n + 1):
        for i in range(j - 1, -1, -1):
            d = tempo[j] - tempo[i]
            if d > maximo + 2:
                break
            fora = max(0.0, minimo - d) + max(0.0, d - maximo)
            p = ws[j - 1]["palavra"][-1]
            bonus = 1.5 if p in ".?!" else 0.6 if p in ",;:" else -0.8 if len(ws[j - 1]["palavra"]) <= 3 and j < n else 0.0
            custo = melhor[i] + (d - 2.5) ** 2 + 40 * fora - bonus
            if custo < melhor[j]:
                melhor[j], volta[j] = custo, i
    cortes, j = [], n
    while j > 0:
        cortes.append((volta[j], j))
        j = volta[j]
    return [{"n": k + 1, "inicio": tempo[i], "fim": tempo[j], "dur": round(tempo[j] - tempo[i], 3),
             "texto": " ".join(w["palavra"] for w in ws[i:j])} for k, (i, j) in enumerate(reversed(cortes))]

def srt(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms % 3600000 // 60000:02d}:{ms % 60000 // 1000:02d},{ms % 1000:03d}"

if __name__ == "__main__":
    job = sys.argv[1]
    ler = lambda n: json.load(open(os.path.join(job, n), encoding="utf-8"))
    ws = palavras(ler("alignment.json"))
    cs = cenas(ws)
    def gravar(nome, obj):
        with open(os.path.join(job, nome), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
    gravar("palavras.json", ws)
    gravar("cenas3s.json", cs)
    with open(os.path.join(job, "legendas.srt"), "w", encoding="utf-8") as f:
        f.write("".join(f"{i}\n{srt(w['inicio'])} --> {srt(w['fim'])}\n{w['palavra']}\n\n" for i, w in enumerate(ws, 1)))
    d = [c["dur"] for c in cs]
    print(f"{len(ws)} palavras, {len(cs)} cenas, duracao das cenas {min(d):.2f} a {max(d):.2f} s")
