/* Exercita o escritor da DLL com uma grade sul-americana extraída da receita instalada. */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { unsigned char *b, *e, *c; } vec_t;
typedef struct { uint32_t md, side; } cell_t;
typedef struct { vec_t clubes; uint32_t padded, legs, matchdays; } fixture_t;
#define OFF_CLUBS offsetof(fixture_t, clubes)
#define OFF_PADDED offsetof(fixture_t, padded)
#define OFF_LEGS offsetof(fixture_t, legs)
#define OFF_MATCHDAYS offsetof(fixture_t, matchdays)
static cell_t jogos[4][32][32];
static cell_t* cell_at(void* ctx, unsigned t, unsigned a, unsigned b) {
  (void)ctx;
  return t<4 && a<32 && b<32 ? &jogos[t][a][b] : NULL;
}
static void iniciar(void* ctx) { (void)ctx; memset(jogos,0xff,sizeof(jogos)); }
typedef void (*grid_fn)(void*);
#define GRID_RVA 0
static uintptr_t g_base;
#define br_managed_field(...) ((void)0)
#define brreg_defer_grid(reg) 0
#define logf(...) ((void)0)
#include "brasil_grid.h"

int main(int argc, char** argv) {
  unsigned dados[4+BRGRID_PAIRS*3], originais[32]={0}, handles[33];
  unsigned reg=argc==2 ? (unsigned)strtoul(argv[1],NULL,10) : 226;
  for (unsigned i=0;i<4;i++) if (scanf("%u",&dados[i])!=1) return 1;
  unsigned n=dados[1]&255u;
  if (n<2 || n>32) return 1;
  unsigned departamental=reg==63014 || reg==63015 || reg==63022 || reg==63023 || reg==63048;
  unsigned legs=(reg==63019 || reg==63020 || reg==63026 || reg==63028 || reg==63037 || reg==63038 || reg==63040 ||
                 reg==63046 || reg==63047 || reg==63057 || reg==63058 || reg==63059 || reg==63060 || reg==63063 || reg==63065 || reg==63071 ||
                 (reg>=63049 && reg<=63052) || reg==63074 || reg==63075 || (reg>=63078 && reg<=63083) ||
                 reg==63085 || reg==63095 || reg==63278 || reg==63279) ?
                1 : reg==225 ? 4 : 2;
  unsigned grupos=reg==63019 || reg==63021 || reg==63037 || reg==63044 || reg==63045 || reg==63046;
  if (reg>=63049 && reg<=63052) grupos=1;
  unsigned qtd=grupos ? (reg>=63049 && reg<=63052?n*3/2:reg==63046?18:reg==63044?30:reg==63037?12:24)*legs : departamental ? n :
               reg==344 ? 144 : reg==427 ? 364 : legs*n*(n-1)/2;
  unsigned rodadas=grupos ? 3*legs : departamental ? 2 : reg==344 ? 18 : reg==427 ? 26 : legs*(n-1+n%2);
  if (reg==63053 || reg==63054 || reg==63055) {
    qtd=reg==63053?60:12;
    rodadas=6;
  }
  if (reg==63057) { qtd=6;rodadas=3; }
  if (reg==63059) { qtd=12;rodadas=3; }
  if (reg==63063) { qtd=30;rodadas=3; }
  if (reg==63078 || reg==63079) { qtd=30;rodadas=3; }
  if (reg==63082) { qtd=30;rodadas=3; }
  if (reg==63095 && n==5) { qtd=10;rodadas=7; }
  if (reg==63278 && n==14) { qtd=18;rodadas=3; }
  if (reg==63279 && n==8) { qtd=12;rodadas=3; }
  if (reg==2477 && n==23) { qtd=66;rodadas=6; }
  if (qtd>BRGRID_PAIRS) return 2;
  for (unsigned i=4;i<4+3*qtd;i++) if (scanf("%u",&dados[i])!=1) return 1;
  if (dados[0]!=reg || dados[2]!=rodadas || dados[3]!=qtd ||
      fl26_swiss_brgrid(dados,4+3*qtd)!=(int)qtd) return 2;
  unsigned encontrados=0;
  for (unsigned i=0;i<qtd;i++) for(unsigned lado=0;lado<2;lado++) {
    unsigned id=dados[5+3*i+lado],j=0;
    while(j<encontrados && originais[j]!=id) j++;
    if (j==encontrados) { if(j==n) return 2; originais[encontrados++]=id; }
  }
  if(encontrados!=n) return 2;
  unsigned char* p=(unsigned char*)handles;
  fixture_t f={{p,p,p},n+n%2,legs,0};
  g_base=(uintptr_t)iniciar;
  for (unsigned ano=0;ano<3;ano++) {
    for (unsigned i=0;i<n;i++) {
      unsigned id=ano && i<2 ? 74000+2*ano+i : originais[i];
      handles[n-1-i]=id<<14;
    }
    handles[n]=0x3ffffu<<14;
    f.clubes.e=f.clubes.c=p+(n+n%2)*sizeof(*handles);
    if (brgrid_write(&f,reg)!=1 || f.matchdays!=rodadas) return 3;
    for (unsigned i=0;i<qtd;i++) {
      unsigned dia=dados[4+i*3]-1, m=0, v=0;
      while (m<n && originais[m]!=dados[5+i*3]) m++;
      while (v<n && originais[v]!=dados[6+i*3]) v++;
      if (m>=n || v>=n || dia>=rodadas) return 4;
      unsigned leg=brgrid[0].pairs[i].leg;
      if (reg==225 && (leg>=2)!=(dia>=22)) return 5;
      if (legs==1 ? leg!=0 : reg!=225 && reg!=325 && reg!=427 && leg!=dia/(rodadas/2)) return 5;
      cell_t mandante=jogos[leg][n-1-m][n-1-v];
      cell_t visitante=jogos[leg][n-1-v][n-1-m];
      if (mandante.md!=dia || visitante.md!=dia || mandante.side!=0 || visitante.side!=1) return 5;
    }
    unsigned total=0;
    for (unsigned t=0;t<legs;t++) for (unsigned m=0;m<n;m++) for (unsigned v=0;v<n;v++)
      if (jogos[t][m][v].side==0) total++;
    if (total!=qtd) return 6;
  }
  if (reg==335 && n!=22) {
    for (unsigned i=0;i<22;i++) handles[i]=(73000+i)<<14;
    f.clubes.e=f.clubes.c=p+22*sizeof(*handles);
    f.padded=22;f.matchdays=0;
    if (brgrid_write(&f,reg)!=-1 || f.matchdays) return 7;
  }
  printf("RID %u: %u jogos em %u rodadas, com mandos confirmados em tres campos.\n",reg,qtd,rodadas);
  return 0;
}
