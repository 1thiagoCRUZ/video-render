#!/usr/bin/env python3
"""Uso: python render.py <pasta_do_job> [saida.mp4]
Le <job>/scenes.json e o audio do job:
  - audio.mp3 + alignment.json (ElevenLabs com timestamps): cortes de cena e legenda exatos por palavra
  - audio.pcm (PCM 16 bits, 24 kHz, mono): cortes ajustados pelas pausas
Sem audio, gera video mudo (teste)."""
import sys, os, json, re, math, subprocess, wave
try:
    import cairo as c
except ImportError:
    import cairocffi as c
import library as L
W, H, FPS, PAD, SR = L.W, L.H, 30, 0.30, 24000
job = sys.argv[1]; outp = sys.argv[2] if len(sys.argv) > 2 else os.path.join(job, "video.mp4")
data = json.load(open(os.path.join(job, "scenes.json"), encoding="utf-8")); cenas = data["cenas"]
pcm_path = os.path.join(job, "audio.pcm"); pcm = open(pcm_path, "rb").read() if os.path.exists(pcm_path) else None
mp3_path = os.path.join(job, "audio.mp3"); al_path = os.path.join(job, "alignment.json")
if pcm is None and os.path.exists(mp3_path):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", mp3_path, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
def palavras_do_alinhamento(path):
    """alinhamento por caractere (ElevenLabs) -> lista de (inicio, fim) por palavra"""
    al = json.load(open(path, encoding="utf-8")); al = al.get("alignment") or al.get("normalized_alignment") or al
    ch, a, b = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    out = []; ini = None
    for i, x in enumerate(ch):
        if x.isspace():
            if ini is not None: out.append((a[ini], b[i-1])); ini = None
        elif ini is None: ini = i
    if ini is not None: out.append((a[ini], b[len(ch)-1]))
    return out
wtimes = None
if pcm is not None and os.path.exists(al_path) and not any(cn.get("bytes") for cn in cenas):
    try:
        wtimes = palavras_do_alinhamento(al_path)
        nw = sum(len(cn["texto"].split()) for cn in cenas)
        if len(wtimes) != nw: print("alinhamento nao bate:", len(wtimes), "palavras no audio x", nw, "no roteiro; usando pausas"); wtimes = None
    except Exception as e:
        print("alinhamento ignorado:", e); wtimes = None

def est_dur(txt):
    return sum(0.30+0.045*len(re.sub(r"\W", "", w))+(0.25 if w.endswith(",") else 0)+(0.5 if w[-1:] in ".?!" else 0) for w in txt.split())*1.05
def clean(v, allowed, default):
    return v if v in allowed else default
def peso_palavras(txt):
    return sum(0.3+len(re.sub(r"\W", "", w))*1.0+(3 if w.endswith(",") else 0)+(5 if w[-1:] in ".?!" else 0) for w in txt.split())
single = pcm is not None and not any(cn.get("bytes") for cn in cenas)
pad = PAD
if single and wtimes:
    # cortes exatos: no meio da pausa entre a ultima palavra de uma cena e a primeira da proxima
    pad = 0.0; total_s = len(pcm)/2/SR; cortes = [0.0]; k0 = 0; ini_cena = []
    for cn in cenas:
        n = len(cn["texto"].split()); ini_cena.append(k0); k0 += n
    for k in range(1, len(cenas)):
        fim_ant = wtimes[ini_cena[k]-1][1]; ini_prox = wtimes[ini_cena[k]][0]
        cortes.append(max(min((fim_ant+ini_prox)/2, total_s), cortes[-1]+0.5))
    cortes.append(total_s)
    for k, cn in enumerate(cenas): cn["bytes"] = int(round((cortes[k+1]-cortes[k])*SR))*2
    print("alinhamento exato:", round(total_s, 1), "s; cortes em", [round(x, 1) for x in cortes[1:-1]])
