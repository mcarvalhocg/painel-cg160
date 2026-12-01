# Leitor 93Cxx com Raspberry Pi Pico (painel µPD78F0838)

Somente leitura: o firmware não tem comando de escrita nem de apagamento.

## Gravar o firmware
Segure BOOTSEL e conecte o Pico ao USB. Arraste `uf2/leitor-93c66.uf2` para o drive RPI-RP2.
Para recompilar: `bash build.sh`.

## Ligações

| Pico            | EEPROM 93C66 (MSOP/SOIC-8) | Observação                    |
|-----------------|----------------------------|-------------------------------|
| GP2 (pino 4)    | 1 CS                       | 470 Ω em série (opcional)     |
| GP3 (pino 5)    | 2 CLK                      | 470 Ω em série (opcional)     |
| GP4 (pino 6)    | 3 DI                       | 470 Ω em série (opcional)     |
| GP5 (pino 7)    | 4 DO                       | 470 Ω em série (opcional)     |
| GND (pino 3/8)  | 5 GND                      |                               |
| (nao ligar)     | 6 ORG ou TEST              | o Pico nao dirige este pino   |
| —               | 7 NC/DU                    | deixar solto                  |
| 3V3 OUT (36)    | 8 VCC                      | **nunca VBUS/5 V**            |
| GP7 (pino 10)   | RESET do MCU (opcional)    | só na leitura na placa        |

O pino 1 do chip fica ao lado da bolinha ou do chanfro.

## Ler
```
powershell -ExecutionPolicy Bypass -File ler-eeprom.ps1 -Porta COM5 -Chip 66 -Org 16 -Vezes 3
```
O script gera `dump-93c66-1..3.bin` e, se os 3 CRC32 baterem, `dump-93c66.bin`.

Também dá para usar um terminal serial qualquer: `info`, `d`, `org 16`, `swap 1`, `rst 1`.

- O pino 6 pode ser ORG ou TEST conforme o fabricante. Antes de dessoldar, meca onde ele vai.
  Padrao: x16. Fora da placa, so use `-Org 8` se a placa ligava o pino 6 ao GND e o chip tiver ORG confirmado (ligue-o ao GND no adaptador).
- **x16:** o dump sai com o byte alto primeiro. Alguns programadores (CH341A/AsProgrammer) salvam invertido; use `swap 1` para igualar.
