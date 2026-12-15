"""Biblioteca de pecas 2D (estilo Regras da Noite): cenarios, boneco, props, overlays."""
import math
try:
    import cairo as c
except ImportError:
    import cairocffi as c
W, H = 1080, 1920
CENARIOS = ["quarto_noite", "corredor", "cozinha", "sala", "rua_noite", "escada", "banheiro", "porta_olho_magico"]
EXPRESSOES = ["neutro", "preocupado", "chocado", "apavorado", "sorriso_estranho", "dormindo"]
POSES = ["em_pe", "apontando", "tapando_a_boca", "recuando", "segurando_celular", "correndo", "mostrando_pulso"]
PROPS = ["cama", "travesseiro", "luminaria", "janela", "porta", "porta_entreaberta", "relogio_pulso", "camera", "sombra", "sombra_atras_da_porta"]
CAMERAS = ["zoom_lento_in", "zoom_lento_out", "tremor_leve", "corte_seco"]

def rr(x, a, b, w, h, r):
    x.new_sub_path(); x.arc(a+w-r, b+r, r, -math.pi/2, 0); x.arc(a+w-r, b+h-r, r, 0, math.pi/2)
    x.arc(a+r, b+h-r, r, math.pi/2, math.pi); x.arc(a+r, b+r, r, math.pi, 1.5*math.pi); x.close_path()
def fill(x, col, al=1): x.set_source_rgba(*col, al); x.fill()
def rect(x, col, a, b, w, h, al=1): x.rectangle(a, b, w, h); fill(x, col, al)
def glow(x, cx, cy, r, col, al=0.3):
    g = c.RadialGradient(cx, cy, 0, cx, cy, r); g.add_color_stop_rgba(0, *col, al); g.add_color_stop_rgba(1, *col, 0); x.set_source(g); x.paint()
def vign(x, s=0.7):
    g = c.RadialGradient(W/2, H*0.5, H*0.28, W/2, H*0.5, H*0.78); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, s); x.set_source(g); x.paint()
def newsurf():
    s = c.ImageSurface(c.FORMAT_RGB24, W, H); return s, c.Context(s)
def window(x, a, b, w, h):
    rect(x, (0.25, 0.15, 0.1), a, b, w, h); rect(x, (0.08, 0.14, 0.36), a+16, b+16, w-32, h-32); rect(x, (0.25, 0.15, 0.1), a+w/2-5, b+16, 10, h-32)
    x.arc(a+w*0.28, b+h*0.3, 30, 0, 7); fill(x, (0.9, 0.92, 1), 0.9)
def picture(x, a, b):
    rect(x, (0.45, 0.25, 0.12), a, b, 230, 160); rect(x, (0.7, 0.85, 0.8), a+12, b+12, 206, 136)
    x.move_to(a+12, b+148); x.line_to(a+90, b+60); x.line_to(a+140, b+110); x.line_to(a+180, b+80); x.line_to(a+218, b+148); x.close_path(); fill(x, (0.25, 0.55, 0.35))
def door(x, a, b, w, h, num=None, col=(0.62, 0.32, 0.12)):
    rect(x, (0.96, 0.96, 0.94), a-14, b-14, w+28, h+14); rect(x, col, a, b, w, h)
    rr(x, a+30, b+40, w-60, h*0.38, 8); fill(x, tuple(v*0.88 for v in col)); rr(x, a+30, b+h*0.5, w-60, h*0.42, 8); fill(x, tuple(v*0.88 for v in col))
    x.arc(a+w-34, b+h*0.5, 14, 0, 7); fill(x, (0.85, 0.7, 0.3)); x.arc(a+w/2, b+h*0.22, 8, 0, 7); fill(x, (0.85, 0.7, 0.3))
    if num:
        rr(x, a+w/2-38, b+60, 76, 40, 6); fill(x, (0.8, 0.65, 0.25)); x.select_font_face("DejaVu Sans", 0, 1); x.set_font_size(30); x.set_source_rgb(0.2, 0.15, 0.05)
        x.move_to(a+w/2-26, b+91); x.show_text(str(num))

