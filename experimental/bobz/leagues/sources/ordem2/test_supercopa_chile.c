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
static int cadastrar(uint16_t,uint8_t,uint32_t*,unsigned,const uint16_t[][2]);
static int year_test=2026,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[256];
#include "fl26swiss.c"

static const uint16_t RIDS[]={67,1091,613,68,2116,24576};
static const uint16_t KO[]={1091,613,613,68,24576};
static const uint8_t KINDS[]={54,52,54,54,53};
static unsigned char regs[6][0x314],rondas[5][0x210],pool[256][MATCH_STRIDE];

static unsigned char* reg_test(uint16_t r)
{
  for (unsigned i=0;i<6;i++) if (RIDS[i]==r) return regs[i];
  return NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  for (unsigned i=0;i<5;i++) if (KO[i]==r && KINDS[i]==k) return rondas[i];
  return NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static unsigned partida(unsigned rid,unsigned k,unsigned dia,uint32_t a,uint32_t b,unsigned x,unsigned y,unsigned p1,unsigned p2)
{
  unsigned id=++qtd;assert(id<256 && a && b && a!=b);
  unsigned char* m=pool[id];
  *(uint16_t*)m=id;*(uint16_t*)(m+4)=rid;m[6]=k;*(uint16_t*)(m+8)=year_test;
  unsigned mes=11;while(dia<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=dia-MONTH0[mes]+1;dates[id]=dia;
  *(uint32_t*)(m+0x14)=a<<14;*(uint32_t*)(m+0x18)=b<<14;
  m[0x1c]=x;m[0x1f]=y;m[0x1e]=p1;m[0x21]=p2;
  return id;
}
static void duelo(unsigned rid,unsigned kind,unsigned slot,unsigned dia,uint32_t a,uint32_t b,
                  unsigned x,unsigned y,unsigned p1,unsigned p2)
{
  unsigned char* r=round_test(rid,kind);assert(r);
  *(uint16_t*)r=rid;r[0x204]=slot+1;
  uint32_t* s=ko_slot(r,slot);s[0]=a<<14;s[1]=b<<14;s[3]=slot<<22;
  s[2]=0xffff0000u|partida(rid,kind,dia,a,b,x,y,p1,p2);
}
static int cadastrar(uint16_t rid,uint8_t kind,uint32_t* times,unsigned n,const uint16_t d[][2])
{
  assert(n==(rid==613 && kind==52?4u:2u) && d && !ko_slots(round_test(rid,kind)));
  if (rid==1091) {
    assert(kind==54 && d[0][0]>=342 && d[0][0]<=344 && times[0]>>14==1256 && times[1]>>14==2209);
    duelo(rid,kind,0,d[0][0],1256,2209,1,1,3,4);
  } else if (year_test==2026) {
    if (kind==52) {
      assert(times[0]>>14==2545 && times[1]>>14==2191 && times[2]>>14==2707 && times[3]>>14==5980);
      assert(d[0][0]==19 && d[1][0]==20);
      duelo(rid,kind,0,19,2545,2191,2,4,0,0);duelo(rid,kind,1,20,2707,5980,3,2,0,0);
    } else {
      assert(d[0][0]==24 && times[0]>>14==2707 && times[1]>>14==2191);
      duelo(rid,kind,0,24,2707,2191,0,0,8,7);
    }
  } else if (kind==52) {
    assert(times[0]>>14==1256 && times[1]>>14==2191 && times[2]>>14==2209 && times[3]>>14==2707);
    duelo(rid,kind,0,d[0][0],1256,2191,1,0,0,0);duelo(rid,kind,1,d[1][0],2209,2707,1,2,0,0);
  } else {
    assert(times[0]>>14==1256 && times[1]>>14==2707 && d[0][0]==24);
    duelo(rid,kind,0,24,1256,2707,1,0,0,0);
  }
  return 1;
}
static void tick(int inicio,int fim)
{
  for (day_test=inicio;day_test<=fim;day_test++) {
    for (unsigned i=1;i<=qtd;i++) if (dates[i]<=(unsigned)day_test) pool[i][7]|=0x40;
    chsc_tick(year_test,day_test);unsigned n=qtd;
    chsc_tick(year_test,day_test);assert(qtd==n);
  }
}
int main(void)
{
  uint32_t liga[]={1,2,3,4},s[4];
  assert(chsc_vagas(liga,(uint32_t[]){5,6},(uint32_t[]){7,8},s) && s[2]==5 && s[3]==7);
  assert(chsc_vagas(liga,(uint32_t[]){1,6},(uint32_t[]){2,8},s) && s[2]==6 && s[3]==8);
  assert(chsc_vagas(liga,(uint32_t[]){1,2},(uint32_t[]){2,1},s) && s[2]==3 && s[3]==4);
  assert(chsc_vagas(liga,(uint32_t[]){5,6},(uint32_t[]){5,8},s) && s[2]==5 && s[3]==8);
  assert(chsc_vagas(liga,(uint32_t[]){1,7},(uint32_t[]){7,8},s) && s[2]==3 && s[3]==7);
  assert(!chsc_vagas(liga,(uint32_t[]){1,1},(uint32_t[]){2,8},s));
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  *(uint32_t*)(regs[1]+0x80)=23;*(uint32_t*)(regs[2]+0x80)=511;*(uint32_t*)(regs[4]+0x80)=56;
  tick(16,29);
  uint32_t campeao,vice;
  assert(qtd==3 && chcup_edicao(613,54,2026,1,0,&campeao,&vice));
  assert(campeao>>14==2707 && vice>>14==2191);
  const uint32_t times[]={1256,2209,2191,2707,5980,2541,2545,2699,2551,2546,2208,2192,2544,2709,2548,2553};
  for (unsigned a=0;a<16;a++) for (unsigned b=0;b<16;b++) if (a!=b) {
    unsigned n=a==0 || b==0?3:2;
    unsigned x=a<b?n:0,y=b<a?n:0;
    if (a+b==1) x=y=0;
    partida(67,0,339,times[a],times[b],x,y,0,0);
  }
  brreg_count=1;
  brreg[0]=(brreg_t){.league=23552,.cup=24576,.year=2026,.first_year=2026,.active=1,.nphases=2,
                     .phases={{0},{.count=1}}};
  duelo(24576,53,0,317,2707,2541,3,0,0,0);
  duelo(68,54,0,346,1256,2191,3,0,0,0);
  int cp=br_cp_of(1091);
  assert(!ch1_campeao(2026));
  tick(317,359);
  uint16_t reg;uint8_t tipo,rodada;
  assert(cp>=0 && br_cp_entries(cp,&reg,&tipo,&rodada,1)==1 && reg==1091 && tipo==54);
  assert(ch1_campeao(2026)>>14==2209);
  chcup_tick(2026,360);
  qtd=0;memset(rondas,0,sizeof rondas);memset(pool,0,sizeof pool);
  year_test=2027;*(uint16_t*)(block_test+TODAY_OFF+8)=2027;
  day_test=15;assert(chsc_campo(2027,s));
  tick(16,29);
  assert(qtd==3 && chcup_edicao(613,54,2027,1,0,&campeao,&vice));
  assert(campeao>>14==1256 && vice>>14==2707);
  printf("Supercopa: três jogos de 2026 com pênaltis, decisão da Primera e quatro classificados em janeiro de 2027\n");
  free(block_test);return 0;
}
