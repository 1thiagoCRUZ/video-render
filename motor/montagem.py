#!/usr/bin/env python3
"""Monta o video de um job no tempo do audio.

  python motor/montagem.py jobs/<job> --motor out/desenhar [--largura 540] [--saida out/rascunho.mp4]

Le do job: cenas3s.json e palavras.json (motor/palavras.py), visual.json (o que aparece em cada cena) e audio.mp3.
Movimentos: curva "Pico" (3 s), um termo por movimento, sobrepostos, para nunca parar."""
import argparse, json, os, subprocess, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUR = 3.0     # duracao da curva Pico
PASSO = 1.5   # um termo novo a cada meio percurso: sempre ha um movimento em andamento
FPS = 30

def camera(tipo, dur, n):
    """termos de camera da cena; comeca ja no meio de um movimento (ini negativo) para o corte nao parar"""
    lado = 1 if n % 2 else -1
    base, zoom = {"aproxima": (1.08, .07), "afasta": (1.24, -.06), "lado": (1.16, .012), "treme": (1.12, .03)}[tipo]
    termos, i, ini = [], 0, -1.15
    while ini < dur - .4:
        k = {"ini": round(ini, 3), "dur": DUR, "zoom": zoom}
        if tipo == "lado":
            k["x"] = (44 if i % 2 == 0 else -30) * lado
        else:
            k["x"], k["y"] = (14 if i % 2 == 0 else -14) * lado, -10 if tipo == "aproxima" else 8
        termos.append(k)
        ini += PASSO
        i += 1
    if tipo == "treme":
        for j in range(int(dur / .5)):
            termos.append({"ini": round(.2 + j * .5, 3), "dur": .22, "x": 9 if j % 2 == 0 else -9})
            termos.append({"ini": round(.42 + j * .5, 3), "dur": .22, "x": -9 if j % 2 == 0 else 9})
    return base, termos

def item(v, dur, ordem):
    """item do visual.json -> item do motor. "vai": deslocamento total; "cresce": fator de escala"""
    it = {k: x for k, x in v.items() if k not in ("vai", "cresce", "quando")}
    if "vai" in v or "cresce" in v:
        # fora de fase com a camera: o pico do ator cai entre dois picos da camera
        ini = v.get("quando", -0.45 + 0.2 * (ordem % 3))
        mov = {"ini": ini, "dur": DUR}
        if "vai" in v:
            mov["x"], mov["y"] = v["vai"]
        if "cresce" in v:
            mov["escala"] = v["cresce"]
        it["mov"] = [mov]
    return it

def tempo_ass(s):
    c = int(round(s * 100))
    return f"{c // 360000}:{c // 6000 % 60:02d}:{c // 100 % 60:02d}.{c % 100:02d}"