# ------------------------------------------------ cenarios
def bg_quarto_noite():
    s, x = newsurf(); x.set_source_rgb(0.13, 0.2, 0.42); x.paint()
    rect(x, (0.35, 0.22, 0.15), 0, 1100, W, 820); rect(x, (0.1, 0.14, 0.3), 0, 1090, W, 16)
    window(x, 60, 360, 300, 380); picture(x, 760, 330); return s
def bg_corredor():
    s, x = newsurf(); rect(x, (0.86, 0.82, 0.68), 0, 0, W, 1100); rect(x, (0.1, 0.42, 0.45), 0, 640, W, 460)
    rect(x, (0.78, 0.7, 0.55), 0, 1100, W, 820); rect(x, (0.95, 0.95, 0.92), 0, 636, W, 10)
    door(x, 130, 300, 300, 760, 504); door(x, 650, 300, 300, 760, 505)
    rr(x, 470, 330, 140, 110, 6); fill(x, (0.5, 0.33, 0.18)); rect(x, (0.95, 0.95, 0.92), 482, 342, 50, 60); rect(x, (1, 0.9, 0.45), 540, 355, 50, 50)
    rr(x, 20, 560, 70, 180, 14); fill(x, (0.8, 0.1, 0.1)); return s
def bg_cozinha():
    s, x = newsurf(); rect(x, (0.9, 0.86, 0.72), 0, 0, W, 1100); rect(x, (0.82, 0.88, 0.88), 0, 560, W, 540)
    for i in range(0, W, 120): rect(x, (0.7, 0.78, 0.78), i, 560, 4, 540)
    rect(x, (0.55, 0.38, 0.25), 0, 1100, W, 820); rect(x, (0.7, 0.55, 0.4), 0, 1100, W, 14)
    rect(x, (0.45, 0.3, 0.2), 60, 220, 400, 280); rect(x, (0.55, 0.38, 0.25), 80, 240, 170, 240); rect(x, (0.55, 0.38, 0.25), 270, 240, 170, 240)
    rect(x, (0.6, 0.62, 0.66), 700, 700, 300, 400); rect(x, (0.5, 0.52, 0.56), 700, 700, 300, 8); rect(x, (0.85, 0.85, 0.88), 970, 780, 10, 120); return s
def bg_sala():
    s, x = newsurf(); rect(x, (0.55, 0.35, 0.3), 0, 0, W, 1100); rect(x, (0.4, 0.25, 0.2), 0, 1100, W, 820); rect(x, (0.3, 0.18, 0.15), 0, 1090, W, 14)
    picture(x, 120, 300); window(x, 700, 300, 270, 380)
    rr(x, 80, 880, 620, 260, 30); fill(x, (0.25, 0.3, 0.45)); rr(x, 80, 800, 620, 140, 40); fill(x, (0.3, 0.36, 0.52))
    rect(x, (0.2, 0.12, 0.1), 760, 1000, 220, 20); rect(x, (0.2, 0.12, 0.1), 780, 1020, 14, 120); rect(x, (0.2, 0.12, 0.1), 940, 1020, 14, 120); return s
def bg_rua_noite():
    s, x = newsurf(); g = c.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, 0.04, 0.06, 0.16); g.add_color_stop_rgb(1, 0.1, 0.12, 0.25); x.set_source(g); x.paint()
    import random; random.seed(5)
    for i in range(50): x.arc(random.random()*W, random.random()*500, random.random()*2+1, 0, 7); fill(x, (1, 1, 1), 0.7)
    x.arc(840, 260, 70, 0, 7); fill(x, (0.9, 0.92, 1)); x.arc(870, 245, 62, 0, 7); fill(x, (0.06, 0.08, 0.18))
    for bxp, bh in ((0, 700), (260, 900), (560, 620), (800, 820)):
        rect(x, (0.08, 0.09, 0.16), bxp, 1200-bh, 270, bh)
        for r in range(int(bh/130)):
            for k in range(2):
                lit = random.random() < 0.25; rect(x, (1, 0.8, 0.4) if lit else (0.05, 0.06, 0.12), bxp+40+k*110, 1200-bh+40+r*130, 70, 80)
    rect(x, (0.15, 0.15, 0.2), 0, 1200, W, 720); rect(x, (0.3, 0.3, 0.35), 0, 1200, W, 14)
    rect(x, (0.2, 0.2, 0.25), 130, 780, 16, 420); x.arc(138, 770, 40, 0, 7); fill(x, (1, 0.9, 0.55)); glow(x, 138, 770, 380, (1, 0.9, 0.5), 0.35); return s
