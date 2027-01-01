#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int year_test=2026,day_test=340;
static unsigned char* block_test;
static unsigned qtd,datas[505];
#include "fl26swiss.c"
#include "primera_bc_join.h"

static unsigned char regs[3][0x314],pool[505][MATCH_STRIDE];
static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){return r==225?regs[0]:r==342?regs[1]:r==542?regs[2]:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){(void)r;(void)k;return NULL;}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b){
  (void)r;(void)k;(void)t;(void)n;(void)a;(void)b;abort();
}

int main(int argc,char** argv)
{
  assert(argc==2);
  assert(state_final_age(65500)==1100 && state_final_age(65505)==1100 && state_final_age(65512)==1100);
  assert(state_final_age(65506)==STATE_AGE && state_final_age(342)==STATE_AGE);
  uint32_t grade[796];assert(ler()==796);
  for(unsigned i=0;i<796;i++) grade[i]=ler();
  assert(fl26_swiss_brgrid(grade,796)==264);
  block_test=calloc(1,0x02000000);assert(block_test);g_base=1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  *(uint32_t*)(regs[2]+0x80)=440;
  *(uint32_t*)(regs[0]+0x308)=12u<<16;
  *(uint32_t*)(regs[1]+0x308)=16u<<16;
  uint32_t honor[12],inter[16],v[7],down[2],up[2];
  for(unsigned i=0;i<12;i++) honor[i]=rec_clubs(regs[0])[i]=(ler()<<14)|i;
  for(unsigned i=0;i<16;i++) inter[i]=rec_clubs(regs[1])[i]=(ler()<<14)|i;
  for(unsigned i=1;i<=504;i++) {
    unsigned a=ler(),b=ler(),d=ler(),x=ler(),y=ler();datas[i]=d;
    unsigned char* m=pool[i];*(uint32_t*)m=i;*(uint16_t*)(m+4)=i<=264?225:342;
    *(uint16_t*)(m+8)=2026;m[7]=x==255?0:0x40;
    *(uint32_t*)(m+0x14)=a<<14;*(uint32_t*)(m+0x18)=b<<14;m[0x1c]=x;m[0x1f]=y;
  }
  qtd=504;assert(apf_honor_ativa());
  apf_prof_tick(2026,340);
  assert(!fl26_swiss_apf_prof_fechamento(2026,v,7));
  unsigned pts=0,games=0;
  apf_prof_anterior(1,2026,73516,&pts,&games);assert(pts==60 && games==30);
  unsigned abertos=0;
  for(unsigned i=1;i<=264;i++) if(!(pool[i][7]&0x40)) {
    unsigned x=atoi(argv[1]);pool[i][0x1c]=x;pool[i][0x1f]=x;pool[i][7]|=0x40;abertos++;
  }
  assert(abertos==10);
  apf_prof_tick(2026,340);apf_prof_tick(2026,340);
  year_test=2027;day_test=1;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  const uint32_t esperado[]={73516,73518,73509,73505,73512,73517,73526};
  assert(fl26_swiss_apf_prof_fechamento(2026,v,7)==7);
  assert(!memcmp(v,esperado,sizeof esperado));
  pts=games=0;apf_prof_anterior(0,2026,73509,&pts,&games);assert(pts==29 && games==44);
  assert(fl26_swiss_apf_prof_fechamento(2026,v,4)==4);
  assert(!fl26_swiss_apf_prof_fechamento(2025,v,4));
  assert(cal_swap_selected(honor,12,inter,16,v+2,v,down,up,2)==2);
  for(unsigned i=0;i<2;i++) assert(up[i]>>14==v[i] && down[i]>>14==v[i+2]);
  assert(!cal_swap_selected(honor,12,inter,16,v+2,v,down,up,2));
  free(block_test);
  printf("Honor/Intermedia: 504 jogos (10 simulados em %s–%s), média trienal, troca 12/16 idempotente e três quedas retidas.\n",argv[1],argv[1]);
}
