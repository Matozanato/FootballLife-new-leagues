/* Synthetic grid writer regression against the public competition host. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { unsigned char *b, *e, *c; } vec_t;
typedef struct { uint32_t md, side; } cell_t;
typedef struct { vec_t clubes; uint32_t padded, legs, matchdays; } fixture_t;
#include <stddef.h>
#define OFF_CLUBS offsetof(fixture_t, clubes)
#define OFF_PADDED offsetof(fixture_t, padded)
#define OFF_LEGS offsetof(fixture_t, legs)
#define OFF_MATCHDAYS offsetof(fixture_t, matchdays)
static cell_t jogo[2][14][14];
static cell_t* cell_at(void* ctx, unsigned turno, unsigned a, unsigned b) {
  (void)ctx;
  return turno < 2 && a < 14 && b < 14 ? &jogo[turno][a][b] : NULL;
}
static void iniciar(void* ctx) { (void)ctx; memset(jogo, 0xff, sizeof(jogo)); }
typedef void (*grid_fn)(void*);
#define GRID_RVA 0
static uintptr_t g_base;
#define br_managed_field(...) ((void)0)
#define logf(...) ((void)0)
#define brreg_defer_grid(reg) 0
#include "../host/src/brasil_grid.h"

static int check_keys(void) {
  unsigned seen[FL27_REG_SLOTS]={0}, leagues=0, cups=0;
  for (unsigned key=0;key<65536;key++) {
    unsigned slot=fl27_reg_slot(key);
    if (key<1024 && slot!=key) return 0;
    if (slot>FL27_REG_SLOTS || (slot<FL27_REG_SLOTS && seen[slot]++)) return 0;
    if (fl27_new_league(key)) {
      leagues++;
      if (!fl27_new_cup(key+1024) || slot>=FL27_REG_SLOTS) return 0;
    }
    if (fl27_new_cup(key)) {
      cups++;
      if (fl27_new_league(key) || slot>=FL27_REG_SLOTS) return 0;
    }
  }
  for (unsigned i=0;i<FL27_REG_SLOTS;i++) if (seen[i]!=1) return 0;
  return leagues==287 && cups==287 && fl27_reg_slot(65535)==FL27_REG_SLOTS;
}

int main(void) {
  if (!check_keys()) return 13;
  puts("Host: 65536 keys, 1598 distinct slots, 287 pairs passed");
  uint32_t dados[4+3*256], clubes[14];
  for (unsigned i=0;i<14;i++) clubes[i]=10001+i;
  dados[1]=BRGRID_RETURN | 14; dados[2]=14; dados[3]=84;
  unsigned k=4;
  for (unsigned leg=0;leg<2;leg++) {
    for (unsigned day=0;day<7;day++) {
      for (unsigned zone=0;zone<2;zone++) {
        for (unsigned i=1;i<=3;i++) {
          unsigned a=zone*7+(day+i)%7, b=zone*7+(day+7-i)%7;
          dados[k++]=1+day+7*leg;
          dados[k++]=clubes[leg ? b : a];
          dados[k++]=clubes[leg ? a : b];
        }
      }
    }
  }
  if (k!=4+3*84) return 1;
  for (unsigned rid=1;rid<=BRGRID_REGS;rid++) {
    dados[0]=rid;
    if (fl26_swiss_brgrid(dados,k)!=84) return 2;
  }
  if (brgrid_count!=512) return 3;
  for (unsigned i=0;i<14;i++) clubes[i]<<=14;
  unsigned char* prim=(unsigned char*)clubes;
  fixture_t f={{prim,prim+sizeof(clubes),prim+sizeof(clubes)},14,2,0};
  g_base=(uintptr_t)iniciar;
  if (brgrid_write(&f,339)!=1 || f.matchdays!=14) return 7;
  unsigned partidas=0, rodadas[14]={0};
  for (int t=0;t<2;t++) for (int a=0;a<14;a++) for (int b=0;b<14;b++) {
    cell_t c=jogo[t][a][b];
    if (c.md==UINT32_MAX) continue;
    if (c.md>=14 || (a<7)!=(b<7) || a==b || jogo[t][b][a].md!=c.md) return 8;
    if (c.side==0) { partidas++; rodadas[c.md]++; }
  }
  for (int d=0;d<14;d++) if (rodadas[d]!=6) return 9;
  if (partidas!=84) return 10;
  dados[0]=BRGRID_REGS+1;
  if (fl26_swiss_brgrid(dados,k)!=0 || brgrid_count!=512) return 11;
  dados[0]=339;
  if (fl26_swiss_brgrid(dados,k)!=84 || brgrid_count!=512) return 12;
  puts("512 grids, overflow, key reuse and 84 fixtures across 14 rounds passed");
  return 0;
}
