"""Gera os SVGs desta pasta. Uso: python gerar.py"""
import os
from xml.sax.saxutils import escape

AQUI = os.path.dirname(os.path.abspath(__file__))
COR = dict(CS="#d9730d", CLK="#1f6feb", DI="#1a7f37", DO="#8250df", GND="#24292f", VCC="#cf222e")
PRETO, CINZA = "#24292f", "#57606a"


class S:
    def __init__(s, w, h, titulo, sub=""):
        s.w, s.h, s.o = w, h, []
        s.rect(0, 0, w, h, "#ffffff", "none")
        s.t(30, 42, titulo, 24, peso="bold")
        if sub:
            s.t(30, 68, sub, 15, CINZA)

    def rect(s, x, y, w, h, f="#fff", st=PRETO, r=0, sw=2):
        s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{st}" stroke-width="{sw}"/>')

    def circ(s, x, y, r, f=PRETO, st="none"):
        s.o.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}" stroke="{st}" stroke-width="2"/>')

    def t(s, x, y, txt, z=15, f=PRETO, a="start", peso="normal", rot=0):
        tr = f' transform="rotate({rot} {x} {y})"' if rot else ""
        s.o.append(f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" font-size="{z}" fill="{f}" text-anchor="{a}" font-weight="{peso}"{tr}>{escape(txt)}</text>')

    def fio(s, pts, cor, sw=4, dash="", halo=True):
        p = " ".join(f"{x},{y}" for x, y in pts)
        if halo:
            s.o.append(f'<polyline points="{p}" fill="none" stroke="#fff" stroke-width="{sw + 6}"/>')
        d = f' stroke-dasharray="{dash}"' if dash else ""
        s.o.append(f'<polyline points="{p}" fill="none" stroke="{cor}" stroke-width="{sw}" stroke-linejoin="round"{d}/>')

    def gnd(s, x, y):
        for i, l in enumerate((14, 9, 4)):
            s.fio([(x - l, y + 6 * i), (x + l, y + 6 * i)], PRETO, 3, halo=False)

    def res(s, x, y, txt, vert=False):
        w, h = (22, 40) if vert else (70, 30)
        s.rect(x - w / 2, y - h / 2, w, h, "#fff8e1")
        if vert:
            s.t(x + 20, y + 5, txt, 14, peso="bold")
        else:
            s.t(x, y + 5, txt, 14, a="middle", peso="bold")

    def salva(s, nome):
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}">\n' + "\n".join(s.o) + "\n</svg>\n"
        with open(os.path.join(AQUI, nome), "w", encoding="utf-8", newline="\n") as f:
            f.write(svg)


def eeprom(d, x, y):
    """Texto de pe, bolinha embaixo a esquerda. Devolve {pino: ponta}."""
    d.rect(x, y, 260, 130, "#2b2f36", "#111", 8)
    d.t(x + 130, y + 58, "D195", 24, "#e6e6e6", "middle", "bold")
    d.t(x + 130, y + 90, "C66", 24, "#e6e6e6", "middle", "bold")
    d.circ(x + 22, y + 108, 8, "#e6e6e6")
    pos = {}
    for i in range(4):
        px = x + 40 + i * 60
        d.rect(px - 8, y + 130, 16, 24, "#c9d1d9")
        d.rect(px - 8, y - 24, 16, 24, "#c9d1d9")
        pos[i + 1], pos[8 - i] = (px, y + 154), (px, y - 24)
    return pos


