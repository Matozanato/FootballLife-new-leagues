#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int year_test=2026,day_test=315;
static unsigned char* block_test;
static unsigned qtd,datas[273];
#include "fl26swiss.c"
#define APF_BC_JOIN_TEST
static int club_find(const uint32_t* l,int n,uint32_t h){for(int i=0;i<n;i++)if(l[i]>>14==h>>14)return i;return -1;}
#include "apf_bc_join.h"

static unsigned char metro[0x314],primera_c[0x314],pool[273][MATCH_STRIDE];
static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){return r==343?metro:r==62464?primera_c:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){(void)r;(void)k;return NULL;}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b){
  (void)r;(void)k;(void)t;(void)n;(void)a;(void)b;abort();
}

int main(void)
{
  block_test=calloc(1,0x02000000);assert(block_test);g_base=1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  *(uint32_t*)(primera_c+0x80)=831;
  *(uint32_t*)(metro+0x308)=17u<<16;
  uint32_t b[18],c[12],m[4],moves[4];
  for(unsigned i=0;i<17;i++)b[i]=rec_clubs(metro)[i]=(ler()<<14)|i;
  for(unsigned i=1;i<=272;i++){
    unsigned a=ler(),b=ler(),d=ler(),x=ler(),y=ler();datas[i]=d;
    unsigned char* m=pool[i];*(uint32_t*)m=i;*(uint16_t*)(m+4)=343;*(uint16_t*)(m+8)=2026;m[7]=0x40;
    *(uint32_t*)(m+0x14)=a<<14;*(uint32_t*)(m+0x18)=b<<14;m[0x1c]=x;m[0x1f]=y;
  }
  qtd=271;assert(!apf_b_descensos(2026,m));
  qtd=272;assert(apf_b_descensos(2026,m)==2 && m[0]==73540 && m[1]==73537);
  unsigned pts=0,jogos=0;apf_b_anterior(2026,73540,&pts,&jogos);assert(pts==20 && jogos==32);
  pts=jogos=0;apf_b_anterior(2026,77725,&pts,&jogos);assert(!pts && !jogos);
  apf_bc_tick(2026,315);apf_bc_tick(2026,315);
  year_test=2027;day_test=1;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  assert(fl26_swiss_apf_bc_fechamento(2026,m,4)==4 && m[0]==77725 && m[1]==77726 && m[2]==73540 && m[3]==73537);
  assert(final_of(APF_B_HIST+2026%3u)->club[0]==2026);
  for(unsigned i=0;i<12;i++)c[i]=((77725u+i)<<14)|i;
  assert(apf_bc_trocar(b,17,c,12,m,moves)==2 && c[0]>>14==73540 && c[1]>>14==73537);
  assert(club_find(b,17,77725u<<14)>=0 && club_find(b,17,77726u<<14)>=0 && !apf_bc_trocar(b,17,c,12,m,moves));
  for(unsigned i=0;i<17;i++)b[i]=rec_clubs(metro)[i];b[17]=73526u<<14;
  for(unsigned i=0;i<11;i++)c[i]=((77725u+i)<<14)|i;
  assert(apf_bc_trocar(b,18,c,11,m,moves)==2 && b[17]==73526u<<14);
  free(block_test);
  puts("Primera B / C: 272 jogos, promedio sem arredondar, dois acessos e descensos nos campos 17/12 e 18/11.");
}
