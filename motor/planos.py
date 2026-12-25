"""Planos prontos: a IA so escolhe o plano e o que entra nele; as posicoes saem daqui.

Cada objeto e medido pelo motor e encaixado numa caixa, entao nao cobre o rosto nem sai da tela.
Tela 576x1024; a legenda fica em y<200; o personagem em pe vai de y=450 a 950."""
import json, os, re, subprocess
from gerar_peca import BIB, RAIZ, ler

PLANOS = {
    "ambiente": "so o lugar (e um objeto grande ou veiculo); para apresentar onde a historia esta",
    "entra": "o protagonista entra andando",
    "sai": "o protagonista sai andando",
    "parado": "o protagonista reage, parado",
    "observa": "o protagonista de um lado olhando o objeto do outro",
    "aponta": "o protagonista aponta ou mexe no objeto (porta, botao, parede)",
    "pega": "o protagonista anda ate o objeto pequeno e pega",
    "segura": "de perto, o protagonista segurando um objeto pequeno",
    "destaque": "o objeto grande no meio da tela, sem o protagonista",
    "presenca": "algo estranho aparece (olhos no escuro, vulto) e o protagonista ve",
    "susto": "close no rosto assustado",
    "dirigindo": "o protagonista dirigindo; o objeto aparece no painel ou no banco",
}
EXPRESSOES = ["neutro", "feliz", "bravo", "assustado", "triste", "desconfiado"]
INTERNOS = {"cartao_contador", "ponteiro", "roda", "porta_van", "capo", "volante", "balanco", "faixa_predios", "morros", "lua", "rota_1", "rota_2"}
PAREDE = {"relogio", "quadro_avisos", "visor_peso", "botao_elevador", "gps", "gps_tela", "rota_1"}
EFEITOS = {"ondas_vibracao", "cheiro", "clarao", "zzz", "interrogacao", "olhos_no_escuro", "girando",
           "brilho_lanterna", "feixe_lanterna", "visto", "papel_voando"}
VEICULOS = {"van", "van_andando", "van_traseira", "carro"}
NO_CHAO = {"escada_madeira", "porta", "mesa", "cama", "cadeira", "geladeira", "elevador", "caixa", "pilha_caixas",
           "caixa_rompida", "caixa_sem_etiqueta", "casa_janela_acesa", "cerca", "vulto", "contorno_corpo"}
CASAS = {"fachada_casa", "janela"}  # ja tem casa e porta desenhadas
TEXTO_DE_INSTRUCAO = {"REVELAÇÃO", "REVELACAO", "PERGUNTA", "PERGUNTA FINAL", "VIRADA", "TEXTO", "SUSTO"}
AO_AR_LIVRE = {"fachada_casa", "rua_deserta", "rodovia", "estrada_lateral", "viaduto"}
FORA_DA_LISTA = {"cabine", "frente_van", "ceu_estrelado", "chao_estrada"}

def pecas(pasta):
    return sorted(n[:-5] for n in os.listdir(os.path.join(BIB, pasta)) if n.endswith(".json"))

def lugares():
    return [n for n in pecas("cenarios") if n not in FORA_DA_LISTA]

def objetos():
    return [n for n in pecas("objetos") if n not in INTERNOS]

