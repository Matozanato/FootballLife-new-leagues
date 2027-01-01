#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int agendar_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int,int,int,int,const uint16_t[][2]);
static int year_test=2026,day_test,dates[76];
static unsigned char* block_test;
#include "fl26swiss.c"

static unsigned char regbuf[0x314],rd[3][0x210],pool[9][MATCH_STRIDE];
static unsigned qtd,inseridos;
static unsigned char* reg_test(uint16_t r){return r==OFI_SUPER?regbuf:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  if (r==OFI_A_CUP) return k==53?rd[1]:NULL;
  if (k!=54) return NULL;
  return r==OFI_SUPER?rd[0]:r==OFIB_PRE?rd[2]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)t;(void)n;(void)a;(void)b;abort();
}

static uint16_t jogo(uint16_t r,uint32_t h,uint32_t a,unsigned x,unsigned y,unsigned p,unsigned q)
{
  unsigned id=++qtd;assert(id<9);
  unsigned char* m=pool[id];
  *(uint32_t*)m=id;*(uint16_t*)(m+4)=r;m[6]=r==OFI_A_CUP?53:54;m[7]=0x40;
  *(uint16_t*)(m+8)=year_test;
  *(uint32_t*)(m+0x14)=h;*(uint32_t*)(m+0x18)=a;
  m[0x1c]=x;m[0x1f]=y;m[0x1e]=p;m[0x21]=q;
  return (uint16_t)id;
}

static void final(uint16_t r,uint32_t h,uint32_t a,uint16_t ida,uint16_t volta)
{
  unsigned char* rodada=round_test(r,r==OFI_A_CUP?53:54);
  *(uint16_t*)rodada=r;rodada[0x204]=1;
  uint32_t* slot=ko_slot(rodada,0);
  slot[0]=h;slot[1]=a;slot[3]=0;
  uint16_t* pernas=(uint16_t*)(slot+2);
  pernas[0]=ida;pernas[1]=volta;
}

static int agendar_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int ano,int hoje,
                        int primeiro,int volta,int limite,const uint16_t d[][2])
{
  int esperado=ano==2026?121:113;
  assert(r==OFI_SUPER && k==54 && n==1 && ano==year_test);
  assert(hoje==esperado && primeiro==esperado && !volta && limite==esperado+(ano!=2026));
  assert(d[0][0]==esperado && !d[0][1]);
  if (ano==2026) {
    assert(t[0]>>14==78829 && t[1]>>14==78821);
    final(r,t[0],t[1],jogo(r,t[0],t[1],1,3,0,0),0xffff);
  } else {
    assert(t[0]>>14==78829 && t[1]>>14==78850);
    final(r,t[0],t[1],jogo(r,t[0],t[1],1,1,4,5),0xffff);
  }
  inseridos++;
  return 1;
}

int main(void)
{
  block_test=calloc(1,0x02000000);assert(block_test);g_base=1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  assert(!ofi_super_ativa());*(uint32_t*)(regbuf+0x80)=843;
  assert(ofi_super_ativa() && br_cp_reg(BR_LOCAL_CP+31)==OFI_SUPER);
  uint32_t t[3];assert(ofi_super_campo(2027,t) && t[0]>>14==78817 && t[1]>>14==78850);
  assert(!ofi_super_campo(2028,t));
  day_test=120;ofi_super_tick(2026,day_test);assert(!inseridos);
  day_test=121;ofi_super_tick(2026,day_test);ofi_super_tick(2026,day_test);
  assert(inseridos==1 && ofi_super_campeao(2026)>>14==78821);
  uint16_t rid;uint8_t kind,face;
  assert(br_cp_entries(BR_LOCAL_CP+31,&rid,&kind,&face,1)==1 && rid==OFI_SUPER && kind==54 && face==0);
  brreg_count=1;
  brreg[0]=(brreg_t){.league=OFI_A,.cup=OFI_A_CUP,.year=2026,.first_year=2026,.nphases=4};
  brreg[0].phases[3]=(brreg_phase_t){.count=1,.second=1};
  const uint32_t a=78829u<<14,b=78817u<<14,c=78850u<<14,d=78821u<<14;
  uint16_t ida=jogo(OFI_A_CUP,a,b,2,0,0,0),volta=jogo(OFI_A_CUP,b,a,1,0,0,0);
  final(OFI_A_CUP,a,b,ida,volta);
  day_test=250;ofi_super_tick(2026,day_test);
  assert(!fl26_swiss_kept_table(OFI_SUPER_ORIGEM,365,t,3));
  ida=jogo(OFIB_PRE,c,d,0,1,0,0);volta=jogo(OFIB_PRE,d,c,0,3,0,0);
  final(OFIB_PRE,c,d,ida,volta);
  ofi_super_tick(2026,day_test);
  assert(fl26_swiss_kept_table(OFI_SUPER_ORIGEM,365,t,3)==3 && t[0]==2026 && t[1]==78829 && t[2]==78850);
  memset(rd,0,sizeof rd);
  year_test=2027;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  day_test=112;ofi_super_tick(2027,day_test);assert(inseridos==1);
  day_test=113;ofi_super_tick(2027,day_test);ofi_super_tick(2027,day_test);
  assert(inseridos==2 && ofi_super_campeao(2027)>>14==78850);
  assert(!ofi_super_campeao(2026));
  free(block_test);
  puts("Supercopa OFI: Polancos 3–1 em 2026, dois campeões retidos, campeão alternativo e pênaltis em 2027.");
}