def pico(d, x, y, usados, n=10):
    esq = ["GP0", "GP1", "GND", "GP2", "GP3", "GP4", "GP5", "GND", "GP6", "GP7"]
    dir_ = ["VBUS", "VSYS", "GND", "3V3_EN", "3V3 OUT", "ADC_VREF", "GP28", "GND", "GP27", "GP26"]
    h = n * 30 + 40
    d.rect(x, y, 260, h, "#1b6e3c", "#0b3d20", 10)
    d.rect(x + 95, y - 18, 70, 34, "#c9d1d9", CINZA, 4)
    d.t(x + 130, y + 5, "USB", 14, a="middle", peso="bold")
    d.t(x + 130, y + h - 10, "Raspberry Pi Pico visto de cima", 12, "#d0f0dc", "middle")
    pos = {}
    for i in range(n):
        yy = y + 36 + i * 30
        for lado, num, nome in ((0, i + 1, esq[i]), (1, 40 - i, dir_[i])):
            px = x + 12 if lado == 0 else x + 248
            u, proib = num in usados, num in (39, 40)
            d.circ(px, yy, 9, "#ffd866" if u else ("#cf222e" if proib else "#9fb8a8"), "#0b3d20")
            d.t(px + (17 if lado == 0 else -17), yy + 5, f"{num}  {nome}" if lado == 0 else f"{nome}  {num}", 13,
                "#fff" if u else "#b7d6c4", "start" if lado == 0 else "end", "bold" if u else "normal")
            pos[num] = (px, yy)
    return pos


# 1. EEPROM ---------------------------------------------------------------
d = S(760, 440, "EEPROM 93C66: pinos e orientação", "Com o texto de pé, a bolinha do pino 1 fica embaixo, à esquerda")
p = eeprom(d, 250, 170)
for n, s in {1: "CS", 2: "CLK", 3: "DI", 4: "DO"}.items():
    d.t(p[n][0], p[n][1] + 24, str(n), 18, a="middle", peso="bold")
    d.t(p[n][0], p[n][1] + 46, s, 16, COR[s], "middle", "bold")
for n, s in {8: "VCC", 7: "–", 6: "–", 5: "GND"}.items():
    d.t(p[n][0], p[n][1] - 30, str(n), 18, a="middle", peso="bold")
    d.t(p[n][0], p[n][1] - 9, s, 16, COR.get(s, CINZA), "middle", "bold")
d.t(30, 412, "Pinos 6 e 7: não ligar ao Pico. VCC com o painel ligado: 5 V. Leitura fora da placa: 3,3 V.", 15)
d.salva("1-eeprom-pinos.svg")

# 2. Leitor ---------------------------------------------------------------
d = S(1060, 740, "Leitor: EEPROM fora da placa", "Firmware leitor-93c66. Nunca usar com o painel energizado")
p = eeprom(d, 80, 170)
k = pico(d, 620, 330, {4, 5, 6, 7, 8, 36})
for n, s, alvo in ((4, "DO", 7), (3, "DI", 6), (2, "CLK", 5), (1, "CS", 4)):
    d.fio([p[n], (p[n][0], k[alvo][1]), k[alvo]], COR[s])
    d.t(540, k[alvo][1] - 7, s, 13, COR[s], "end", "bold")
d.fio([p[5], (p[5][0], 110), (580, 110), (580, k[8][1]), k[8]], COR["GND"])
d.fio([p[8], (p[8][0], 90), (960, 90), (960, k[36][1]), k[36]], COR["VCC"])
for n, s in {5: "5 GND", 8: "8 VCC"}.items():
    d.t(p[n][0] + 12, 138, s, 14, COR[s[2:]], peso="bold")
for n, s in {1: "1", 2: "2", 3: "3", 4: "4"}.items():
    d.t(p[n][0] + 10, p[n][1] + 18, s, 14, peso="bold")
d.t(915, k[36][1] - 10, "3V3", 13, COR["VCC"], "middle", "bold")
d.t(30, 600, "Amarelo: pinos usados", 14)
d.t(30, 624, "Vermelho: VBUS e VSYS, nunca ligar", 14, COR["VCC"])
d.t(30, 648, "Opcional: 330 Ω a 1 kΩ em série em CS, CLK, DI e DO", 14)
d.salva("2-ligacao-leitor.svg")