def bg_escada():
    s, x = newsurf(); rect(x, (0.78, 0.74, 0.62), 0, 0, W, 1920)
    for i in range(7):
        y = 700+i*170; rect(x, (0.55-i*0.03, 0.5-i*0.03, 0.42-i*0.03), 0, y, W, 170); rect(x, (0.35, 0.3, 0.25), 0, y, W, 12)
    rect(x, (0.3, 0.2, 0.15), 60, 280, 40, 900); rect(x, (0.3, 0.2, 0.15), 60, 280, 900, 40); return s
def bg_banheiro():
    s, x = newsurf(); rect(x, (0.75, 0.85, 0.88), 0, 0, W, 1100)
    for i in range(0, W, 110): rect(x, (0.62, 0.74, 0.78), i, 0, 4, 1100)
    for j in range(0, 1100, 110): rect(x, (0.62, 0.74, 0.78), 0, j, W, 4)
    rect(x, (0.5, 0.6, 0.62), 0, 1100, W, 820); rr(x, 160, 420, 360, 440, 20); fill(x, (0.25, 0.3, 0.45)); rr(x, 176, 436, 328, 408, 14); fill(x, (0.6, 0.72, 0.85))
    rr(x, 640, 820, 320, 90, 30); fill(x, (0.95, 0.95, 0.97)); rect(x, (0.8, 0.8, 0.85), 780, 910, 40, 200); return s
def bg_porta_olho_magico():
    s, x = newsurf(); rect(x, (0.15, 0.1, 0.08), 0, 0, W, H); rect(x, (0.42, 0.22, 0.1), 110, 120, 860, 1700)
    rr(x, 190, 260, 700, 560, 16); fill(x, (0.36, 0.18, 0.08)); rr(x, 190, 960, 700, 640, 16); fill(x, (0.36, 0.18, 0.08))
    x.arc(540, 520, 70, 0, 7); fill(x, (0.7, 0.62, 0.3)); x.arc(540, 520, 46, 0, 7); fill(x, (0.02, 0.02, 0.04)); x.arc(530, 510, 12, 0, 7); fill(x, (1, 1, 1), 0.8)
    x.arc(840, 1000, 26, 0, 7); fill(x, (0.85, 0.7, 0.3)); return s
_BG = {}
def background(name):
    if name not in _BG: _BG[name] = globals()["bg_" + name]()
    return _BG[name]

# ------------------------------------------------ boneco
BODY = (0.72, 0.84, 0.97); LINE = (0.45, 0.58, 0.78)
def limb(x, pts, wd=36):
    x.set_line_cap(c.LINE_CAP_ROUND); x.set_line_join(c.LINE_JOIN_ROUND); x.move_to(*pts[0]); [x.line_to(*p) for p in pts[1:]]
    x.set_source_rgb(*LINE); x.set_line_width(wd+8); x.stroke_preserve(); x.set_source_rgb(*BODY); x.set_line_width(wd); x.stroke()
