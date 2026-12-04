"""Le o hodometro e o trip de um dump 93C66 (x16, byte alto primeiro) do painel CG 160.
Uso: python decodificar.py arquivo.bin [arquivo2.bin ...]
Somente leitura: este script nao gera nem altera dumps.
"""
import sys

# Ultimo digito hexadecimal do bloco (km // 32), como gravado na EEPROM.
# Confirmado nos 16 digitos em 2026-12-03 com o farejador (11 previsoes cegas certas). Regra linear em XOR.
GRAVADO = [0x0, 0x7, 0xC, 0xB, 0x6, 0x1, 0xA, 0xD, 0x3, 0x4, 0xF, 0x8, 0x5, 0x2, 0x9, 0xE]
REAL = {g: r for r, g in enumerate(GRAVADO)}


def palavra(b, a):
    return b[a] << 8 | b[a + 1]


def bloco(w):
    return (w & 0xFFF0) | REAL[w & 0xF]


def ler(b):
    ws = [palavra(b, 0x9C + 2 * i) ^ (0xFFFF if i & 1 else 0) for i in range(32)]
    blocos = [bloco(w) for w in ws]
    novo = max(blocos)
    # palavras 0..r tem o bloco novo; r+1..31 ainda tem o anterior
    r = max(i for i, x in enumerate(blocos) if x == novo)
    ok = all(x == novo for x in blocos[:r + 1]) and all(x == novo - 1 for x in blocos[r + 1:])
    km = novo * 32 + r
    # fracao: registro mais recente marcado com E no topo do check (0x0DC..0x103)
    recs = [(palavra(b, a), palavra(b, a + 2)) for a in range(0xDC, 0x104, 4)]
    marc = [i for i, (_, c) in enumerate(recs) if c >> 12 == 0xE]
    frac = recs[marc[-1]][0] / 16384 if marc else 0.0
    trip = (km + frac) - (palavra(b, 0x104) + palavra(b, 0x108) / 16384)
    tela = "TRIP" if palavra(b, 0x098) >> 8 == 1 else "TOTAL"
    return km, ok, frac, trip, tela


if __name__ == "__main__":
    for arq in sys.argv[1:]:
        km, ok, frac, trip, tela = ler(open(arq, "rb").read())
        trip_display = int(trip * 10 + 1e-9) / 10  # o painel trunca, nao arredonda
        print(f"{arq}: km {km}{'' if ok else ' (rodizio inconsistente!)'}  fracao {frac:.3f}  trip {trip_display:.1f} ({trip:.3f})  tela {tela}")
