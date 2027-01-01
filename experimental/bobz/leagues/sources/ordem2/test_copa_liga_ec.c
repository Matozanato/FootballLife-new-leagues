#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static void lista(uint16_t,const uint32_t*,unsigned);
static char iniciar(uint16_t);
static void registrar(uint16_t);
static int year_test=2026,day_test=128;
static unsigned char* block_test;
static unsigned qtd,dates[68],aberturas,rodadas;
#include "fl26swiss.c"

static unsigned char regs[3][0x314],rounds[3][0x210],pool[68][MATCH_STRIDE];
static uint32_t primeira[8];
static unsigned campeao;

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){return r==224?regs[0]:r==ECL_GRUPOS?regs[1]:r==ECL_CHAVE?regs[2]:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){return r==ECL_CHAVE && k>=51 && k<=53?rounds[k-51]:NULL;}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}

static void lista(uint16_t r,const uint32_t* t,unsigned n)
{
  if (r!=ECL_GRUPOS && r!=224) return;
  unsigned char* b=reg_test(r);assert(n==16);
  *(uint16_t*)b=r;*(uint32_t*)(b+0x308)=n<<16;
  for (unsigned i=0;i<n;i++) rec_clubs(b)[n-1-i]=t[i];
}

static char iniciar(uint16_t r){assert(r==ECL_GRUPOS && !brreg_defer_grid(r));return 1;}
static void registrar(uint16_t r){assert(r==ECL_GRUPOS && !brreg_defer_grid(r));aberturas++;}

static unsigned partida(uint16_t r,uint8_t k,uint32_t a,uint32_t b,unsigned d,unsigned x,unsigned y)
{
  unsigned id=++qtd;assert(id<68);
  unsigned char* m=pool[id];*(uint32_t*)m=id;*(uint16_t*)(m+4)=r;m[6]=k;
  *(uint16_t*)(m+8)=year_test;dates[id]=d;
  unsigned mes=11;while(d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=d-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;
  m[0x1c]=x;m[0x1f]=y;m[7]|=0x40;
  return id;
}

static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b)
{
  assert(r==ECL_CHAVE && k==51+rodadas && n==4u>>rodadas && a==152+(int)rodadas*10 && b==a+5);
  if (!rodadas) memcpy(primeira,t,sizeof primeira);
  unsigned char* rnd=round_test(r,k);assert(rnd && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=n;
  for (unsigned i=0;i<n;i++) {
    uint32_t h=t[i*2],v=t[i*2+1];
    unsigned ida=partida(r,k,h,v,a,1,0),volta=partida(r,k,v,h,b,0,1);
    uint32_t* slot=ko_slot(rnd,i);slot[0]=h;slot[1]=v;slot[2]=ida|(volta<<16);slot[3]=i<<22;
  }
  if (n==1) campeao=t[0]>>14;
  rodadas++;
  return 1;
}

int main(void)
{
  uint32_t v[512],campo[16];unsigned n=ler();assert(n<512);
  for(unsigned i=0;i<n;i++)v[i]=ler();assert(fl26_swiss_brgrid(v,n)==48);
  n=ler();assert(n<512);for(unsigned i=0;i<n;i++)v[i]=ler();assert(fl26_swiss_brregional(v,n)==3);
  for(unsigned i=0;i<16;i++)campo[i]=ler()<<14;
  block_test=calloc(1,0x02000000);assert(block_test);
  g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;lista(224,campo,16);
  brreg_tick();assert(!aberturas && brreg_defer_grid(ECL_GRUPOS));
  for (unsigned alt=0;alt<2;alt++) {
    year_test++;day_test=128;qtd=rodadas=0;
    *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
    memset(rounds,0,sizeof rounds);memset(pool,0,sizeof pool);
    if (alt) {campo[3]=73500u<<14;campo[15]=73501u<<14;}
    lista(224,campo,16);
    brreg_tick();brreg_tick();assert(aberturas==alt+1);
    assert(br_make_group_view(brreg));
    for (unsigned g=0;g<4;g++) for (unsigned j=0;j<4;j++) {
      assert(brreg[0].ids[g][j]==campo[g*4+j]>>14);
      for (unsigned k=0;k<4;k++) if (j!=k)
        partida(ECL_GRUPOS,0,campo[g*4+j],campo[g*4+k],137,alt?j>k:j<k,alt?j<k:j>k);
    }
    day_test=152;pool[48][7]=0;brreg_tick();assert(!rodadas);
    pool[48][7]=0x40;brreg_tick();assert(rodadas==1 && br_make_group_view(brreg));
    assert(primeira[0]==campo[alt?6:5] && primeira[1]==campo[alt?3:0]);
    day_test=162;brreg_tick();assert(rodadas==2);
    day_test=172;brreg_tick();assert(rodadas==3 && qtd==62);
    day_test=177;brreg_tick();
    uint32_t w[2];assert(fl26_swiss_kept_table(ECL_CHAVE,10,w,2)==2 && w[0]==campeao && w[0]!=w[1]);
    day_test=180;brreg_tick();assert(qtd==62);
  }
  free(block_test);
  puts("Copa de la Liga: 48 jogos de grupos, 14 de mata-mata, campeao e vice e nova inscricao com dois promovidos.");
}
