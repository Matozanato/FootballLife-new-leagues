/* Matriz local da grade. Usa o escritor C do mundo brasileiro com um RID só de ensaio. */
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
typedef struct { unsigned char *b, *e, *c; } vec_t;
typedef struct { uint32_t md, side; } cell_t;
typedef struct { vec_t clubes; uint32_t padded, legs, matchdays; } fixture_t;
#define OFF_CLUBS offsetof(fixture_t, clubes)
#define OFF_PADDED offsetof(fixture_t, padded)
#define OFF_LEGS offsetof(fixture_t, legs)
#define OFF_MATCHDAYS offsetof(fixture_t, matchdays)
static cell_t matriz[2][24][24];
static cell_t* cell_at(void* ctx, unsigned turno, unsigned a, unsigned b) {
  (void)ctx;
  return turno < 2 && a < 24 && b < 24 ? &matriz[turno][a][b] : NULL;
}
static void iniciar(void* ctx) { (void)ctx; memset(matriz, 0xff, sizeof(matriz)); }
typedef void (*grid_fn)(void*);
#define GRID_RVA 0
static uintptr_t g_base;
#define br_managed_field(...) ((void)0)
#define brreg_defer_grid(reg) 0
#ifndef RID_ENSAIO
#define RID_ENSAIO 1
#endif
#define logf(...) ((void)0)
#include "brasil_grid.h"

int main(void) {
  uint32_t v[364]={RID_ENSAIO, 512+24, 10, 120}, clubes[24];
  for (unsigned i=0; i<24; i++) {
    if (scanf("%u", &clubes[i])!=1) return 1;
    clubes[i]<<=14;
  }
  for (unsigned i=4; i<364; i++) if (scanf("%u", &v[i])!=1) return 2;
  if (fl26_swiss_brgrid(v,364)!=120) return 3;
  unsigned char* ids=(unsigned char*)clubes;
  fixture_t f={{ids,ids+sizeof(clubes),ids+sizeof(clubes)},24,2,0};
  g_base=(uintptr_t)iniciar;
  if (brgrid_write(&f,RID_ENSAIO)!=1 || f.matchdays!=10) return 4;
  unsigned jogos=0;
  for (unsigned t=0;t<2;t++) for (unsigned a=0;a<24;a++) for (unsigned b=0;b<24;b++) {
    cell_t c=matriz[t][a][b];
    if (c.md==UINT32_MAX || c.side!=0) continue;
    printf("%u %u %u\n",c.md+1,clubes[a]>>14,clubes[b]>>14);
    jogos++;
  }
  v[8]=v[5]; /* Mesmo time duas vezes na primeira rodada. */
  if (jogos!=120 || fl26_swiss_brgrid(v,364)!=0 || brgrid_count!=1) return 5;
  return 0;
}
