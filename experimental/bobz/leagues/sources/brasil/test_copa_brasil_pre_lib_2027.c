#include <assert.h>
#include <stdint.h>
#include <stdio.h>
static unsigned char* partidas(uint32_t*);
static int gravar(uint16_t,uint8_t,uint32_t*,unsigned,uint16_t,uint16_t,const uint16_t[][2]);
#ifdef BRCUP_ABERTURA_TEST
static int abertura_salva(uint32_t*);
#endif
#include "fl26swiss.c"

static unsigned char pool[6][MATCH_STRIDE];
static int bloqueado;

static unsigned char* partidas(uint32_t* cap)
{
  *cap=6;
  return pool[0];
}

static int gravar(uint16_t reg,uint8_t kind,uint32_t* times,unsigned n,uint16_t d1,uint16_t d2,const uint16_t v[][2])
{
  assert(reg==brcup.reg && kind==0x30 && n==6 && d1==54 && d2==61 && times[1]==1002u<<14);
  assert(v[0][1]==110);
  if (bloqueado) assert(v[0][0]>75);
  else assert(v[0][0]==75);
  assert(v[1][0]==54 && v[1][1]==61);
  assert(v[2][0]==75 && v[2][1]==110);
  return 1;
}

static void criar(unsigned slot,unsigned rid,unsigned ano,unsigned casa,unsigned fora,unsigned mes,unsigned dia)
{
  unsigned char* m=pool[slot];
  *(uint16_t*)m=slot;*(uint16_t*)(m+4)=rid;*(uint16_t*)(m+8)=ano;
  *(uint32_t*)(m+0x14)=casa<<14;*(uint32_t*)(m+0x18)=fora<<14;
  m[10]=mes;m[11]=dia;
}

#ifdef BRCUP_ABERTURA_TEST
static int modo;
static int abertura_salva(uint32_t* ids)
{
  if (!modo) return 0;
  memcpy(ids,modo==1?brcup_inscritos_anterior:brcup.ids,36*sizeof *ids);
  return 1;
}

static void testar_abertura(void)
{
  for (unsigned i=0;i<128;i++) assert(scanf("%u",brcup.ids+i)==1);
  brcup.season=brcup.first_season;
  assert(!brcup_abertura_anterior(brcup.season));
  modo=1;assert(brcup_abertura_anterior(brcup.season));
  brcup.campo_anterior=1;assert(brcup_ids()==brcup_inscritos_anterior);
  modo=2;assert(!brcup_abertura_anterior(brcup.season));
  modo=0;
  unsigned j;
  for (j=0;j<36;j+=2)
    if (!brcup_has(brcup.ids,36,brcup_inscritos_anterior[j]) ||
        !brcup_has(brcup.ids,36,brcup_inscritos_anterior[j+1])) break;
  assert(j<36);
  uint32_t a=brcup_inscritos_anterior[j],b=brcup_inscritos_anterior[j+1];
  criar(0,brcup.reg,brcup.first_season,a,b,1,6);
  pool[0][6]=brcup_kinds[0][0];
  assert(brcup_abertura_anterior(brcup.season));
  assert(!brcup_abertura_anterior(brcup.season+2));
}
#endif

int main(void)
{
  brcup.reg=31;brcup.year=2027;brcup.first_season=2026;
  brcup.day[4][0]=54;brcup.day[4][1]=61;brcup.day[4][2]=75;brcup.day[4][3]=110;
  memset(pool,255,sizeof pool);
  criar(0,8,2027,1001,1500,2,24);
  criar(1,1032,2027,1006,1501,3,3);
  criar(2,8,2026,1003,1500,2,24);
  criar(3,9,2027,1004,1500,4,21);
  criar(4,8,2027,1002,1502,3,3);
  uint32_t times[]={1001u<<14,1002u<<14,1003u<<14,1004u<<14,1005u<<14,1006u<<14};
  uint16_t datas[][2]={{54,61},{54,61},{54,61}};
  assert(!brcup_pre_libertadores(times,3,2028,datas));
  uint16_t abertura[][2]={{54,61},{54,61},{54,61}};
  assert(brcup_pre_libertadores(times,3,2026,abertura)==1 && abertura[1][0]==75);
  assert(brcup_pre_libertadores(times,3,2027,datas)==2);
  assert(datas[0][0]==75 && datas[1][0]==54 && datas[2][0]==75);
  assert(brreg_schedule_dates(brcup.reg,0x30,times,3,2027,53,54,61,131,"teste",datas)==1);
  bloqueado=1;
  criar(5,25,2027,1001,1540,3,17);
  assert(brreg_schedule_dates(brcup.reg,0x30,times,3,2027,53,54,61,131,"teste",datas)==1);
#ifdef BRCUP_ABERTURA_TEST
  testar_abertura();
  puts("Copa do Brasil 2027: fase 1 antiga integral ou parcial relida sem trocar a lista do save.");
#endif
  puts("Copa do Brasil 2027: dois confrontos protegidos na fase 5, sem usar as duas datas da Pré-Libertadores.");
}
