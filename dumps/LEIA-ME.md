# Dumps 93C66 - painel CG 160 (NS 07832)

| Arquivo | Origem | Display | CRC32 |
|---|---|---|---|
| chip2-original-42726km-trip1239.9.bin | EEPROM original do painel que funciona | 42726 km, trip 1239,9 | 3A9C9F06 |
| chip1-sucata-55089km-trip974.3.bin | EEPROM da placa destruida, lida no painel (in-circuit) | 55089 km, trip 974,3 | 339DF445 |

Formato: 512 bytes, x16, byte alto primeiro. Os sufixos -1/-2/-3 sao as leituras individuais (identicas).

## Mapa provisorio (so o chip 2; hipoteses marcadas com ?)
- 0x002-0x097: 15 blocos de 10 bytes (8 dados + 2 check). Byte baixo do check = complemento do XOR dos 8 bytes: confere nos 15. Byte alto: regra nao resolvida.
- 0x048: 1400,2000,6000,10000 e 0x052: 1625,2125,6125,10125 (limiares de RPM ?). 0x070/0x07A: 603,525,442,345,241,127 (niveis de combustivel em ADC ?)
- 0x09C-0x0DB: hodometro ?: 32 contadores em rodizio, palavras impares complementadas; 7 em 053D e 25 em 053A, em sequencia.
- 0x0DC-0x0E3: 2 registros (valor, check); 0x0E4-0x103: 8 registros (valor, check): byte baixo do check confere nos 10. Significado desconhecido.
- 0x104-0x113: desconhecido. 0x114, 0x11E, 0x128: mais 3 blocos de 10 bytes (check ok).
Previsao para o chip 1 (17 ou 18 palavras avancadas): CONFIRMADA, 18. A base prevista 06B9 nao apareceu literal: aparece 06B4 (codigo nao resolvido).

## Comparacao dos dois chips
- Diferencas fora de 0x09C-0x113: so 0x000, 0x11E, 0x120, 0x128, 0x12A e os checks 0x126/0x130. O resto da configuracao e identico.
- Palavras avancadas = (km mod 32) + 1 nos dois: 42726 -> 7, 55089 -> 18.
- Codigo da palavra (novo = km div 32, velho = 1 a menos): 0536->053A, 0537->053D, 06B8->06B3, 06B9->06B4. Os 12 bits altos sao iguais; so o nibble baixo e trocado. Regra nao resolvida.
- 0x0DC-0x103: 10 registros em rodizio ?: check com E no topo em 5 (chip 1) e 2 (chip 2).

## Checksum e trip (atualizacao)
- Byte baixo do check = complemento do XOR dos bytes. Byte alto = bit de paridade de cada byte (LSB primeiro, palavra em ordem baixo-alto).
- 0x104 (16 bits) = km no momento em que o trip foi zerado: 54115 (55089-974) e 41486 (42726-1240). Fracao: provavelmente 0x108/0x10A, nao decifrada.
- 0x10C-0x113: mesma forma com zeros: talvez segundo trip sem uso.
- 0x11E/0x120 e 0x128/0x12A: pares com diferenca fixa 25 e 26 nos dois chips (limiares com histerese ?).

## Confirmado com o farejador (2026-12-01, chip 1 no painel, trip zerado)
- 0x104-0x10B = registro do trip: km no reset (palavra), FF00, fracao no reset, check. Depois de zerar: D731 FF00 2B3E 11F3 (D731 = 55089, previsto).
- Fracao do km = valor/16384 (14 bits). Fracao atual = ultimo registro marcado E em 0x0DC-0x103 (chip 1: 0x0EC = 2B3E; chip 2: 0x0E0 = 27FF).
- Trip = (km + fracao atual/16384) - (km reset + fracao reset/16384): 974,349 e 1239,960; display 974,3 e 1239,9.
- 0x098/0x09A = valor + check: era 00FF/0000, passou a 01FF/0201 em algum momento depois do dump. Significado desconhecido.
- 0x098 = tela selecionada: 00FF = TOTAL, 01FF = TRIP (byte alto = modo, byte baixo FF constante ate agora); 0x09A = check. Gravado na hora da troca (troca TRIP->TOTAL vista em 2026-12-01 00:21:15).
- Testes 2026-12-01 (log testes-20261201-002229): 3 trocas de tela = 3 gravacoes imediatas em 0x098/0x09A. Zerar trip ja em 0: MCU le 0x104.. duas vezes e NAO regrava. Desligar sem rodar: nenhuma gravacao. Duas partidas (190 leituras cada).
- 2026-12-03: na passagem 55089 -> 55090 o MCU leu 0x0BE, gravou UMA palavra, 0x0C0 = 06B4 (antes 06B3), e releu 0x0C0 ~1 s depois. Hodometro = 32 palavras, endereco 0x09C + 2*(km mod 32), indices impares invertidos. Menos de 1 km fica na RAM.

## Hodometro decifrado (2026-12-03)
- Palavra i (0..31) em 0x09C + 2*i, indices impares invertidos. Valor = bloco (km // 32) com o ultimo digito hexadecimal trocado pela tabela:
  real 0 1 2 3 4 5 6 7 8 9 A B C D E F -> gravado 0 7 C B 6 1 A D 3 4 F 8 5 2 9 E (linear em XOR).
- Palavras 0..(km mod 32) tem o bloco novo; as demais, o anterior. Uma palavra gravada por km inteiro.
- Tabela confirmada nos 16 digitos: 7 blocos usados para monta-la (0536, 0537, 06B8-06BC) e 11 previsoes feitas antes da medicao, todas certas (06BB, 06BC e 06BD-06C5, inclusive o vai-um 06BF -> 06C0).
- `decodificar.py` le km, fracao, trip e tela de um dump. Confere os dois dumps: 55089 / 974,3 e 42726 / 1239,9.
- Calibracao: ~34030 pulsos por km no sinal VS (pino 17).
