#include <assert.h>
#include <stdint.h>
#include <stdio.h>
static int ano=2027;
static unsigned char* reg(uint16_t);
static unsigned char* partidas(uint32_t*);
#include "fl26swiss.c"

static unsigned char registros[8][0x314],pool[400][MATCH_STRIDE];
static unsigned n_partidas;

static unsigned char* reg(uint16_t rid)
{
  for (unsigned i=0;i<8;i++) if (trfa_regs[i]==rid) return registros[i];
  return NULL;
}

static unsigned char* partidas(uint32_t* quantidade)
{
  *quantidade=n_partidas;
  return pool[0];
}

static unsigned ler(void)
{
  unsigned valor;
  assert(scanf("%u",&valor)==1);
  return valor;
}

int main(void)
{
  for (unsigned k=0;k<8;k++) {
    assert(ler()==trfa_regs[k]);
    unsigned n=ler(),dados[400];
    assert(n<=400);
    for (unsigned j=0;j<n;j++) dados[j]=ler();
    unsigned ct=dados[1]&255;
    assert(dados[0]==trfa_regs[k] && ct<=32);
    assert(fl26_swiss_brgrid(dados,n)==(int)dados[3]);
    unsigned char* r=reg(trfa_regs[k]);
    *(uint32_t*)(r+0x80)=TRFA_CID;
    *(uint32_t*)(r+0x308)=ct<<16;
    for (unsigned j=0;j<ct;j++) rec_clubs(r)[j]=brgrid[k].ids[ct-j-1]<<14;
  }
  n_partidas=ler();
  assert(n_partidas<=400);
  for (unsigned j=0;j<n_partidas;j++) {
    unsigned char* m=pool[j];
    *(uint16_t*)m=j+1;
    *(uint16_t*)(m+4)=ler();
    *(uint16_t*)(m+8)=ano;
    *(uint32_t*)(m+0x14)=ler()<<14;
    *(uint32_t*)(m+0x18)=ler()<<14;
    m[0x1c]=ler();m[0x1f]=ler();m[7]=0x40;
  }
  trfa_zone_t zonas[70]={0};
  uint32_t ordem[70][4]={0};
  unsigned n=ler(),inscritos=0;
  assert(n>0 && n<=70);
  for (unsigned z=0;z<n;z++) {
    trfa_zone_t* g=zonas+z;
    g->reg=ler();g->count=ler();inscritos+=g->count;
    assert(g->count>=2 && g->count<=4);
    unsigned k=0;
    while(k<8 && trfa_regs[k]!=g->reg) k++;
    assert(k<8);
    for (unsigned j=0;j<g->count;j++) {
      unsigned tid=ler(),v=0;
      while(v<brgrid[k].clubs && brgrid[k].ids[v]!=tid) v++;
      assert(v<brgrid[k].clubs);
      g->index[j]=v;
    }
    for (unsigned j=0;j<g->count;j++) ordem[z][j]=ler();
  }
  trfa_table_t tabelas[70]={0};
  assert(trfa_read(tabelas,zonas,n,ano));
  for (unsigned z=0;z<n;z++) {
    unsigned ct=zonas[z].count;
    trfa_rank(tabelas+z,z,ct,br_group_rows[z]);
    for (unsigned j=0;j<ct;j++)
      assert((br_group_rows[z][j].club>>14)==ordem[z][j] && br_group_rows[z][j].played==2*(ct-1));
  }
  printf("Regional 2027: %u clubes, %u jogos e %u tabelas relidos pelo apurador nativo em oito RIDs.\n",
         inscritos,n_partidas,n);
}
