// Decodificador passivo Microwire 93C66 x16. Alimente com amostras de CS/CLK/DI/DO.
#pragma once
#include <stdint.h>
enum { EV_READ = 'R', EV_WRITE = 'W', EV_ERASE = 'E', EV_EWEN = 'N', EV_EWDS = 'D', EV_ERAL = 'L', EV_WRAL = 'A', EV_BAD = '?' };
typedef struct { uint8_t type, addr; uint16_t data; } mw_event;
#define MW_CS 1u
#define MW_CLK 2u
#define MW_DI 4u
#define MW_DO 8u
typedef struct {
    uint32_t prev; int st; uint32_t sh; int n; uint8_t op, addr; int do_pend; uint32_t dsh; int dn;
} mw_state; // st: 0=espera start 1=comando/endereco 2=leitura 3=dados de escrita 4=terminado
static inline void mw_begin(mw_state *s) { s->st = 0; s->sh = 0; s->n = 0; s->do_pend = 0; s->dsh = 0; s->dn = 0; }
// Retorna 1 se gerou evento em *ev. No maximo um evento por amostra.
static inline int mw_step(mw_state *s, uint32_t v, mw_event *ev) {
    uint32_t p = s->prev; int out = 0; s->prev = v;
    if (v == p) return 0;
    if ((v & MW_CS) && !(p & MW_CS)) mw_begin(s);
    // DO e' amostrado logo antes da proxima subida do clock (ou da queda de CS), tolerando atraso do divisor
    if (s->st == 2 && s->do_pend && (((v & MW_CLK) && !(p & MW_CLK)) || ((p & MW_CS) && !(v & MW_CS)))) {
        s->do_pend = 0; s->dsh = (s->dsh << 1) | ((p & MW_DO) ? 1u : 0u);
        if (++s->dn == 16) { ev->type = EV_READ; ev->addr = s->addr++; ev->data = (uint16_t)s->dsh; s->dn = 0; s->dsh = 0; out = 1; }
    }
    if ((p & MW_CS) && !(v & MW_CS)) {
        if (s->st == 3 && s->n == 16) { ev->type = s->op == 1 ? EV_WRITE : EV_WRAL; ev->addr = s->addr; ev->data = (uint16_t)s->sh; out = 1; }
        else if (s->st == 4) { ev->type = s->op == 3 ? EV_ERASE : (uint8_t[]){ EV_EWDS, EV_WRAL, EV_ERAL, EV_EWEN }[s->addr >> 6]; ev->addr = s->addr; ev->data = 0; out = 1; }
        else if (s->st == 1 || s->st == 3) { ev->type = EV_BAD; ev->addr = s->addr; ev->data = (uint16_t)s->n; out = 1; }
        mw_begin(s); return out;
    }
    if ((v & MW_CS) && (v & MW_CLK) && !(p & MW_CLK)) {
        uint32_t d = (v & MW_DI) ? 1u : 0u;
        switch (s->st) {
        case 0: if (d) { s->st = 1; s->n = 0; s->sh = 0; } break;
        case 1: s->sh = (s->sh << 1) | d;
            if (++s->n == 10) { s->op = (s->sh >> 8) & 3; s->addr = s->sh & 0xFF; s->n = 0; s->sh = 0; s->dn = 0; s->dsh = 0; s->do_pend = 0;
                s->st = s->op == 2 ? 2 : (s->op == 1 || (s->op == 0 && (s->addr >> 6) == 1)) ? 3 : 4; }
            break;
        case 2: s->do_pend = 1; break;
        case 3: if (s->n < 17) { s->sh = (s->sh << 1) | d; s->n++; } break;
        }
    }
    return out;
}
