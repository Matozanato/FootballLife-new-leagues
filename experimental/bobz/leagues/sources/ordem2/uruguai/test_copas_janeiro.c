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
static int year_test=2026,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[20];
#include "fl26swiss.c"

static unsigned char regs[3][0x314],rounds[5][0x210],pool[20][MATCH_STRIDE];
typedef struct {unsigned r,k,d,a,b,x,y,p,q,usado;} jogo_t;
static jogo_t jogos[16];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){return r==UR_SUPER?regs[0]:r==UR_LIGACUP?regs[1]:r==UR1_FINAL?regs[2]:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  if (r==UR_SUPER && k==54) return rounds[0];
  return r==UR_LIGACUP && k>=51 && k<=54?rounds[k-50]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static unsigned partida(jogo_t j)
{
  unsigned id=++qtd;assert(id<20);
  unsigned char* m=pool[id];*(uint16_t*)m=id;*(uint16_t*)(m+4)=j.r;m[6]=j.k;
  *(uint16_t*)(m+8)=year_test;dates[id]=j.d;
  unsigned mes=11;while(j.d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=j.d-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=j.a<<14;*(uint32_t*)(m+0x18)=j.b<<14;
  m[0x1c]=j.x;m[0x1f]=j.y;m[0x1e]=j.p;m[0x21]=j.q;
  return id;
}
static int cadastrar(uint16_t r,uint8_t k,uint32_t* t,unsigned n,const uint16_t d[][2])
{
  unsigned char* rnd=round_test(r,k);assert(rnd && d && n<=16 && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=n/2;
  for (unsigned i=0;i<n/2;i++) {
    unsigned a=t[2*i]>>14,b=t[2*i+1]>>14,z=0;
    while(z<16 && (jogos[z].r!=r || jogos[z].k!=k || jogos[z].a!=a || jogos[z].b!=b)) z++;
    assert(z<16 && jogos[z].d==d[i][0] && !jogos[z].usado && !d[i][1]);jogos[z].usado=1;
    uint32_t* s=ko_slot(rnd,i);s[0]=t[2*i];s[1]=t[2*i+1];s[3]=i<<22;
    s[2]=partida(jogos[z])|0xffff0000u;
  }
  return 1;
}
int main(void)
{
  unsigned duplicada=ler();
  for (unsigned i=0;i<16;i++) {
    jogos[i].r=ler();jogos[i].k=ler();jogos[i].d=ler();jogos[i].a=ler();jogos[i].b=ler();
    jogos[i].x=ler();jogos[i].y=ler();jogos[i].p=ler();jogos[i].q=ler();
  }
  *(uint32_t*)(regs[1]+0x80)=835;*(uint32_t*)(regs[2]+0x80)=234;
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  for (day_test=0;day_test<40;day_test++) {
    for (unsigned i=1;i<=qtd;i++) if (dates[i]<=(unsigned)day_test) pool[i][7]|=0x40;
    ur_copas_tick(year_test,day_test);unsigned n=qtd;ur_copas_tick(year_test,day_test);assert(n==qtd);
  }
  assert(qtd==16-duplicada && winner_now(UR_SUPER)>>14==1263);
  assert(winner_now(UR_LIGACUP)>>14==(duplicada?1263u:73579u));
  uint16_t rr[4];uint8_t kk[4],rd[4];
  assert(br_cp_entries(br_cp_of(UR_LIGACUP),rr,kk,rd,4)==4-duplicada);
  day_test=345;uint32_t fecho[20]={73584,1263,1263,73587};
  chsc_reter(UR1_FINAL,fecho,20);
  year_test=2027;day_test=20;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  uint32_t campo[2];assert(ur_super_campo(2027,campo) && campo[0]>>14==73584 && campo[1]>>14==1263);
  day_test=21;fecho[0]=1263;chsc_reter(UR1_FINAL,fecho,20);
  assert(ur_super_campo(2027,campo) && campo[0]>>14==1263 && campo[1]>>14==73587);
  assert(!ur_copa_jan_vencedor(UR_LIGACUP,2027));
  printf("Copas AUF %u: %u jogos, vaga da Supercopa e titulo compartilhado quando a final coincide\n",duplicada,qtd);
  free(block_test);return 0;
}