def stick(x, cx, feet, scale, expr, pose, t, flip=1, hand_out=None):
    """desenha o boneco. hand_out (lista) recebe a posicao da mao direita em coordenadas de tela."""
    x.save(); x.translate(cx, feet); x.scale(scale*flip, scale)
    bob = math.sin(t*2.2)*5; hipy = -330; shy = -560+bob; hy = -660+bob; lean = 0
    run = math.sin(t*9) if pose == "correndo" else 0
    if pose == "recuando": lean = -0.12
    if pose == "correndo": lean = 0.14
    x.rotate(lean)
    if pose == "correndo":
        limb(x, [(-18, hipy), (-30+run*60, -170), (-34+run*110, 0)], 38); limb(x, [(18, hipy), (30-run*60, -170), (34-run*110, 0)], 38)
    else:
        limb(x, [(-18, hipy), (-30, -170), (-34, 0)], 38); limb(x, [(18, hipy), (30, -170), (34, 0)], 38)
    limb(x, [(0, hipy), (0, shy)], 52)
    la = [(-20, shy+10), (-70, -440), (-60, -330)]; ra = [(20, shy+10), (70, -440), (60, -330)]
    if pose == "apontando": ra = [(20, shy+10), (150, shy+40), (290, shy+90)]
    elif pose == "mostrando_pulso": ra = [(20, shy+10), (110, -520), (70, -640+bob)]
    elif pose == "tapando_a_boca": ra = [(20, shy+10), (100, -520), (20, hy+70)]
    elif pose == "recuando": la = [(-20, shy+10), (-110, -560), (-140, -690)]; ra = [(20, shy+10), (110, -560), (140, -690)]
    elif pose == "segurando_celular": la = [(-20, shy+10), (-60, -450), (-20, -560)]; ra = [(20, shy+10), (60, -450), (20, -560)]
    elif pose == "correndo": la = [(-20, shy+10), (-80, -450), (-60+run*80, -400)]; ra = [(20, shy+10), (80, -450), (60-run*80, -400)]
    limb(x, la, 30); limb(x, ra, 30)
    if pose == "segurando_celular":
        rr(x, -34, -640, 70, 120, 10); fill(x, (0.08, 0.1, 0.16)); rr(x, -28, -632, 58, 100, 6); fill(x, (0.4, 0.75, 1), 0.9)
    shake = math.sin(t*50)*4 if expr == "apavorado" else 0
    x.save(); x.translate(shake, 0)
    x.arc(0, hy, 92, 0, 7); x.set_source_rgb(*LINE); x.fill(); x.arc(0, hy, 86, 0, 7); x.set_source_rgb(*BODY); x.fill()
    blink = (t % 3.4) < 0.12 or expr == "dormindo"
    big = expr in ("chocado", "apavorado")
    for ex in (-34, 34):
        x.arc(ex, hy-8, 29 if big else 23, 0, 7); x.set_source_rgb(1, 1, 1); x.fill()
        if blink:
            x.arc(ex, hy-8, 23, 0.1, math.pi-0.1); x.set_source_rgb(0.1, 0.1, 0.18); x.set_line_width(7); x.stroke()
        else:
            pr = 5 if big else (7 if expr == "sorriso_estranho" else 9)
            x.arc(ex+4, hy-6, pr, 0, 7); x.set_source_rgb(0.05, 0.05, 0.1); x.fill()
    x.set_line_width(9); x.set_line_cap(c.LINE_CAP_ROUND); x.set_source_rgb(0.1, 0.1, 0.18)
    if expr in ("preocupado", "apavorado"):
        k = 1.4 if expr == "apavorado" else 1
        x.move_to(-58, hy-36*k); x.line_to(-14, hy-56*k); x.stroke(); x.move_to(58, hy-36*k); x.line_to(14, hy-56*k); x.stroke()
    if expr == "preocupado":
        x.move_to(-30, hy+44)
        for i in range(5): x.line_to(-30+i*15, hy+44+(8 if i % 2 else -8))
        x.stroke()
    elif expr == "apavorado":
        x.arc(0, hy+52, 22, 0, 7); x.set_source_rgb(0.1, 0.1, 0.18); x.fill()
    elif expr == "chocado":
        x.move_to(-60, hy-60); x.line_to(-12, hy-52); x.stroke(); x.move_to(60, hy-60); x.line_to(12, hy-52); x.stroke()
        x.arc(0, hy+48, 16, 0, 7); x.set_source_rgb(0.1, 0.1, 0.18); x.fill()
    elif expr == "sorriso_estranho":
        x.move_to(-52, hy+32); x.curve_to(-30, hy+92, 30, hy+92, 52, hy+32); x.stroke()
        for i in range(7): xx = -42+i*14; x.move_to(xx, hy+44+abs(i-3)*-2+4); x.line_to(xx, hy+58); x.set_line_width(4); x.stroke()
        x.set_line_width(9)
    elif expr == "dormindo":
        x.move_to(-20, hy+46); x.line_to(20, hy+46); x.stroke()
    else:
        x.move_to(-24, hy+46); x.line_to(24, hy+46); x.stroke()
    x.restore()
    if hand_out is not None:
        px, py = ra[-1]; hand_out.append(x.user_to_device(px, py))
    x.restore()

