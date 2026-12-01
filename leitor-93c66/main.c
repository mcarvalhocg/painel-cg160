// Leitor de EEPROM Microwire 93Cxx (93C46/56/66/76/86) para Raspberry Pi Pico.
// SOMENTE LEITURA: o firmware nao implementa nenhum comando de escrita/apagamento.
//
// Ligacoes (lado Pico -> EEPROM SOIC/MSOP-8):
//   GP2  -> pino 1 CS
//   GP3  -> pino 2 CLK
//   GP4  -> pino 3 DI   (dado Pico -> EEPROM)
//   GP5  <- pino 4 DO   (dado EEPROM -> Pico)
//   GND  -> pino 5 GND
//   GP6 <-> pino 6 ORG  (opcional, so leitura do nivel; deixar solto por padrao)
//   3V3  -> pino 8 VCC  (pino 36 do Pico, 3V3 OUT)
//   GP7  -> RESET do MCU (opcional; comando "rst" puxa para GND)
// Recomenda-se resistor de 330R-1k em serie em CS/CLK/DI/DO.
//
// Comandos (terminal serial USB, 115200, fim de linha CR ou LF):
//   ?            ajuda
//   info         mostra configuracao atual e nivel do pino ORG
//   chip 46|56|66|76|86   escolhe o modelo (padrao 66)
//   org auto|8|16         auto = le o pino ORG; 8/16 = fixa o protocolo (GP6 nunca e dirigido; padrao 16)
//   swap 0|1     no modo x16, ordem dos bytes no dump (0 = byte alto primeiro)
//   rst 0|1      1 = segura RESET do MCU em GND (GP7), 0 = solta
//   d            dump em hex (16 bytes/linha) + CRC32
//   khz N        clock em kHz (10..500, padrao 100)

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <ctype.h>
#include "pico/stdlib.h"

#define PIN_CS   2
#define PIN_CLK  3
#define PIN_DI   4
#define PIN_DO   5
#define PIN_ORG  6
#define PIN_RST  7
#define PIN_LED  25

static int chip = 66;          // 46,56,66,76,86
static int org_mode = 16;      // 0 = auto, 8, 16
static int swap16 = 0;
static uint32_t half_us = 5;   // meio periodo do clock

static uint32_t chip_bytes(void) {
    switch (chip) {
        case 46: return 128;
        case 56: return 256;
        case 66: return 512;
        case 76: return 1024;
        case 86: return 2048;
    }
    return 512;
}

// bits de endereco para organizacao x8 (x16 = um a menos)
static int addr_bits_x8(void) {
    switch (chip) {
        case 46: return 7;
        case 56: return 9;   // 93C56/66 usam 9 bits em x8 (56 ignora o MSB)
        case 66: return 9;
        case 76: return 11;
        case 86: return 11;
    }
    return 9;
}

static int org_sensed(void) {
    // ORG em alta impedancia com pull-up interno fraco: muitos 93Cxx tem pull-up interno
    // (padrao x16). Lemos o nivel real imposto pela placa/chip.
    gpio_set_dir(PIN_ORG, GPIO_IN);
    gpio_disable_pulls(PIN_ORG);
    sleep_us(50);
    return gpio_get(PIN_ORG) ? 16 : 8;
}

static int org_effective(void) {
    if (org_mode == 0) return org_sensed();
    return org_mode;
}

static inline void clk_pulse_out(int bit) {
    gpio_put(PIN_DI, bit);
    sleep_us(half_us);
    gpio_put(PIN_CLK, 1);
    sleep_us(half_us);
    gpio_put(PIN_CLK, 0);
}

static inline int clk_pulse_in(void) {
    sleep_us(half_us);
    gpio_put(PIN_CLK, 1);
    sleep_us(half_us);
    int b = gpio_get(PIN_DO);
    gpio_put(PIN_CLK, 0);
    return b;
}

// Le uma palavra (8 ou 16 bits) no endereco addr.
static uint16_t mw_read(uint32_t addr, int abits, int wbits) {
    gpio_put(PIN_CLK, 0);
    gpio_put(PIN_CS, 1);
    sleep_us(2);
    clk_pulse_out(1);          // start bit
    clk_pulse_out(1);          // opcode READ = 10
    clk_pulse_out(0);
    for (int i = abits - 1; i >= 0; i--) clk_pulse_out((addr >> i) & 1);
    // o bit "0" dummy ja sai junto com o ultimo bit de endereco; os proximos clocks trazem os dados
    gpio_put(PIN_DI, 0);
    uint16_t v = 0;
    for (int i = 0; i < wbits; i++) v = (v << 1) | clk_pulse_in();
    gpio_put(PIN_CS, 0);
    sleep_us(2);
    return v;
}

static uint32_t crc32_upd(uint32_t crc, uint8_t b) {
    crc ^= b;
    for (int k = 0; k < 8; k++) crc = (crc >> 1) ^ (0xEDB88320u & -(crc & 1));
    return crc;
}

