#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int year_test,day_test=341,dates[360];
static unsigned char* block_test;
#include "fl26swiss.c"
#include "primera_bc_join.h"

static unsigned char regs[4][0x314],rounds[2][0x210],partidas[360][MATCH_STRIDE];
static uint32_t equipes[2][18],grades[2][730];
static unsigned nclubes[2],ng[2],qtd,criadas;
static const uint16_t ids[]={62976,62977,64000,64001};

static unsigned num(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static unsigned char* reg_test(uint16_t rid){
  for(unsigned i=0;i<4;i++)if(rid==ids[i])return regs[i];
  return NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k){return k==53 && r>=64000 && r<=64001?rounds[r-64000]:NULL;}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?partidas[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return partidas[1];}

static unsigned adicionar(uint16_t rid,uint8_t kind,unsigned dia,uint32_t a,uint32_t b,int jogado,unsigned gf,unsigned ga){
  assert(qtd<359 && a!=b);
  unsigned i=++qtd;unsigned char* m=partidas[i];
  *(uint32_t*)m=i;*(uint16_t*)(m+4)=rid;*(uint16_t*)(m+8)=year_test;
  m[6]=kind;m[7]=jogado?0x40:0;m[0x1c]=gf;m[0x1f]=ga;dates[i]=dia;
  *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;
  return i;
}

static int schedule_test(uint16_t r,uint8_t k,uint32_t* c,unsigned n,int a,int b){
  assert(r==64000 || r==64001);
  const unsigned p=r-64000;
  assert(n==1 && k==53 && b>a);
  assert(same_club(c[0],equipes[p][0]) || same_club(c[1],equipes[p][0]));
  assert(same_club(c[0],equipes[p][1]) || same_club(c[1],equipes[p][1]));
  unsigned char* round=round_test(r,k);assert(round && !ko_slots(round));
  *(uint16_t*)round=r;round[0x204]=1;criadas++;
  uint32_t* slot=ko_slot(round,0);slot[0]=c[0];slot[1]=c[1];slot[3]=0;
  unsigned ida=adicionar(r,k,a,c[0],c[1],0,2,0),volta=adicionar(r,k,b,c[1],c[0],0,0,1);
  slot[2]=ida | (volta<<16);
  return 1;
}

static void temporada(int ano){
  year_test=ano;qtd=criadas=0;
  memset(rounds,0,sizeof rounds);memset(partidas,0,sizeof partidas);
  *(uint16_t*)(block_test+TODAY_OFF+8)=ano;
  for(unsigned p=0;p<2;p++){
    unsigned n=nclubes[p];
    *(uint16_t*)regs[p]=ids[p];*(uint32_t*)(regs[p]+0x308)=n<<16;
    for(unsigned i=0;i<n;i++)rec_clubs(regs[p])[n-1-i]=equipes[p][i];
    for(unsigned i=0;i<n;i++)for(unsigned j=0;j<n;j++)if(i!=j)
      adicionar(ids[p],0,300,equipes[p][i],equipes[p][j],1,i<j?1:0,j<i?1:0);
  }
  unsigned regulares=qtd;
  brreg_tick();brreg_tick();assert(criadas==2 && qtd==regulares+4);
  uint32_t vencedor[2],vice[2];
  for(int i=0;i<2;i++)assert(!brreg_results(brreg+i,0,vencedor+i,vice+i));
  for(unsigned i=regulares+1;i<=qtd;i++)partidas[i][7]|=0x40;
  for(int i=0;i<2;i++){
    assert(brreg_results(brreg+i,0,vencedor+i,vice+i));
    assert(same_club(vencedor[i],equipes[i][0]) || same_club(vencedor[i],equipes[i][1]));
  }
  assert(!same_club(vencedor[0],vencedor[1]));
  uint32_t cairam[]={equipes[0][nclubes[0]-2]>>14,equipes[0][nclubes[0]-1]>>14};
  uint32_t subiram[]={vencedor[1]>>14,vice[1]>>14},down[2],up[2];
  assert(cal_swap_ids(equipes[0],nclubes[0],equipes[1],nclubes[1],cairam,subiram,down,up)==2);
  assert(has_club(equipes[0],nclubes[0],vencedor[1]) && has_club(equipes[1],nclubes[1],down[0]));
  assert(!has_club(equipes[1],nclubes[1],vencedor[1]) && !has_club(equipes[0],nclubes[0],down[0]));
  puts("Dois campeonatos, duas finais independentes, dois clubes em cada sentido.");
}

int main(void){
  uint8_t slots[FL27_REG_SLOTS]={0};
  for(unsigned i=0;i<65536;i++){
    unsigned s=fl27_reg_slot(i);
    if(s==FL27_REG_SLOTS)continue;
    assert(s<FL27_REG_SLOTS && !slots[s]);slots[s]=1;
  }
  for(unsigned i=0;i<FL27_REG_SLOTS;i++)assert(slots[i]);
  for(unsigned p=0;p<2;p++){
    ng[p]=num();assert(ng[p]<=730);
    for(unsigned i=0;i<ng[p];i++)grades[p][i]=num();
    assert(grades[p][0]==ids[p] && fl26_swiss_brgrid(grades[p],ng[p])==(int)grades[p][3]);
    unsigned k=num();uint32_t protocolo[64];assert(k<=64);
    for(unsigned i=0;i<k;i++)protocolo[i]=num();
    assert(protocolo[1]==ids[p+2] && fl26_swiss_brregional(protocolo,k)==1);
    nclubes[p]=protocolo[8];
    for(unsigned i=0;i<nclubes[p];i++)equipes[p][i]=protocolo[9+i]<<14;
  }
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  temporada(2026);temporada(2027);temporada(2028);
  free(block_test);
}
