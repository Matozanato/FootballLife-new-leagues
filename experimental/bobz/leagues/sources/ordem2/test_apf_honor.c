#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int cadastrar(uint16_t,uint8_t,uint32_t*,unsigned,const uint16_t[][2]);
static int year_test=2026,day_test=346;
static unsigned char* block_test;
static unsigned qtd,dates[268];
#include "fl26swiss.c"

static unsigned char regs[3][0x314],rounds[2][0x210],pool[268][MATCH_STRIDE];
static const uint16_t rids[]={225,541,542};

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){for(unsigned i=0;i<3;i++)if(r==rids[i])return regs[i];return NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){return (r==541 || r==542) && k==54?rounds[r-541]:NULL;}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b){
  (void)r;(void)k;(void)t;(void)n;(void)a;(void)b;abort();
}

static unsigned partida(uint16_t r,uint8_t k,unsigned a,unsigned b,unsigned d,unsigned g,unsigned h)
{
  unsigned id=++qtd;assert(id<268);
  unsigned char* m=pool[id];*(uint32_t*)m=id;*(uint16_t*)(m+4)=r;m[6]=k;
  *(uint16_t*)(m+8)=year_test;dates[id]=d;
  unsigned mes=11;while(d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=d-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=a<<14;*(uint32_t*)(m+0x18)=b<<14;
  m[0x1c]=g;m[0x1f]=h;
  if(g!=255) m[7]|=0x40;
  return id;
}

static void parear(uint16_t r,unsigned a,unsigned b,unsigned id)
{
  unsigned char* rnd=round_test(r,54);assert(rnd && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=1;
  uint32_t* s=ko_slot(rnd,0);s[0]=a<<14;s[1]=b<<14;s[2]=0xffff0000u|id;
}

static int cadastrar(uint16_t r,uint8_t k,uint32_t* t,unsigned n,const uint16_t d[][2])
{
  assert(r==542 && k==54 && n==2 && d[0][0]==346 && d[0][1]==0);
  unsigned a=t[0]>>14,b=t[1]>>14;
  assert(a==73502 && b==1261);
  unsigned id=partida(r,k,a,b,d[0][0],0,0);
  pool[id][0x1e]=3;pool[id][0x21]=4;
  parear(r,a,b,id);
  return 1;
}

int main(void)
{
  uint32_t g[796];assert(ler()==796);
  for(unsigned i=0;i<796;i++)g[i]=ler();
  assert(fl26_swiss_brgrid(g,796)==264);
  block_test=calloc(1,0x02000000);assert(block_test);
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  *(uint32_t*)(regs[2]+0x80)=440;
  *(uint32_t*)(regs[0]+0x308)=12u<<16;
  for(unsigned i=0;i<12;i++)rec_clubs(regs[0])[i]=ler()<<14;
  assert(apf_honor_ativa());
  unsigned abertos=0;
  for(unsigned i=0;i<264;i++) {
    unsigned a=ler(),b=ler(),d=ler(),x=ler(),y=ler();
    partida(225,0,a,b,d,x,y);abertos+=x==255;
  }
  co_row_t tab[2][12];uint32_t t[2];
  assert(abertos==10 && !apf_honor_tabelas(2026,tab));
  for(unsigned i=1;i<=264;i++) if (!(pool[i][7]&0x40)) {
    pool[i][0x1c]=pool[i][0x1f]=0;pool[i][7]|=0x40;
  }
  assert(apf_honor_tabelas(2026,tab));
  assert(tab[0][1].club>>14==1261 && tab[0][1].points==49 && tab[1][1].points==49);
  assert(apf_super_campo(tab,73519u<<14,t)==2 && t[0]>>14==73519 && t[1]>>14==1261);
  assert(apf_super_campo(tab,1261u<<14,t)==1 && t[0]>>14==1261);
  unsigned copa=partida(541,54,73502,73519,339,1,0);
  parear(541,73502,73519,copa);
  apf_super_tick(2026,346);apf_super_tick(2026,346);
  assert(qtd==266 && apf_super_campeao(2026)>>14==1261);
  pool[copa][0x1c]=0;pool[copa][0x1f]=1;
  assert(apf_copa_vencedor(2026)>>14==73519);
  tab[1][0].points=50;
  assert(apf_super_campo(tab,1261u<<14,t)==2 && t[1]>>14==1260);
  tab[0][0].points=49;
  assert(apf_super_campo(tab,1261u<<14,t)==0);
  free(block_test);
  puts("Honor: 264 mandos, Olimpia vence os dois semestres. Supercopa: duas vagas da Copa, pênaltis, dupla classificação e título automático.");
}
