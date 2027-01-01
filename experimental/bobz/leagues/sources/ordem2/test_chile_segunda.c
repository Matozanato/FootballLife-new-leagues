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
static void lista(uint16_t,const uint32_t*,unsigned);
static void grupo(uint16_t,const uint32_t*);
static int year_test=2026,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[172];
#include "fl26swiss.c"
#include "primera_bc_join.h"

typedef struct {unsigned rid,day,round,a,b,x,y;} jogo_t;
static jogo_t partidas[168],repescagem[2];
static unsigned char regs[6][0x314],rondas[2][0x210],pool[172][MATCH_STRIDE];
static unsigned eliminados[2],vencedor,variacao,candidatos[2];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r)
{
  for (unsigned i=0;i<4;i++) if (ch3_regs[i]==r) return regs[i];
  return r==339?regs[4]:r==5459?regs[5]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  return r==5459 && (k==52 || k==54)?rondas[k==54]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static void lista(uint16_t rid,const uint32_t* times,unsigned n)
{
  unsigned char* r=reg_test(rid);assert(r && n<=14);
  *(uint32_t*)(r+0x308)=n<<16;
  memcpy(rec_clubs(r),times,n*sizeof *times);
}
static unsigned jogo(unsigned rid,unsigned kind,unsigned d,uint32_t a,uint32_t b,unsigned x,unsigned y)
{
  unsigned id=++qtd;
  assert(id<172 && d<365 && a!=b && a>>14 && b>>14);
  unsigned char* m=pool[id];
  *(uint16_t*)m=id;*(uint16_t*)(m+4)=rid;m[6]=kind;*(uint16_t*)(m+8)=year_test;
  unsigned mes=11;while(d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=d-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;
  m[0x1c]=x;m[0x1f]=y;dates[id]=d;
  return id;
}
static int cadastrar(uint16_t rid,uint8_t kind,uint32_t* times,unsigned n,const uint16_t d[][2])
{
  unsigned char* r=round_test(rid,kind);assert(r && !ko_slots(r) && n==2 && d);
  *(uint16_t*)r=rid;r[0x204]=1;
  uint32_t* s=ko_slot(r,0);s[0]=times[0];s[1]=times[1];
  uint16_t* ids=(uint16_t*)(s+2);
  if (kind==52) {
    for (unsigned i=0;i<2;i++) {
      jogo_t m=repescagem[i];
      assert(times[i]>>14==m.a && times[i^1]>>14==m.b && d[0][i]==m.day);
      ids[i]=jogo(rid,kind,m.day,times[i],times[i^1],m.x,m.y);
    }
  } else {
    assert(variacao==1 && times[0]>>14==candidatos[0] && times[1]>>14==candidatos[1]);
    assert(d[0][0]==338 && d[0][1]==0);
    ids[0]=jogo(rid,kind,338,times[0],times[1],1,1);ids[1]=0xffff;
    pool[ids[0]][0x1e]=2;pool[ids[0]][0x21]=4;
  }
  return 1;
}
static void grupo(uint16_t rid,const uint32_t* times)
{
  lista(rid,times,7);
  const brgrid_t* grade=NULL;
  for (int i=0;i<brgrid_count;i++) if (brgrid[i].reg==rid) grade=brgrid+i;
  assert(grade && grade->count==42);
  for (unsigned i=0;i<42;i++) {
    const brgrid_pair_t* p=grade->pairs+i;
    unsigned a=grade->ids[p->home],b=grade->ids[p->away],j=0;
    while (j<168 && (partidas[j].rid!=rid || partidas[j].a!=a || partidas[j].b!=b)) j++;
    assert(j<168 && partidas[j].round==p->md+1u);
    jogo_t m=partidas[j];
    jogo(rid,0,m.day,a<<14,b<<14,m.x,m.y);
  }
}
static jogo_t ler_jogo(void)
{
  jogo_t m;
  m.rid=ler();m.day=ler();m.round=ler();m.a=ler();m.b=ler();m.x=ler();m.y=ler();
  return m;
}
int main(void)
{
  variacao=ler();year_test=ler();vencedor=ler();eliminados[0]=ler();eliminados[1]=ler();
  candidatos[0]=ler();candidatos[1]=ler();
  uint32_t base[14];for (unsigned i=0;i<14;i++)base[i]=ler()<<14;
  for (unsigned i=0;i<168;i++)partidas[i]=ler_jogo();
  for (unsigned i=0;i<2;i++)repescagem[i]=ler_jogo();
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  *(uint32_t*)(regs[5]+0x80)=225;
  lista(339,base,14);
  uint32_t fim[3];assert(!fl26_swiss_ch3_fechamento(year_test,fim,3));
  for (day_test=75;day_test<365;day_test++) {
    for (unsigned i=1;i<=qtd;i++) if (dates[i]<=(unsigned)day_test) pool[i][7]|=0x40;
    ch3_tick(year_test,day_test);
    unsigned n=qtd;
    ch3_tick(year_test,day_test);
    assert(qtd==n);
  }
  assert(qtd==170u+(variacao==1));
  assert(!br_reg_matches(CH3_BASE,year_test,NULL));
  assert(fl26_swiss_ch3_fechamento(year_test,fim,3)==3 && winner_now(CH3_BASE)>>14==vencedor);
  assert(fim[0]==vencedor && fim[1]==eliminados[0] && fim[2]==eliminados[1]);
  brgrid_count=0;
  assert(fl26_swiss_ch3_fechamento(year_test,fim,3)==3 && fim[0]==vencedor);
  qtd=0;int anterior=year_test++;
  day_test=2;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  assert(fl26_swiss_ch3_fechamento(anterior,fim,3)==3 && fim[0]==vencedor && fim[2]==eliminados[1]);
  assert(!fl26_swiss_ch3_fechamento(year_test,fim,3));
  uint32_t sup[16],downs[2]={72115},sai[2],entra[2];
  for (unsigned i=0;i<16;i++)sup[i]=(72100u+i)<<14;
  assert(cal_swap_selected(sup,16,base,14,downs,fim,sai,entra,1)==1);
  assert(sup[15]>>14==vencedor && sai[0]>>14==downs[0] && entra[0]>>14==vencedor);
  assert(!cal_swap_selected(sup,16,base,14,downs,fim,sai,entra,1));
  lista(339,base,14);uint32_t zonas[2][7];assert(ch3_zonas(zonas));
  assert(has_club(zonas[0],7,downs[0]<<14) || has_club(zonas[1],7,downs[0]<<14));
  free(block_test);
  printf("Segunda Chile %u: %u jogos, campeão %u, descensos %u/%u e virada valida\n",
         variacao,170u+(variacao==1),vencedor,eliminados[0],eliminados[1]);
  return 0;
}
