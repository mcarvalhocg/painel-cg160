// Farejador passivo Microwire (93C66 x16): GP2=CS GP3=CLK GP4=DI GP5=DO, SEMPRE ENTRADAS.
// EXIGE divisor de tensao em cada linha (barramento de 5 V). Nunca aciona pinos do barramento.
// Gerador: GP15 -> 1k -> base NPN; coletor = SP PULSE (pino 17 do painel), emissor = GND. Solto por padrao.
// n<N> = limite de pulsos (1..20000, padrao 100)  f<Hz> = inicia (1..2000)  x = para   (n e f terminam com ENTER)
// Comandos USB: w = so gravacoes (padrao) | a = tudo | d = imagem vista | z = zera imagem | ? = estado
#include <stdio.h>
#include "pico/stdlib.h"
#include "pico/multicore.h"
#include "mw_decode.h"
#define BASE 2
#define QN 8192u
#define PIN_PULSE 15
typedef struct { uint32_t t; mw_event e; } rec;
static rec q[QN];
static volatile uint32_t qh, qt, lost, edges[4];
static void __not_in_flash_func(sniff)(void) {
    mw_state s = {0}; mw_event e;
    s.prev = (gpio_get_all() >> BASE) & 15u;
    s.st = 4; // ignora quadro ja em andamento
    s.op = 0; s.addr = 0;
    while (gpio_get_all() & (1u << BASE)) tight_loop_contents();
    mw_begin(&s); s.prev = (gpio_get_all() >> BASE) & 14u;
    for (;;) {
        uint32_t v = (gpio_get_all() >> BASE) & 15u;
        uint32_t ch = v ^ s.prev;
        if (ch) { if (ch & 1) edges[0]++; if (ch & 2) edges[1]++; if (ch & 4) edges[2]++; if (ch & 8) edges[3]++; }
        if (ch && mw_step(&s, v, &e)) {
            uint32_t h = qh, nx = (h + 1) % QN;
            if (nx == qt) lost++; else { q[h].t = time_us_32(); q[h].e = e; __dmb(); qh = nx; }
        }
    }
}
static repeating_timer_t tmr; static volatile bool running; static volatile uint32_t pulses, limit_p = 100; static volatile bool level;
static bool tick(repeating_timer_t *t) {
    level = !level; gpio_put(PIN_PULSE, level);
    if (!level && ++pulses >= limit_p) { running = false; return false; }
    return true;
}
static void pulse_stop(void) { if (running) cancel_repeating_timer(&tmr); running = false; level = false; gpio_put(PIN_PULSE, 0); }
static void pulse_start(uint32_t hz) { pulse_stop(); pulses = 0; running = true; if (!add_repeating_timer_us(-(int64_t)(500000u / hz), tick, NULL, &tmr)) running = false; }
int main(void) {
    gpio_init(PIN_PULSE); gpio_put(PIN_PULSE, 0); gpio_set_dir(PIN_PULSE, GPIO_OUT);
    char pc = 0; uint32_t num = 0; bool was = false;
    for (int i = 0; i < 4; i++) { gpio_init(BASE + i); gpio_set_dir(BASE + i, GPIO_IN); gpio_disable_pulls(BASE + i); }
    stdio_init_all();
    multicore_launch_core1(sniff);
    static uint16_t img[256]; static bool seen[256]; bool all = false; uint32_t nr = 0, nw = 0;
    for (;;) {
        while (qt != qh) {
            rec r = q[qt]; __dmb(); qt = (qt + 1) % QN;
            uint8_t a = r.e.addr; bool w = r.e.type == EV_WRITE;
            if (w || r.e.type == EV_READ) {
                uint16_t old = img[a]; bool had = seen[a]; img[a] = r.e.data; seen[a] = true;
                if (w) { nw++; if (had) printf("%lu W %03X %04X (antes %04X)\n", (unsigned long)r.t, a * 2, r.e.data, old); else printf("%lu W %03X %04X (antes ?)\n", (unsigned long)r.t, a * 2, r.e.data); }
                else { nr++; if (all) printf("%lu R %03X %04X\n", (unsigned long)r.t, a * 2, r.e.data); }
            } else if (all || (r.e.type != EV_EWEN && r.e.type != EV_EWDS)) printf("%lu %c %03X %04X\n", (unsigned long)r.t, r.e.type, a * 2, r.e.data);
        }
        if (was && !running) printf("PULSOS fim: %lu\n", (unsigned long)pulses);
        was = running;
        int c = getchar_timeout_us(0);
        if (pc) {
            if (c >= '0' && c <= '9') { if (num < 100000) num = num * 10 + (c - '0'); continue; }
            if (c == 13 || c == 10) {
                if (pc == 'n' && num >= 1 && num <= 20000) { limit_p = num; printf("limite %lu\n", (unsigned long)num); }
                else if (pc == 'f' && num >= 1 && num <= 20000) { printf("PULSOS inicio %lu Hz limite %lu\n", (unsigned long)num, (unsigned long)limit_p); pulse_start(num); was = true; }
                else printf("valor invalido\n");
                pc = 0; continue;
            }
            if (c != PICO_ERROR_TIMEOUT) pc = 0; else continue;
        }
        if (c == 'x') { pulse_stop(); printf("PULSOS parado: %lu\n", (unsigned long)pulses); was = false; }
        else if (c == 'n' || c == 'f') { pc = (char)c; num = 0; }
        else if (c == 'a') { all = true; printf("modo: tudo\n"); }
        else if (c == 'w') { all = false; printf("modo: gravacoes\n"); }
        else if (c == 'z') { for (int i = 0; i < 256; i++) seen[i] = false; nr = nw = 0; printf("zerado\n"); }
        else if (c == '?') printf("farejador leituras=%lu gravacoes=%lu perdidos=%lu niveis=%lX bordas CS=%lu CLK=%lu DI=%lu DO=%lu\n", (unsigned long)nr, (unsigned long)nw, (unsigned long)lost, (unsigned long)((gpio_get_all() >> BASE) & 15), (unsigned long)edges[0], (unsigned long)edges[1], (unsigned long)edges[2], (unsigned long)edges[3]);
        else if (c == 'd') for (int i = 0; i < 256; i += 8) { printf("%04X:", i * 2); for (int j = 0; j < 8; j++) if (seen[i + j]) printf(" %02X %02X", img[i + j] >> 8, img[i + j] & 255); else printf(" -- --"); printf("\n"); }
    }
}