class Planos:
    def __init__(self, motor):
        self.motor, self.cache = motor, {}

    def medida(self, nome):
        """(esquerda, topo, largura, altura) da peca em relacao a ancora"""
        if nome not in self.cache:
            previa = os.path.join(RAIZ, "out", "previas", "_medida.ppm")
            os.makedirs(os.path.dirname(previa), exist_ok=True)
            r = subprocess.run([self.motor, "peca", BIB, nome, previa], capture_output=True, text=True, errors="replace", timeout=60)
            m = re.search(r"largura (\d+) altura (\d+) x0 (-?\d+) y0 (-?\d+)", r.stdout)
            if not m:
                raise ValueError(f"nao consegui medir {nome}: {r.stderr.strip()[:100]}")
            w, h, x0, y0 = map(int, m.groups())
            ax, ay = json.loads(ler(os.path.join(BIB, nome + ".json"))).get("ancora", [0, 0])
            self.cache[nome] = (x0 - ax, y0 - ay, max(w, 1), max(h, 1))
        return self.cache[nome]

    def encaixa(self, nome, cx, base, larg, alt, maior=1.6, **extra):
        """o objeto inteiro dentro de uma caixa larg x alt apoiada em (cx, base)"""
        x0, y0, w, h = self.medida("objetos/" + nome)
        s = round(min(larg / w, alt / h, maior), 3)
        return {"peca": "objetos/" + nome, "em": [round(cx - (x0 + w / 2) * s), round(base - (y0 + h) * s)], "escala": s, **extra}

    def pequeno(self, nome):
        _, _, w, h = self.medida("objetos/" + nome)
        return nome not in NO_CHAO | PAREDE | EFEITOS | VEICULOS and max(w, h) <= 200

    def apoiado(self, nome, lugar, cx, **extra):
        """o objeto no lugar natural dele, do lado cx: parede, ar, chao, ou em cima de um movel"""
        if nome in PAREDE:
            return [self.encaixa(nome, cx, 430, 200, 190, **extra)]
        if nome in EFEITOS:
            return [self.encaixa(nome, cx, 640, 220, 260, 2.2, **extra)]
        _, _, _, h = self.medida("objetos/" + nome)
        if nome in VEICULOS:
            return [self.encaixa(nome, cx, 950, 300, 260, **extra)]
        if nome in NO_CHAO or h >= 170:
            return [self.encaixa(nome, cx, 945, 250, 430, **extra)]
        if lugar == "recepcao_hotel":  # o balcao ja esta no cenario
            return [self.encaixa(nome, 430, 690, 170, 170, 1.4, **extra)]
        mesa = self.encaixa("mesa", cx, 945, 250, 240)
        topo = 945 - round(self.medida("objetos/mesa")[3] * mesa["escala"])
        return [mesa, self.encaixa(nome, cx, topo + 6, 180, 200, 1.4, **extra)]

    def cena(self, plano, lugar, objeto, expressao, texto, genero, n):
        """uma cena do visual.json; n alterna o lado para cenas vizinhas nao sairem iguais"""
        boneco = "personagens/" + ("bia" if genero == "mulher" else "homem") + "_rig_"
        if plano == "dirigindo" or objeto in ("gps", "gps_tela"):  # o GPS so existe dentro do carro
            plano, lugar = "dirigindo", "cabine"
        elif lugar not in AO_AR_LIVRE and objeto in VEICULOS:
            objeto = None
        if lugar == "saguao_elevador" and objeto == "elevador":
            objeto = None  # a porta ja faz parte do cenario
        if lugar in CASAS and objeto in ("porta", "casa_janela_acesa"):
            objeto = None
        if plano in ("observa", "aponta", "pega", "segura", "destaque") and not objeto:
            plano = "parado"
        if plano in ("pega", "segura") and not self.pequeno(objeto):
            plano = "observa"

        esq = n % 2 == 0  # protagonista a esquerda, olhando para a direita
        if lugar == "recepcao_hotel":  # o balcao fica a direita: o protagonista nao para na frente dele
            esq = True
        x, outro = (150, 420) if esq else (426, 156)

        def ator(em, pose, expr=expressao, vista="34", **extra):
            it = {"peca": boneco + vista, "em": em, "pose": pose, "expressao": expr, **extra}
            if vista == "34" and not esq:
                it["espelhar"] = True
            return it

        def anda(x0, x1, dur, **extra):
            return ator([x0, 950], "andar", mov=[{"ini": 0, "dur": dur, "x": x1 - x0, "curva": "linear"}], **extra)

        postura = "susto_34" if expressao == "assustado" else "parado_34"
        camera, itens = "lado", []
        if plano == "ambiente":
            camera = "aproxima"
            if objeto in VEICULOS:
                itens = [self.encaixa(objeto, 200, 950, 340, 300, mov=[{"ini": 0, "dur": 3, "x": 180}])]
            elif objeto:
                itens = self.apoiado(objeto, lugar, 288)
        elif plano in ("entra", "sai"):
            if objeto:
                itens = self.apoiado(objeto, lugar, 440 if plano == "entra" else 140)
            esq = True
            itens.append(anda(-60, 190, 2.0) if plano == "entra" else anda(330, 660, 2.6))
        elif plano in ("observa", "aponta"):
            camera = "aproxima"
            pose = "apontar" if plano == "aponta" else postura
            itens = self.apoiado(objeto, lugar, outro) + [ator([x, 950], pose, respira=True)]
        elif plano == "pega":
            esq = True
            alvo = self.apoiado(objeto, lugar, 420)
            alvo[-1]["ate"] = 1.3
            itens = alvo + [anda(90, 250, 1.2, ate=1.3),
                            ator([250, 950], "segurar_34", segura="objetos/" + objeto, desde=1.3, respira=True)]
        elif plano == "segura":
            camera = "aproxima"
            itens = [ator([250 if esq else 326, 1180], "segurar_34", segura="objetos/" + objeto, escala=1.55, respira=True)]
        elif plano == "destaque":
            camera = "aproxima"
            if objeto in PAREDE | EFEITOS:
                itens = [self.encaixa(objeto, 288, 760, 420, 440, 2.6)]
            else:
                itens = [self.encaixa(objeto, 288, 920, 440, 560, 2.6)]
        elif plano == "presenca":
            camera = "afasta"
            coisa = objeto if objeto in ("vulto", "olhos_no_escuro") else "olhos_no_escuro"
            itens = [self.encaixa(coisa, outro, 940, 220, 520, 4.0, desde=0.5) if coisa == "vulto"
                     else self.encaixa(coisa, outro, 600, 170, 80, 2.2, desde=0.5),
                     ator([x, 950], [{"nome": "parado_34"}, {"nome": "susto_34", "ini": 0.7, "dur": 0.4}], "assustado")]
        elif plano == "susto":
            camera = "treme"
            itens = [ator([288, 1300], "susto", "assustado", "frente", escala=2.0)]
        elif plano == "dirigindo":
            esq = True
            if objeto in PAREDE | EFEITOS:
                itens = [self.encaixa(objeto, 405, 470, 170, 190)]
            elif objeto and objeto not in VEICULOS:
                itens = [self.encaixa(objeto, 455, 800, 170, 170, 1.4)]
            itens += [ator([205, 1140], "volante", escala=1.55, respira=True),
                      self.encaixa("volante", 315, 900, 250, 250, 1.35)]
        else:  # parado
            plano = "parado"
            camera = "afasta"
            if objeto:
                itens = self.apoiado(objeto, lugar, outro)
            itens.append(ator([x if objeto else (230 if esq else 346), 950], postura, respira=True))

        v = {"estilo": "noite", "camera": camera, "itens": [{"peca": "cenarios/" + lugar}] + itens}
        if texto and plano in ("susto", "destaque", "presenca", "ambiente"):
            v["impacto"] = [texto, 288, 250]
        return v