# ------------------------------------------------ props
def p_cama(x, t, cx=760, y=1090):
    rect(x, (0.3, 0.2, 0.2), cx-260, y-50, 520, 70); rr(x, cx-260, y, 560, 230, 14); fill(x, (0.6, 0.2, 0.28)); rr(x, cx-260, y, 560, 120, 14); fill(x, (0.7, 0.72, 0.85))
    rr(x, cx-235, y-60, 230, 110, 40); fill(x, (0.9, 0.9, 0.96)); x.move_to(cx-180, y-40); x.curve_to(cx-140, y-5, cx-180, y+10, cx-140, y+35)
    x.set_source_rgba(0.5, 0.5, 0.62, 0.8); x.set_line_width(8); x.stroke()
def p_travesseiro(x, t):
    rect(x, (0.7, 0.72, 0.85), 0, 980, W, 540)
    rr(x, 100, 640, 820, 420, 120); fill(x, (0.93, 0.93, 0.98))
    g = c.RadialGradient(330, 850, 10, 330, 850, 260); g.add_color_stop_rgba(0, 0.45, 0.45, 0.62, 0.9); g.add_color_stop_rgba(1, 0.45, 0.45, 0.62, 0); x.set_source(g); x.paint()
    x.set_source_rgba(0.45, 0.45, 0.62, 0.9); x.set_line_width(12); x.set_line_cap(c.LINE_CAP_ROUND)
    for a, b in ((260, 800), (300, 860), (250, 920)): x.move_to(a, b); x.curve_to(a+60, b+30, a+30, b+60, a+110, b+70); x.stroke()
def p_luminaria(x, t, cx=1000):
    rect(x, (0.2, 0.15, 0.12), cx, 1020, 14, 200); x.move_to(cx-48, 1020); x.line_to(cx+56, 1020); x.line_to(cx+36, 950); x.line_to(cx-20, 950); x.close_path(); fill(x, (1, 0.85, 0.5))
    glow(x, cx, 990, 420, (1, 0.8, 0.4), 0.32+0.03*math.sin(t*3))
def p_janela(x, t): window(x, 700, 300, 270, 380)
def p_porta(x, t): door(x, 390, 420, 300, 760)
def p_porta_entreaberta(x, t, sombra=False):
    rect(x, (0.96, 0.96, 0.94), 376, 406, 328, 780); rect(x, (0.01, 0.01, 0.02), 390, 420, 300, 760)
    glow(x, 540, 900, 380, (0.9, 0.85, 0.7), 0.15)
    if sombra:
        x.arc(560, 760, 56, 0, 7); fill(x, (0, 0, 0)); x.rectangle(510, 810, 100, 370); fill(x, (0, 0, 0))
        x.arc(540, 750, 8, 0, 7); fill(x, (0.95, 0.95, 1)); x.arc(580, 750, 8, 0, 7); fill(x, (0.95, 0.95, 1))
    x.set_source_rgb(0.42, 0.22, 0.1); x.move_to(390, 420); x.line_to(470, 450); x.line_to(470, 1150); x.line_to(390, 1180); x.close_path(); x.fill()
def p_sombra_atras_da_porta(x, t): p_porta_entreaberta(x, t, True)
def p_sombra(x, t, cx=820):
    x.arc(cx, 700, 60, 0, 7); fill(x, (0.02, 0.02, 0.04)); x.rectangle(cx-45, 750, 90, 450); fill(x, (0.02, 0.02, 0.04))
    x.arc(cx-20, 692, 8, 0, 7); fill(x, (1, 1, 1)); x.arc(cx+20, 692, 8, 0, 7); fill(x, (1, 1, 1))
def p_relogio_pulso(x, t, pos=None):
    if not pos: return
    wx, wy = pos; x.save(); x.translate(wx, wy)
    rect(x, (0.25, 0.18, 0.12), -14, -70, 28, 140); x.arc(0, 0, 46, 0, 7); fill(x, (0.8, 0.7, 0.35)); x.arc(0, 0, 38, 0, 7); fill(x, (0.95, 0.95, 1))
    x.set_source_rgb(0.1, 0.1, 0.15); x.set_line_width(5); x.move_to(0, 0); x.line_to(0, -24); x.stroke(); x.move_to(0, 0); x.line_to(16, 8); x.stroke(); x.restore()
