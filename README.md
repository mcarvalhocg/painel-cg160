# Painel Honda CG 160 (Nippon Seiki 07832): estudo de bancada

**Em desenvolvimento.** Estudo da arquitetura do painel e da EEPROM 93C66, com duas peças de sucata, como base para um futuro simulador de testes. O simulador deve validar o painel **sem deixar no hodômetro quilometragem que a moto não rodou**. O projeto não tem firmware que grave na EEPROM.

## Conteúdo

| Pasta | O que é |
|---|---|
| `leitor-93c66/` | Leitor da 93C66 com Raspberry Pi Pico (somente leitura), `.uf2` e script de captura |
| `farejador-93c66/` | Farejador passivo do barramento e gerador de pulsos de velocidade; `teste.c` testa o decodificador no PC |
| `farejador-93c66/capturas/` | Logs obtidos com o painel ligado |
| `farejador-93c66/pulsos.ps1`, `rodar-km.ps1` | Gera pulsos de velocidade e registra o barramento |
| `dumps/` | Dumps das duas EEPROMs e mapa da memória (`dumps/LEIA-ME.md`) |
| `dumps/decodificar.py`, `verificar.py` | Leem km/trip/tela de um dump e conferem a integridade dos checksums (somente leitura) |
| `ilustracoes/` | Desenhos das ligações, dos pinos e dos dados extraídos dos PDFs ([ver](ilustracoes/LEIA-ME.md)) |

Ficam fora do repositório: fotos, manual de serviços, diagramas, pinagem em PDF e manual do MCU (R01UH0009EJ0300, Renesas 78K0/Dx2).

## Hardware
- MCU Renesas µPD78F0838 (78K0/DF2, 24 KB de flash). O protocolo de gravação da flash não tem comando de leitura.
- EEPROM 93C66 em x16, pinos: 1 CS, 2 CLK, 3 DI, 4 DO, 5 GND, 8 VCC. **5 V com o painel ligado.**
- Conector de 20 pinos (pinagem de terceiros; só os pinos 2 e 4 foram comprovados na bancada): 1 bateria, 2 12 V pós-chave, 3 alimentação do sensor VS (saída), 4 GND, 11 injeção, 12 farol alto, 13 e 14 setas, 15 neutro, 16 ALC, 17 sinal VS, 18 boia, 19 RPM.

## Situação

| Item | Estado |
|---|---|
| Checksum dos blocos e dos registros | decifrado (falta o marcador `E` dos 10 registros) |
| Trip (`0x104`) e fração de km (valor / 16384) | decifrados |
| Tela TOTAL/TRIP (`0x098`) | decifrada; gravada a cada troca |
| Hodômetro (`0x09C`–`0x0DB`) | **decifrado**: 1 palavra por km, código confirmado nos 16 dígitos por 11 previsões (`dumps/decodificar.py`) |
| Gravação com o painel parado | só a troca de tela gravou; ligar e desligar não gravaram |
| Gravação com distância | observada: só ao completar cada km; abaixo de 1 km fica na RAM e se perde ao desligar (pino 1 solto) |
| Calibração | ~34.030 pulsos por km no pino 17 (BC639 + gerador no GP15) |

## Segurança elétrica
- O firmware **leitor** aciona CS, CLK e DI. **Nunca** o ligue ao painel energizado.
- O **farejador** exige divisor em cada sinal (10k em série, 20k ao GND). O VCC da EEPROM não vai ao Pico.
- Ligue o USB antes do painel e desligue na ordem inversa.
- Leia a EEPROM fora da placa, ou com o MCU em RESET.

## Compilar
`bash build.sh` em cada pasta de firmware (ARM GCC, CMake, Ninja e pico-sdk em `~/tools/pico`). Teste do decodificador: `gcc -O1 -Wall -o teste teste.c && ./teste`.
