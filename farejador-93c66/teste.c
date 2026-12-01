#include <stdio.h>
#include "mw_decode.h"
static mw_state s; static mw_event e; static char got[999]; static int gl;
static void f(uint32_t v) { if (mw_step(&s, v, &e)) gl += sprintf(got + gl, "%c%02X:%04X ", e.type, e.addr, e.data); }
static int last; static void bit(int d, int o) { uint32_t b = 1 | (d ? 4 : 0); f(b | (last ? 8 : 0)); f(b | 2 | (last ? 8 : 0)); f(b | 2 | (last ? 8 : 0)); f(b | (last ? 8 : 0)); f(b | (o ? 8 : 0)); last = o; }
static void cmd(int lead, int op, int a) { f(0); f(1); while (lead--) bit(0, 0); bit(1, 1); for (int i = 1; i >= 0; i--) bit(op >> i & 1, 1); for (int i = 7; i >= 0; i--) bit(a >> i & 1, i != 0); }
static void rd(unsigned d) { for (int i = 15; i >= 0; i--) bit(0, d >> i & 1); }
static void wr(unsigned d) { for (int i = 15; i >= 0; i--) bit(d >> i & 1, 1); }
int main(void) {
    cmd(0, 2, 0x4E); rd(0x053D); f(0);
    cmd(5, 2, 0xFE); rd(0x0001); rd(0x0404); f(0);          // leitura sequencial + zeros antes do start
    cmd(0, 0, 0xC0); f(0);
    cmd(0, 1, 0x82); wr(0xD363); f(0);
    f(1); f(9); f(1); f(0);                                  // espera de busy sem clock
    cmd(0, 3, 0x10); f(0);
    cmd(0, 0, 0x00); f(0);
    f(1); bit(1, 1); bit(1, 1); f(0);                        // quadro incompleto
    const char *w = "R4E:053D RFE:0001 RFF:0404 NC0:0000 W82:D363 E10:0000 D00:0000 ";
    printf("%s\n", got); return __builtin_strncmp(got, w, __builtin_strlen(w)) != 0;
}
