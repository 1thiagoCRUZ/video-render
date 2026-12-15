#!/usr/bin/env python3
"""Uso: python render.py <pasta_do_job> [saida.mp4]
Le <job>/scenes.json e <job>/audio.pcm (PCM 16 bits, 24 kHz, mono). Sem audio.pcm, gera video mudo (teste)."""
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

def est_dur(txt):
    return sum(0.30+0.045*len(re.sub(r"\W", "", w))+(0.25 if w.endswith(",") else 0)+(0.5 if w[-1:] in ".?!" else 0) for w in txt.split())*1.05
def clean(v, allowed, default):
    return v if v in allowed else default
off = 0; t = 0.0; scenes = []
audio = bytearray()
for i, cn in enumerate(cenas):
    if pcm is not None and cn.get("bytes"):
        nb = int(cn["bytes"]) // 2 * 2; seg = pcm[off:off+nb]; off += nb; d = len(seg)/2/SR
    else:
        d = float(cn.get("dur") or est_dur(cn["texto"])); seg = bytes(int(d*SR)*2)
    audio += seg + bytes(int(PAD*SR)*2)
    sc = dict(cn); sc.update(d=d, L=d+PAD, t0=t,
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