# 3. Farejador ------------------------------------------------------------
d = S(1040, 720, "Farejador: EEPROM no painel ligado (5 V)", "Firmware farejador-93c66. Um divisor por sinal; o Pico só escuta")
d.rect(60, 120, 180, 530, "#2b2f36", "#111", 8)
d.t(150, 150, "EEPROM", 18, "#fff", "middle", "bold")
d.t(150, 172, "na placa do painel", 13, "#c9d1d9", "middle")
d.rect(800, 120, 180, 530, "#1b6e3c", "#0b3d20", 8)
d.t(890, 150, "Pico", 18, "#fff", "middle", "bold")
d.t(890, 172, "pino físico (GPIO)", 13, "#d0f0dc", "middle")
for i, (n, s, pk, gp) in enumerate(((1, "CS", 4, "GP2"), (2, "CLK", 5, "GP3"), (3, "DI", 6, "GP4"), (4, "DO", 7, "GP5"))):
    y = 215 + i * 92
    d.fio([(240, y), (800, y)], COR[s])
    d.res(420, y, "10k")
    d.fio([(610, y), (610, y + 62)], PRETO, 3, halo=False)
    d.res(610, y + 34, "20k", True)
    d.gnd(610, y + 62)
    d.circ(610, y, 6, COR[s])
    d.t(225, y + 6, f"{n}  {s}", 18, "#fff", "end", "bold")
    d.t(815, y + 6, f"{pk}  ({gp})", 18, "#fff", peso="bold")
    d.t(275, y - 10, "5 V", 13, CINZA)
    d.t(765, y - 10, "~3,3 V", 13, CINZA, "end")
y = 590
d.fio([(240, y), (800, y)], COR["GND"])
d.t(225, y + 6, "5  GND", 18, "#fff", "end", "bold")
d.t(815, y + 6, "8  (GND)", 18, "#fff", peso="bold")
y = 630
d.fio([(240, y), (330, y)], COR["VCC"], dash="8 6")
d.t(225, y + 6, "8  VCC", 18, "#fff", "end", "bold")
d.t(342, y + 6, "✕  não ligar ao Pico (isolar a ponta)", 15, COR["VCC"], peso="bold")
d.t(60, 692, "Ordem: USB do Pico primeiro, painel depois. Para desligar: painel primeiro, USB depois.", 15, peso="bold")
d.salva("3-ligacao-farejador.svg")

# 4. Conector -------------------------------------------------------------
d = S(1040, 800, "Conector do painel (CN1), lado das soldas", "LCD para cima. Numeração por posição; não use o “20” gravado no plástico")
E = ["sem função", "RPM", "boia de combustível", "sinal VS (velocidade)", "ALC (−)", "neutro (−)", "seta (12 V)", "seta (12 V)", "farol alto (medir antes)", "luz da injeção (−)"]
R = ["sem fio no chicote"] * 6 + ["GND", "alimentação do sensor VS (saída)", "+12 V pós-chave", "+12 V bateria"]
d.t(525, 108, "▲ lado do LCD", 15, CINZA, "middle")
d.t(60, 138, "borda da placa", 14, CINZA)
d.t(980, 138, "lado dos capacitores", 14, CINZA, "end")
d.rect(430, 125, 190, 600, "#e6f4ea", "#1b6e3c", 12)
DEST = {2: "#cf222e", 4: PRETO, 17: "#bf8700"}
for i in range(10):
    for x, y, n, txt, a, tx in ((480, 160 + i * 55, 20 - i, E[i], "end", 415), (570, 180 + i * 55, 10 - i, R[i], "start", 635)):
        c = DEST.get(n, "#8c959f")
        d.circ(x, y, 20, c)
        d.t(x, y + 6, str(n), 16, "#fff", "middle", "bold")
        d.t(tx, y + 6, txt, 16, DEST.get(n, PRETO), a, "bold" if n in DEST else "normal")