elif single:
    # um unico audio para o video todo: divide entre as cenas e ajusta cada corte para a pausa mais proxima
    import array
    pad = 0.0
    a = array.array("h"); a.frombytes(pcm[:len(pcm)//2*2])
    WIN = int(SR*0.02)
    env = [sum(map(abs, a[i:i+WIN]))/WIN for i in range(0, len(a)-WIN, WIN)]
    thr = max(env)*0.05
    i0 = next(i for i, v in enumerate(env) if v > thr); i1 = max(i for i, v in enumerate(env) if v > thr)
    s0, s1 = i0*0.02, (i1+1)*0.02; total_s = len(a)/SR
    pesos = [peso_palavras(cn["texto"]) for cn in cenas]; tot = sum(pesos)
    suave = [(env[max(i-1, 0)]+env[i]+env[min(i+1, len(env)-1)])/3 for i in range(len(env))]
    cortes = [0.0]; acum = 0.0
    for k in range(len(cenas)-1):
        acum += pesos[k]; tb = s0+(s1-s0)*acum/tot
        lo, hi = max(int((tb-1.4)/0.02), 0), min(int((tb+1.4)/0.02), len(suave)-1)
        melhor = min(range(lo, hi+1), key=lambda i: (round(suave[i], 1), abs(i*0.02-tb)))
        cortes.append(max(melhor*0.02, cortes[-1]+1.0))
    cortes.append(total_s)
    for k, cn in enumerate(cenas): cn["bytes"] = int((cortes[k+1]-cortes[k])*SR)*2
    print("audio unico:", round(total_s, 1), "s; cortes em", [round(x, 1) for x in cortes[1:-1]])
off = 0; t = 0.0; scenes = []
audio = bytearray()
for i, cn in enumerate(cenas):
    if pcm is not None and cn.get("bytes"):
        nb = int(cn["bytes"]) // 2 * 2; seg = pcm[off:off+nb]; off += nb; d = len(seg)/2/SR
    else:
        d = float(cn.get("dur") or est_dur(cn["texto"])); seg = bytes(int(d*SR)*2)
    audio += seg + bytes(int(pad*SR)*2)
    sc = dict(cn); sc.update(d=d, L=d+pad, t0=t, ini=sum(len(x["texto"].split()) for x in cenas[:i]),
        cenario=clean(cn.get("cenario"), L.CENARIOS, "quarto_noite"), expressao=clean(cn.get("expressao"), L.EXPRESSOES, "neutro"),
        pose=clean(cn.get("pose"), L.POSES, "em_pe"), camera=clean(cn.get("camera"), L.CAMERAS, "zoom_lento_in"),
        props=[p for p in (cn.get("props") or []) if p in L.PROPS])
    scenes.append(sc); t += sc["L"]
T = t; print("duracao", round(T, 1), "s,", len(scenes), "cenas")
os.makedirs(os.path.dirname(os.path.abspath(outp)), exist_ok=True)
work = os.path.join(os.path.dirname(os.path.abspath(outp)), "_work"); os.makedirs(work, exist_ok=True)
with wave.open(os.path.join(work, "fala.wav"), "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(bytes(audio))
def ts(x): return f"{int(x//3600)}:{int(x%3600//60):02d}:{x%60:05.2f}"
ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: C,DejaVu Sans Condensed,104,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,10,4,2,50,50,560,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
for sc in scenes:
    ws = sc["texto"].split(); wt = [0.3+len(re.sub(r"\W", "", w))*1.0+(3 if w.endswith(",") else 0)+(5 if w[-1:] in ".?!" else 0) for w in ws]
    k = sc["d"]/sum(wt); st = []; a = sc["t0"]
    for w in wt: st.append(a); a += w*k
    en = [st[i+1] if i+1 < len(ws) else sc["t0"]+sc["d"]+0.15 for i in range(len(ws))]
    if wtimes:
        j = sc["ini"]; st = [wtimes[j+q][0] for q in range(len(ws))]
        en = [wtimes[j+q+1][0] if q+1 < len(ws) else sc["t0"]+sc["d"]+0.15 for q in range(len(ws))]
    chunks = []; cur = []
    for i, w in enumerate(ws):
        cur.append(i)
        if len(cur) >= 3 or w[-1] in ",.?!": chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    for ch in chunks:
        for i in ch:
            txt = " ".join(("{\\c&H00E6FF&}"+ws[q].upper()+"{\\c&HFFFFFF&}") if q == i else ws[q].upper() for q in ch)
            ass += f"Dialogue: 0,{ts(st[i])},{ts(en[i])},C,,0,0,0,,{txt}\n"
open(os.path.join(work, "leg.ass"), "w", encoding="utf-8").write(ass)
POS = {"esquerda": 300, "centro": 540, "direita": 780}
def frame(tg):
    sc = next((s for s in reversed(scenes) if tg >= s["t0"]), scenes[0]); tl = tg-sc["t0"]; u = min(tl/sc["L"], 1)
    s = c.ImageSurface(c.FORMAT_ARGB32, W, H); x = c.Context(s)
    z = 1.0+0.12*u if sc["camera"] == "zoom_lento_in" else (1.12-0.12*u if sc["camera"] == "zoom_lento_out" else 1.04)
    if sc["camera"] == "corte_seco": z = 1.0
    x.save(); x.translate(W/2, H*0.55); x.scale(z, z); x.translate(-W/2, -H*0.55)
    if sc["camera"] == "tremor_leve": x.translate(math.sin(tg*40)*3, math.cos(tg*37)*3)
    x.set_source_surface(L.background(sc["cenario"]), 0, 0); x.paint()
    pr = sc["props"]
    for p in pr:
        if p in ("camera", "relogio_pulso"): continue
        getattr(L, "p_"+p)(x, tg)
    hand = []
    if sc.get("personagem", True):
        cx = POS.get(sc.get("posicao", "centro"), 540)
        L.stick(x, cx, 1560, 1.05 if sc["pose"] in ("mostrando_pulso", "tapando_a_boca") else 1.0, sc["expressao"], sc["pose"], tg, 1 if cx < 700 else -1, hand)
    if "relogio_pulso" in pr:
        L.p_relogio_pulso(x, tg, (hand[0][0], hand[0][1]-60) if hand else (540, 900))
    x.restore()
    if "camera" in pr: L.overlay_camera(x, tg)
    L.vign(x, 0.7)
    if sc.get("chat"): L.overlay_chat(x, sc["chat"], tl)
    if sc.get("texto_impacto"): L.overlay_impacto(x, sc["texto_impacto"])
    if sc.get("relogio"): L.overlay_relogio(x, sc["relogio"])
    if tl < 0.18: L.rect(x, (0, 0, 0), 0, 0, W, H, 1-tl/0.18)
    L.rect(x, (1, 0.9, 0.2), 0, H-10, W*tg/T, 10)
    return s
if "--quadro" in sys.argv:
    for tt in [float(v) for v in sys.argv[sys.argv.index("--quadro")+1:]]: frame(tt).write_to_png(os.path.join(work, f"q{tt:.0f}.png"))
    sys.exit(0)
n = int(T*FPS)
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-i", "fala.wav", "-f", "lavfi", "-i", f"sine=f=55:d={T:.1f}", "-f", "lavfi", "-i", f"anoisesrc=d={T:.1f}:c=brown:a=0.05",
       "-filter_complex", f"[0:v]subtitles=leg.ass,format=yuv420p[v];[2][3]amix=inputs=2:normalize=0,lowpass=f=300,volume=0.35,afade=t=in:d=2,afade=t=out:st={max(T-2,0):.1f}:d=2[d];[1:a][d]amix=inputs=2:normalize=0[a]",
       "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "128k", "-t", f"{T:.2f}", "-movflags", "+faststart", "saida_tmp.mp4"]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=work)
for i in range(n): p.stdin.write(bytes(frame(i/FPS).get_data()))
p.stdin.close()
if p.wait() != 0: sys.exit("ffmpeg falhou")
os.replace(os.path.join(work, "saida_tmp.mp4"), outp); print("ok", outp)
