"""Verificador de integridade (SOMENTE LEITURA) de um dump 93C66 do painel CG 160.
Confere os checksums dos blocos de configuracao e dos registros:
  - byte baixo = complemento (XOR 0xFF) do XOR de todos os bytes de dados;
  - byte alto  = bits de paridade, um por byte de dado (LSB = primeiro byte, ordem baixo->alto da palavra).
Nao gera nem altera nada; nao calcula a codificacao de nenhum valor de quilometragem.

Uso: python verificar.py arquivo.bin [arquivo2.bin ...]
Saida: OK por regiao, ou lista dos enderecos com checksum inconsistente.
"""
import sys

# Blocos de 8 bytes de dados + 2 de checksum: inicio de cada um.
BLOCOS = [0x002 + 10 * i for i in range(15)] + [0x114, 0x11E, 0x128]
# Registros de 1 palavra (valor) + 1 palavra (checksum): anel da fracao.
REGISTROS = list(range(0x0DC, 0x104, 4))
# Registro do trip: 6 bytes de dados (km, FF00, fracao) + checksum em 0x10A.
TRIP = 0x104
# A tela em 0x098 (valor) + 0x09A (checksum) usa a mesma regra, com 1 byte de dado util.
TELA = 0x098


def paridade(x):
    return bin(x).count("1") & 1


def xor_baixo(dados):
    """Byte baixo do checksum: XOR de todos os bytes, complementado."""
    x = 0
    for b in dados:
        x ^= b
    return x ^ 0xFF


def paridade_alto(dados):
    """Byte alto do checksum dos blocos: paridade por byte, com os bytes
    trocados aos pares (bit0 <- byte 1, bit1 <- byte 0, bit2 <- byte 3, ...).
    Observado nos dois dumps reais; so se aplica a blocos de tamanho par."""
    alto = 0
    for i in range(len(dados)):
        alto |= paridade(dados[i ^ 1]) << i
    return alto


def verificar(b):
    falhas = []
    # Tela (0x098): 2 bytes de dado + checksum; mesma regra dos blocos.
    for nome, s, n in [("tela", TELA, 2), ("trip", TRIP, 6)] + [("bloco", s, 8) for s in BLOCOS]:
        dados = b[s:s + n]
        gr = b[s + n] << 8 | b[s + n + 1]
        esp = (paridade_alto(dados) << 8) | xor_baixo(dados)
        if esp != gr:
            falhas.append((nome, s, esp, gr))
    # Registros (valor + checksum): byte baixo = XOR-complemento;
    # 2 bits altos do byte alto = marcador de rodizio (11 ativo / 00 antigo).
    for s in REGISTROS:
        dados = b[s:s + 2]
        gr = b[s + 2] << 8 | b[s + 3]
        if (gr & 0xFF) != xor_baixo(dados):
            falhas.append(("registro-baixo", s, xor_baixo(dados), gr & 0xFF))
        if (gr >> 14) not in (0b11, 0b00):
            falhas.append(("registro-marcador", s, 0, gr >> 8))
    return falhas


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    rc = 0
    for arq in sys.argv[1:]:
        b = open(arq, "rb").read()
        if len(b) < 0x132:
            print(f"{arq}: curto demais ({len(b)} bytes)")
            rc = 2
            continue
        falhas = verificar(b)
        if not falhas:
            print(f"{arq}: OK ({len(BLOCOS)} blocos, {len(REGISTROS)} registros, tela)")
        else:
            rc = 1
            print(f"{arq}: {len(falhas)} inconsistencia(s):")
            for tipo, a, esp, gr in falhas:
                print(f"  {tipo} 0x{a:03X}: checksum gravado {gr:04X}, esperado {esp:04X}")
    sys.exit(rc)