d.t(60, 752, "Vermelho e preto: usados na bancada (2 = +12 V, 4 = GND). Amarelo: 17, sinal de velocidade (ligado ao BC639; 5 V em aberto).", 15)
d.t(60, 778, "As demais funções vêm de PDF de terceiros e ainda não foram medidas. Não alimentar o pino 3.", 15)
d.salva("4-conector-painel.svg")

# 5. MCU: RESET -----------------------------------------------------------
d = S(900, 560, "MCU µPD78F0838: onde fica o RESET", "Texto de pé. Pinagem: manual R01UH0009EJ0300, pág. 22. Posições ainda não medidas na placa")
d.rect(230, 110, 440, 290, "#2b2f36", "#111", 10)
d.t(450, 230, "D78F0838", 30, "#e6e6e6", "middle", "bold")
d.t(450, 268, "C10 … MALAYSIA", 20, "#c9d1d9", "middle")
d.circ(262, 368, 15, "#2b2f36", "#e6e6e6")
d.circ(262, 368, 7, "#e6e6e6")
d.t(288, 374, "pino 1", 15, "#e6e6e6")
D = {12: "#cf222e", 15: CINZA, 16: CINZA, 17: CINZA, 18: CINZA, 19: PRETO, 20: "#d9730d"}
for i in range(1, 21):
    x = 242 + (i - 1) * 21.5
    d.rect(x, 400, 10, 26, D.get(i, "#c9d1d9"), CINZA, 0, 1)
    if i == 1 or i in D:
        d.t(x + 5, 444, str(i), 13, a="middle", peso="bold")
d.t(230, 480, "12 = RESET (ativo em nível baixo)", 16, "#cf222e", peso="bold")
d.t(230, 506, "15 = FLMD0 · 16 = X2 · 17 = X1 · 18 = REGC", 16)
d.t(230, 532, "19 = VSS (GND) · 20 = VDD", 16)
d.t(450, 98, "41–60", 13, CINZA, "middle")
d.t(220, 260, "61–80", 13, CINZA, "end")
d.t(680, 260, "21–40", 13, CINZA)
d.salva("5-mcu-reset.svg")

# 6. Pulsos (planejado) ---------------------------------------------------
d = S(900, 480, "Gerador de pulsos de velocidade", "Montado com BC639. Pino 17 em aberto: 5 V (pull-up do painel)")
d.rect(50, 170, 180, 200, "#1b6e3c", "#0b3d20", 8)
d.t(140, 205, "Pico", 18, "#fff", "middle", "bold")
d.t(215, 246, "20  (GP15)", 16, "#fff", "end", "bold")
d.t(215, 346, "GND", 16, "#fff", "end", "bold")
d.rect(690, 110, 170, 260, "#e6f4ea", "#1b6e3c", 8)
d.t(775, 140, "Painel (CN1)", 17, a="middle", peso="bold")
d.t(705, 176, "17  sinal VS", 16, "#9a6700", peso="bold")
d.t(705, 346, "4  GND", 16, peso="bold")
d.circ(490, 240, 48, "#fff", PRETO)
d.fio([(230, 240), (470, 240)], "#d9730d", halo=False)
d.res(350, 240, "1k")
d.fio([(470, 212), (470, 268)], PRETO, 5, halo=False)
d.fio([(470, 228), (510, 200), (510, 170), (690, 170)], "#bf8700", halo=False)
d.fio([(470, 252), (510, 280), (510, 340)], PRETO, halo=False)
d.o.append(f'<polygon points="510,280 494,276 503,264" fill="{PRETO}"/>')
d.fio([(230, 340), (690, 340)], PRETO, halo=False)
d.circ(510, 340, 6)
d.t(548, 246, "NPN (BC639)", 15)
d.t(420, 228, "B", 14, peso="bold")
d.t(490, 162, "C", 14, peso="bold")
d.t(522, 318, "E", 14, peso="bold")
d.t(50, 430, "O firmware para sozinho no limite de pulsos. Confira a pinagem do seu transistor.", 15)
d.salva("6-pulsos-pino-17.svg")

