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
static int year_test=2027,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[300],variar;
#include "fl26swiss.c"

static unsigned char regs[3][0x314],rounds[4][0x210],pool[300][MATCH_STRIDE];
static uint32_t times[16];
static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){return r==224?regs[0]:r==EC27_PERMANENCIA?regs[1]:r==EC27_CHAVE?regs[2]:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  return r==EC27_CHAVE && k>=51 && k<=54?rounds[k-51]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static unsigned partida(uint16_t r,unsigned k,unsigned d,uint32_t a,uint32_t b,unsigned g,unsigned h,unsigned p,unsigned q)
{
  unsigned id=++qtd;assert(id<300);
  unsigned char* m=pool[id];*(uint16_t*)m=id;*(uint16_t*)(m+4)=r;m[6]=k;
  *(uint16_t*)(m+8)=year_test;dates[id]=d;
  unsigned mes=11;while(d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=d-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;
  m[0x1c]=g;m[0x1f]=h;m[0x1e]=p;m[0x21]=q;return id;
}
static unsigned pos(uint32_t t)
{
  unsigned i=0;while(i<16 && !same_club(t,times[i]))i++;
  assert(i<16);return i;
}
static int cadastrar(uint16_t r,uint8_t k,uint32_t* t,unsigned n,const uint16_t d[][2])
{
  unsigned char* rnd=round_test(r,k);assert(rnd && d && n<=8 && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=n/2;
  for(unsigned i=0;i<n/2;i++) {
    uint32_t a=t[i*2],b=t[i*2+1];
    if (k==51) { assert(!d[i][1] && pos(a)>=4 && pos(a)<=7 && pos(b)==15-pos(a)); }
    if (k==52) { assert(d[i][1] && pos(b)<4 && pos(a)==7-pos(b)); }
    if (k==53) assert(pos(a)>pos(b) && pos(a)<4);
    uint32_t* q=ko_slot(rnd,i);q[0]=a;q[1]=b;q[3]=i<<22;
    unsigned ida=partida(r,k,d[i][0],a,b,0,0,k==51?2:0,k==51?3:0);
    unsigned volta=d[i][1]?partida(r,k,d[i][1],b,a,0,0,variar?2:3,variar?3:2):0xffff;
    q[2]=ida|(volta<<16);
  }
  return 1;
}
int main(void)
{
  variar=ler();
  for (unsigned i=0;i<16;i++) times[i]=ler()<<14;
  *(uint32_t*)(regs[2]+0x80)=227;*(uint32_t*)(regs[0]+0x308)=16<<16;*(uint32_t*)(regs[1]+0x308)=4<<16;
  memcpy(rec_clubs(regs[0]),times,sizeof times);memcpy(rec_clubs(regs[1]),times+12,4*sizeof times[0]);
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  assert(ec27_dia(224,2026,15,174)==174 && ec27_dia(224,2027,15,174)==184);
  assert(ec_pool_ativo(11264,2026) && !ec_pool_ativo(11264,2027) && ec_pool_ativo(1248,2027));
  uint32_t grade[40]={EC27_PERMANENCIA,4|BRGRID_RETURN|BRGRID_REPLACE,6,12};
  const unsigned pares[6][2]={{0,3},{1,2},{2,0},{3,1},{0,1},{2,3}};
  for (unsigned i=0;i<12;i++) {
    unsigned x=i<6?0:1;
    grade[4+3*i]=i/2+1;grade[5+3*i]=times[12+pares[i%6][x]]>>14;grade[6+3*i]=times[12+pares[i%6][1-x]]>>14;
  }
  uint32_t poolcfg[]={224,EC27_PERMANENCIA,292,6,2027,13,14,15,16};
  assert(fl26_swiss_brgrid(grade,40)==12 && fl26_swiss_brstate_pool(poolcfg,9)==1);
  for (unsigned a=0;a<16;a++) for (unsigned b=0;b<16;b++) if (a!=b)
    partida(224,0,280,times[a],times[b],a<b,b<a,0,0);
  for (unsigned i=0;i<12;i++) {
    unsigned a=grade[5+3*i],b=grade[6+3*i],t=times[15]>>14;
    unsigned w=variar && (a==t || b==t)?t:(a<b?a:b);
    partida(EC27_PERMANENCIA,0,292+(i/2)*7,a<<14,b<<14,a==w?5:0,b==w?5:0,0,0);
  }
  for (day_test=0;day_test<365;day_test++) {
    for (unsigned i=1;i<=qtd;i++) if (dates[i]<=(unsigned)day_test) pool[i][7]|=0x40;
    ec27_tick(year_test,day_test);unsigned n=qtd;ec27_tick(year_test,day_test);assert(n==qtd);
  }
  assert(qtd==270 && winner_now(224)>>14==times[variar?3:0]>>14);
  uint32_t order[18];uint8_t jog[16];
  assert(fl26_swiss_ec_table(224,2027,order,jog,16)==16 && jog[11]==30 && jog[15]==36);
  assert(order[0]==times[0] && order[15]==times[variar?14:15]);
  year_test=2028;day_test=20;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  assert(fl26_swiss_ec27_fechamento(2027,order,18)==18 && order[2]==times[0]>>14);
  printf("Equador 2027: %u partidas, 18 mata-matas, vantagem na chave, dois descensos no quadrangular (%u)\n",qtd,variar);
  free(block_test);return 0;
}