static void do_dump(void) {
    int org = org_effective();
    int abits = addr_bits_x8() - (org == 16 ? 1 : 0);
    uint32_t n = chip_bytes();
    static uint8_t buf[2048];

    gpio_put(PIN_LED, 1);
    if (org == 16) {
        for (uint32_t w = 0; w < n / 2; w++) {
            uint16_t v = mw_read(w, abits, 16);
            uint8_t hi = v >> 8, lo = v & 0xFF;
            buf[2 * w]     = swap16 ? lo : hi;
            buf[2 * w + 1] = swap16 ? hi : lo;
        }
    } else {
        for (uint32_t a = 0; a < n; a++) buf[a] = (uint8_t)mw_read(a, abits, 8);
    }
    gpio_put(PIN_LED, 0);

    uint32_t crc = 0xFFFFFFFFu;
    int all_ff = 1, all_00 = 1;
    printf("BEGIN 93C%d x%d %lu bytes swap=%d\n", chip, org, (unsigned long)n, swap16);
    for (uint32_t a = 0; a < n; a += 16) {
        printf("%04lX:", (unsigned long)a);
        for (int i = 0; i < 16; i++) {
            uint8_t b = buf[a + i];
            printf(" %02X", b);
            crc = crc32_upd(crc, b);
            if (b != 0xFF) all_ff = 0;
            if (b != 0x00) all_00 = 0;
        }
        printf("\n");
    }
    printf("END CRC32=%08lX\n", (unsigned long)(crc ^ 0xFFFFFFFFu));
    if (all_ff) printf("AVISO: tudo FF -> DO solto/sem alimentacao, ou chip vazio\n");
    if (all_00) printf("AVISO: tudo 00 -> DO em curto p/ GND, chip sem VCC, ou MCU segurando o barramento\n");
}

static void show_info(void) {
    printf("chip=93C%d (%lu bytes) org=%s (pino ORG le x%d) swap=%d clk=%lu kHz rst=%s\n",
           chip, (unsigned long)chip_bytes(),
           org_mode == 0 ? "auto" : (org_mode == 8 ? "8 forcado" : "16 forcado"),
           org_mode == 0 ? org_sensed() : org_mode, swap16,
           (unsigned long)(500 / half_us),
           gpio_get_dir(PIN_RST) ? "segurando" : "solto");
}

static void help(void) {
    printf("Leitor 93Cxx (somente leitura)\n"
           "  info | chip 46|56|66|76|86 | org auto|8|16 | swap 0|1 | rst 0|1 | khz N | d\n");
}

static void handle(char *line) {
    char *cmd = strtok(line, " \t");
    char *arg = strtok(NULL, " \t");
    if (!cmd) return;
    for (char *p = cmd; *p; p++) *p = tolower((unsigned char)*p);

    if (!strcmp(cmd, "?") || !strcmp(cmd, "help")) help();
    else if (!strcmp(cmd, "info")) show_info();
    else if (!strcmp(cmd, "d") || !strcmp(cmd, "dump")) do_dump();
    else if (!strcmp(cmd, "chip") && arg) {
        int c = atoi(arg);
        if (c == 46 || c == 56 || c == 66 || c == 76 || c == 86) { chip = c; show_info(); }
        else printf("ERRO: chip invalido\n");
    } else if (!strcmp(cmd, "org") && arg) {
        if (!strcmp(arg, "auto")) { org_mode = 0; gpio_set_dir(PIN_ORG, GPIO_IN); }
        else if (atoi(arg) == 8) org_mode = 8;
        else if (atoi(arg) == 16) org_mode = 16;
        else { printf("ERRO: org auto|8|16\n"); return; }
        show_info();
    } else if (!strcmp(cmd, "swap") && arg) { swap16 = atoi(arg) ? 1 : 0; show_info(); }
    else if (!strcmp(cmd, "rst") && arg) {
        if (atoi(arg)) { gpio_put(PIN_RST, 0); gpio_set_dir(PIN_RST, GPIO_OUT); }
        else gpio_set_dir(PIN_RST, GPIO_IN);
        show_info();
    } else if (!strcmp(cmd, "khz") && arg) {
        int k = atoi(arg);
        if (k < 10 || k > 500) { printf("ERRO: 10..500\n"); return; }
        half_us = 500 / k; if (!half_us) half_us = 1;
        show_info();
    } else printf("ERRO: comando desconhecido (? para ajuda)\n");
}

int main(void) {
    stdio_init_all();

    gpio_init(PIN_CS);  gpio_set_dir(PIN_CS, GPIO_OUT);  gpio_put(PIN_CS, 0);
    gpio_init(PIN_CLK); gpio_set_dir(PIN_CLK, GPIO_OUT); gpio_put(PIN_CLK, 0);
    gpio_init(PIN_DI);  gpio_set_dir(PIN_DI, GPIO_OUT);  gpio_put(PIN_DI, 0);
    gpio_init(PIN_DO);  gpio_set_dir(PIN_DO, GPIO_IN);   gpio_pull_up(PIN_DO);
    gpio_init(PIN_ORG); gpio_set_dir(PIN_ORG, GPIO_IN);  gpio_disable_pulls(PIN_ORG);
    gpio_init(PIN_RST); gpio_set_dir(PIN_RST, GPIO_IN);  gpio_disable_pulls(PIN_RST);
    gpio_init(PIN_LED); gpio_set_dir(PIN_LED, GPIO_OUT);

    char line[64];
    int len = 0;
    while (true) {
        int c = getchar_timeout_us(100000);
        if (c == PICO_ERROR_TIMEOUT) continue;
        if (c == '\r' || c == '\n') {
            line[len] = 0;
            if (len) { handle(line); printf("OK\n"); }
            len = 0;
        } else if (len < (int)sizeof(line) - 1) {
            line[len++] = (char)c;
        }
    }
}
