/* Exercise the production sharing decision with an in-memory add operation. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stddef.h>

#define FC_TEST
#define TEAM_STRIDE 0x690
#define logf(...) ((void)0)
#include "../host/src/fichas_criacao.h"
#undef logf

struct context {
    unsigned char *first, *end;
    unsigned char padding[0x78 - 2 * sizeof(void*)];
    int32_t mode;
};
static uint32_t storage[8 * TEAM_STRIDE / sizeof(uint32_t)];
static unsigned calls;

static uint32_t* fc_test_add(unsigned char *ctx, uint32_t *out, uint32_t *src,
                             uint8_t *blank, uint32_t *own) {
    struct context *c = (struct context *)ctx;
    assert(c->end + TEAM_STRIDE <= c->first + sizeof storage);
    *out = ++calls;
    memcpy(c->end, out, sizeof *out);
    c->end += TEAM_STRIDE;
    return out;
}

static uint32_t enter(struct context *c, uint32_t src, uint32_t owner) {
    uint8_t blank = 0;
    uint32_t value;
    assert(fc_add((unsigned char *)c, &value, &src, &blank, &owner) == &value);
    return value;
}

int main(void) {
    struct context c = {0};
    assert(sizeof(void*) == 8 && offsetof(struct context, mode) == 0x78);
    c.first = c.end = (unsigned char *)storage;
    c.mode = 9;
    uint32_t a = 91u << 14, b = 92u << 14;
    assert(enter(&c, a | 1, UINT32_MAX) == 1);
    assert(enter(&c, a | 2, UINT32_MAX) == 1);
    assert(enter(&c, b, a) == 1);
    assert(enter(&c, b, UINT32_MAX) == 2);
    assert(g_fc_made == 2 && g_fc_shared == 2);
    storage[0] = 0;
    assert(enter(&c, a, UINT32_MAX) == 3);
    assert(enter(&c, UINT32_MAX, UINT32_MAX) == 4);
    c.end = c.first;
    assert(enter(&c, b, UINT32_MAX) == 5);
    assert(g_fc_made == 1 && g_fc_shared == 0);
    c.mode = 8;
    assert(enter(&c, b, UINT32_MAX) == 6);
    assert(enter(&c, b, UINT32_MAX) == 7);
    puts("Career record sharing, owner, stale entry, reset and bypass passed");
    return 0;
}