def p_camera(x, t): pass  # filtro desenhado em overlay_camera
def overlay_camera(x, t):
    for y in range(0, H, 8): rect(x, (0, 0, 0), 0, y, W, 2, 0.25)
    rect(x, (0.0, 0.25, 0.08), 0, 0, W, H, 0.38)
    x.set_source_rgba(0.5, 1, 0.6, 0.95); x.set_line_width(6)
    for (a, b, dx, dy) in ((60, 120, 1, 1), (W-60, 120, -1, 1), (60, H-120, 1, -1), (W-60, H-120, -1, -1)):
        x.move_to(a, b+dy*100); x.line_to(a, b); x.line_to(a+dx*100, b); x.stroke()
    if int(t*2) % 2 == 0: x.arc(130, 215, 18, 0, 7); fill(x, (1, 0.1, 0.1))
    x.select_font_face("DejaVu Sans Mono", 0, 1); x.set_font_size(48); x.set_source_rgba(0.6, 1, 0.7, 0.95); x.move_to(165, 232); x.show_text("REC")

# ------------------------------------------------ overlays
def overlay_relogio(x, txt):
    rr(x, 60, 80, 290, 110, 22); fill(x, (0, 0, 0), 0.55); x.arc(98, 135, 10, 0, 7); fill(x, (0.95, 0.15, 0.15))
    x.select_font_face("DejaVu Sans Mono", 0, 1); x.set_font_size(64); x.move_to(125, 158); x.set_source_rgb(1, 0.9, 0.25); x.show_text(txt)
def wrap(x, text, maxw):
    out = []; cur = ""
    for w in text.split():
        tst = (cur+" "+w).strip()
        if x.text_extents(tst)[2] > maxw and cur: out.append(cur); cur = w
        else: cur = tst
    if cur: out.append(cur)
    return out
NAMECOL = [(0.45, 0.8, 1), (1, 0.82, 0.35), (0.5, 0.9, 0.55), (0.95, 0.6, 0.85)]
def overlay_chat(x, chat, t0):
    """celular central com conversa. t0 = tempo desde o inicio da cena (balões aparecem em sequência)."""
    cx, cy, pw, ph = 90, 300, 900, 1180
    rect(x, (0, 0, 0), 0, 0, W, H, 0.45)
    rr(x, cx, cy, pw, ph, 60); fill(x, (0.07, 0.1, 0.16)); rr(x, cx+14, cy+14, pw-28, ph-28, 48); fill(x, (0.11, 0.16, 0.24))
    x.select_font_face("DejaVu Sans", 0, 1); x.set_font_size(40); x.set_source_rgb(0.9, 0.95, 1); x.move_to(cx+60, cy+90); x.show_text(chat.get("titulo", "Grupo"))
    y = cy+150; msgs = chat.get("msgs", [])
    for i, m in enumerate(msgs):
        if t0 < 0.4+i*0.9: break
        x.set_font_size(36); x.select_font_face("DejaVu Sans", 0, 0); lines = wrap(x, m["texto"], pw-170); hh = 70+len(lines)*46
        rr(x, cx+36, y, pw-72, hh, 24); fill(x, (0.55, 0.12, 0.15) if m.get("alerta") else (0.18, 0.25, 0.36))
        x.select_font_face("DejaVu Sans", 0, 1); x.set_font_size(30); x.set_source_rgb(*NAMECOL[i % 4]); x.move_to(cx+64, y+44); x.show_text(m.get("nome", ""))
        x.select_font_face("DejaVu Sans", 0, 0); x.set_font_size(36); x.set_source_rgb(1, 1, 1)
        for j, ln in enumerate(lines): x.move_to(cx+64, y+92+j*46); x.show_text(ln)
        y += hh+24
def overlay_impacto(x, txt):
    x.select_font_face("DejaVu Sans Condensed", 0, 1); x.set_font_size(130)
    lines = wrap(x, txt.upper(), W-120); y = 330
    for ln in lines:
        w = x.text_extents(ln)[4]; x.move_to((W-w)/2, y); x.text_path(ln); x.set_source_rgb(0, 0, 0); x.set_line_width(18); x.stroke_preserve(); x.set_source_rgb(1, 0.9, 0.2); x.fill(); y += 150