def legendas(palavras, cenas, visual, fonte="Impact"):
    cab = """[Script Info]
ScriptType: v4.00+
PlayResX: 576
PlayResY: 1024
WrapStyle: 0

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: C,Impact,56,&H00FFFFFF,&H00FFFFFF,&H00091017,&H80000000,0,0,0,0,100,100,0,0,1,4,3,5,0,0,0,1
Style: H,Bahnschrift,19,&H003AD2FB,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: N,Impact,40,&H003C4BF9,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: I,Impact,84,&H003C4BF9,&H00FFFFFF,&H00091017,&H80000000,0,0,0,0,100,100,0,0,1,5,3,5,0,0,0,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    if fonte == "Bebas Neue":  # e bem mais estreita e baixa que a Impact
        cab = cab.replace("Impact,56,", "Impact,92,").replace("Impact,84,", "Impact,132,")
    cab = cab.replace("Impact,", fonte + ",")
    limpo = lambda s: str(s).replace("{", "").replace("}", "").replace("\\", "")
    linhas = []
    def fala(ini, fim, estilo, texto):
        linhas.append(f"Dialogue: 0,{tempo_ass(ini)},{tempo_ass(fim)},{estilo},,0,0,0,,{texto}")
    grupos, atual = [], []
    for p in palavras:  # blocos de ate 3 palavras / 18 letras, quebrando na pontuacao
        if atual and (len(atual) == 3 or len(" ".join(x["palavra"] for x in atual + [p])) > 18):
            grupos.append(atual)
            atual = []
        atual.append(p)
        if p["palavra"][-1] in ".,?!":
            grupos.append(atual)
            atual = []
    if atual:
        grupos.append(atual)
    for i, g in enumerate(grupos):
        fim = grupos[i + 1][0]["inicio"] if i + 1 < len(grupos) else cenas[-1]["fim"]
        for j, p in enumerate(g):  # a palavra falada fica amarela
            ate = g[j + 1]["inicio"] if j + 1 < len(g) else fim
            texto = " ".join(("{\\c&H003AD2FB&}" if x is p else "{\\c&H00FFFFFF&}") + limpo(x["palavra"]).upper() for x in g)
            fala(p["inicio"], ate, "C", "{\\pos(288,119)}" + texto)
    for c, v in zip(cenas, visual):
        if "cartao" in v:
            titulo, numero = map(limpo, v["cartao"])
            fala(c["inicio"], c["fim"], "H", "{\\pos(455,882)}" + titulo)
            fala(c["inicio"], c["fim"], "N", "{\\pos(455,919)}" + numero)
        if "impacto" in v:
            texto, x, y = v["impacto"]
            texto = limpo(texto)
            fala(c["inicio"] + .25, c["fim"], "I", "{\\pos(%d,%d)\\fscx60\\fscy60\\t(0,180,\\fscx100\\fscy100)}" % (x, y) + texto)
    return cab + "\n".join(linhas) + "\n"

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("job")
    ap.add_argument("--motor", required=True)
    ap.add_argument("--largura", type=int, default=540)
    ap.add_argument("--saida")
    ap.add_argument("--fonte", default="Impact", help="fonte das legendas (no Linux, uma instalada)")
    ap.add_argument("--validar", action="store_true", help="so confere se o motor desenha todas as cenas")
    a = ap.parse_args()
    job = os.path.abspath(a.job)
    def ler(n):
        with open(os.path.join(job, n), encoding="utf-8") as f:
            return json.load(f)
    cenas, palavras, visual = ler("cenas3s.json"), ler("palavras.json"), ler("visual.json")
    if len(cenas) != len(visual):
        sys.exit(f"erro: {len(cenas)} cenas no audio e {len(visual)} no visual.json")
    largura, altura = a.largura, a.largura * 16 // 9
    saida = os.path.abspath(a.saida or os.path.join(RAIZ, "out", "rascunho.mp4"))
    tmp = os.path.join(RAIZ, "out", "montagem")
    os.makedirs(tmp, exist_ok=True)
    montagem = {"largura": largura, "altura": altura, "fps": FPS, "cenas": []}
    for n, (c, v) in enumerate(zip(cenas, visual), 1):
        dur = c["fim"] - c["inicio"]
        zoom, cam = camera(v["camera"], dur, n)
        enquadra = {}
        if "foco" in v:  # enquadramento: aproxima num ponto [x, y, zoom] da cena
            fx, fy, z = v["foco"]
            enquadra = {"x": round(z * (288 - fx), 1), "y": round(z * (512 - fy), 1)}
            zoom += z - 1
        sobre = [{"peca": "objetos/cartao_contador"}] if "cartao" in v else []
        montagem["cenas"].append({"inicio": c["inicio"], "fim": c["fim"], "estilo": v["estilo"], "zoom": zoom, "camera": cam, **enquadra,
                                  "itens": [item(x, dur, i) for i, x in enumerate(v["itens"])], "sobre": {"itens": sobre}})
    with open(os.path.join(tmp, "montagem.json"), "w", encoding="utf-8") as f:
        json.dump(montagem, f, ensure_ascii=False)
    with open(os.path.join(tmp, "legendas.ass"), "w", encoding="utf-8") as f:
        f.write(legendas(palavras, cenas, visual, a.fonte))
    if a.validar:  # quadros minusculos e poucos: barato, mas passa por todas as pecas e poses
        montagem.update(largura=54, altura=96, fps=5)
        with open(os.path.join(tmp, "validar.json"), "w", encoding="utf-8") as f:
            json.dump(montagem, f, ensure_ascii=False)
        r = subprocess.run([os.path.abspath(a.motor), "video", os.path.join(RAIZ, "biblioteca"), os.path.join(tmp, "validar.json")],
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors="replace", timeout=300)
        if r.returncode:
            sys.exit(r.stderr.strip() or "o motor recusou a montagem")
        print("montagem valida")
        sys.exit(0)
    desenho = subprocess.Popen([os.path.abspath(a.motor), "video", os.path.join(RAIZ, "biblioteca"), os.path.join(tmp, "montagem.json")],
                               stdout=subprocess.PIPE)
    ff = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{largura}x{altura}", "-r", str(FPS),
                         "-i", "pipe:0", "-i", os.path.join(job, "audio.mp3"), "-vf", "ass=legendas.ass", "-c:v", "libx264", "-preset", "medium",
                         "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", saida],
                        stdin=desenho.stdout, cwd=tmp)
    desenho.stdout.close()
    if desenho.wait() != 0 or ff.returncode != 0:
        sys.exit("erro na montagem")
    print(saida)