# 7. Chicote: sinais e cores ----------------------------------------------
CF = dict(BR="#f6f8fa", VD="#2da44e", RS="#e85aad", VC="#a4d037", VM="#cf222e", AZ="#1f6feb", AC="#8fd3e8", LR="#f0883e", PT="#24292f", AM="#f2d024")
NOME = dict(BR="branco", VD="verde", RS="rosa", VC="verde-claro", VM="vermelho", AZ="azul", AC="azul-claro", LR="laranja", PT="preto", AM="amarelo")
LIN = [(1, "BATT BACK UP", "12 V da bateria", "VM/BR"), (2, "IGN", "12 V pós-chave", "PT"), (3, "SP SENSOR IGN", "alimenta o sensor VS", "BR/VD"),
       (4, "GND", "terra", "VD"), (11, "FI WARN", "luz da injeção", "BR/AZ"), (12, "HIGH BEAM", "farol alto", "AZ"),
       ("13/14", "WINKER R", "seta direita", "AC"), ("13/14", "WINKER L", "seta esquerda", "LR"), (15, "NEUTRAL", "neutro", "VC/VM"),
       (16, "ALC", "indicador ALC", "RS/AM"), (17, "SP PULSE", "pulsos de velocidade", "RS"), (18, "FUEL UNIT", "boia", "AM/BR"), (19, "TACHO", "RPM (da ECM)", "AZ/VM")]
d = S(1000, 690, "Chicote do painel: sinais e cores", "Redesenhado do diagrama elétrico CG 160 Fan ESDi / Titan EX (2015). Pino: PDF de pinagem Titan 2017 / Fan 2018")
for x, c in ((50, "Pino"), (130, "Sinal no diagrama"), (340, "Função"), (580, "Fio"), (740, "Cor (principal/listra)")):
    d.t(x, 112, c, 15, CINZA, peso="bold")
for i, (n, s, fn, c) in enumerate(LIN):
    y = 146 + i * 38
    if i % 2 == 0:
        d.rect(40, y - 24, 920, 36, "#f6f8fa", "none")
    cs = c.split("/")
    d.t(50, y, str(n), 16, peso="bold")
    d.t(130, y, s, 16, peso="bold")
    d.t(340, y, fn, 16)
    d.rect(580, y - 13, 130, 14, CF[cs[0]], PRETO, 3, 1)
    if len(cs) == 2:
        for j in range(5):
            d.rect(588 + j * 25, y - 9, 14, 6, CF[cs[1]], PRETO, 0, 0.5)
    d.t(740, y, c + "  " + "/".join(NOME[q] for q in cs), 15)
d.t(50, 662, "Associação pino × cor feita pela função. Ainda não medida no chicote; a ordem no diagrama não indica a posição física.", 14)
d.salva("7-chicote-sinais-e-cores.svg")