def monta(resposta, cenas, motor, citados=None):
    """transforma a escolha da IA no visual.json; erro pequeno e consertado, nao recusado"""
    if isinstance(resposta, dict):
        escolhas, genero, estilo = resposta.get("cenas"), resposta.get("protagonista"), resposta.get("estilo")
    else:
        escolhas, genero, estilo = resposta, None, None
    if not isinstance(escolhas, list) or len(escolhas) < len(cenas) / 2:
        raise ValueError(f"esperava uma lista com {len(cenas)} cenas")
    planos, existentes, onde = Planos(motor), set(objetos()), set(lugares())
    visual, lugar, sozinho = [], "quarto_noite", False
    for n in range(len(cenas)):
        e = escolhas[n] if n < len(escolhas) and isinstance(escolhas[n], dict) else {}
        nome = lambda chave: str(e.get(chave) or "").split("/")[-1]
        lugar = nome("lugar") if nome("lugar") in onde else lugar
        objeto = nome("objeto") if nome("objeto") in existentes else None
        if not objeto and citados and citados[n]:
            objeto = citados[n][0].split("/")[-1]  # a fala cita: tem que aparecer
        plano = e.get("plano") if e.get("plano") in PLANOS else ("observa" if objeto else "parado")
        if sozinho and plano in ("ambiente", "destaque"):  # o protagonista nao some duas cenas seguidas
            plano = "observa" if objeto else "parado"
        sozinho = plano in ("ambiente", "destaque")
        expressao = e.get("expressao") if e.get("expressao") in EXPRESSOES else "neutro"
        texto = str(e.get("texto") or "").strip().upper()
        texto = "" if texto.strip(".!?: ") in TEXTO_DE_INSTRUCAO else texto[:14]
        v = planos.cena(plano, lugar, objeto, expressao, texto, genero, n)
        if estilo == "dia":
            v["estilo"] = "dia"
        visual.append(v)
    return visual