# 8. MCU: pinagem completa ------------------------------------------------
P = {}
P.update(zip(range(1, 21), "SMVSS,SMVDD,P94/SEG36,P95/SEG37,P96/SEG38,P97/SEG39,P73/SGO/BUZ,P72/SGOA/PCL,P120/EXLVI,P71/<TxD60>,P70/<RxD60>,RESET,P124/XT2,P123/XT1,FLMD0,P122/X2/OCD0B,P121/X1/OCD0A,REGC,VSS/EVSS,VDD/EVDD".split(",")))
P.update(zip(range(21, 41), "P60/SCL0,P61/SDA0,P10/SCK10/TxD61,P11/SI10/RxD61,P12/SO10,P17/INTP0,P77/SSI11,P76/SO11,P75/SI11,P74/SCK11,P13/SEG23/TxD60,P14/SEG22/RxD60,P15/SEG21,P16/SEG20,P07/SEG19,P06/SEG18,P05/SEG17,P04/SEG16,P03/SEG15,P02/SEG14".split(",")))
P.update(zip(range(41, 61), "P01/SEG13,P00/SEG12,P37/SEG11,P36/SEG10,P35/SEG9,P34/SEG8,P33/SEG7,P32/SEG6/OCD1B,P31/SEG5/OCD1A,P30/SEG4,SEG3,SEG2,SEG1,SEG0,COM3,COM2,COM1,COM0,AVREF,AVSS".split(",")))
P.update(zip(range(61, 81), "P27/ANI7,P26/ANI6,P25/ANI5,P24/ANI4,P23/ANI3,P22/ANI2,P21/ANI1,P20/ANI0,P80/SEG24,P81/SEG25,P82/SEG26,P83/SEG27,P84/SEG28,P85/SEG29,P86/SEG30,P87/SEG31,P90/SEG32,P91/SEG33,P92/SEG34,P93/SEG35".split(",")))
assert len(P) == 80
d = S(1060, 1080, "MCU µPD78F0838: pinagem (LQFP-80)", "Redesenhado do manual R01UH0009EJ0300 Rev. 3.00, pág. 22; funções alternativas resumidas")
X0, Y0, PASSO = 250, 300, 27
L = 20 * PASSO + 20
d.rect(X0, Y0, L, L, "#2b2f36", "#111", 8)
d.circ(X0 + 34, Y0 + 34, 12, "#2b2f36", "#e6e6e6")
d.t(X0 + L / 2, Y0 + L / 2, "µPD78F0838", 30, "#e6e6e6", "middle", "bold")
d.t(X0 + L / 2, Y0 + L / 2 + 34, "vista de cima, pino 1 no alto à esquerda", 15, "#c9d1d9", "middle")
CP = {12: "#cf222e", 15: "#8250df", 18: "#9a6700", 19: PRETO, 20: "#d9730d"}
for i in range(20):
    q = 10 + PASSO / 2 + i * PASSO
    for n, x, y, rot, a, nx, ny in ((1 + i, X0 - 10, Y0 + q + 5, 0, "end", X0 + 8, Y0 + q + 4),
                                    (21 + i, X0 + q + 5, Y0 + L + 10, -90, "end", X0 + q, Y0 + L - 8),
                                    (60 - i, X0 + L + 10, Y0 + q + 5, 0, "start", X0 + L - 8, Y0 + q + 4),
                                    (80 - i, X0 + q + 5, Y0 - 10, -90, "start", X0 + q, Y0 + 16)):
        d.t(x, y, P[n], 13, CP.get(n, PRETO), a, "bold" if n in CP else "normal", rot)
        anc = {0: "start", 1: "middle", 2: "end", 3: "middle"}[(n - 1) // 20]
        d.t(nx, ny, str(n), 11, "#ffd866" if n in CP else "#e6e6e6", anc)
d.t(30, 1056, "Destacados: 12 RESET (ativo baixo), 15 FLMD0, 18 REGC, 19 VSS, 20 VDD.", 15)
d.salva("8-mcu-pinagem.svg")

# 9. Boia -----------------------------------------------------------------
d = S(760, 330, "Boia de combustível", "Valores do manual de serviços CG 160 (2015), pág. 4-41; conexão A – B do sensor")
for x, rot, val, f in ((90, "CHEIO", "7 – 9 Ω", 1.0), (430, "VAZIO", "267 – 273 Ω", 0.12)):
    d.rect(x, 110, 70, 150, "#f6f8fa", PRETO, 6)
    h = 142 * f
    d.rect(x + 4, 256 - h, 62, h, "#f0883e", "none", 3)
    d.t(x + 95, 170, rot, 20, peso="bold")
    d.t(x + 95, 202, val, 22, "#1f6feb", peso="bold")
d.t(30, 306, "No simulador: resistência variável do pino 18 (AM/BR) ao GND. Ainda não testado no painel.", 15)
d.salva("9-boia-combustivel.svg")
