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
static unsigned qtd,dates[60];
#include "fl26swiss.c"

static unsigned char regs[7][0x314],rounds[7][5][0x210],pool[60][MATCH_STRIDE];
static const uint16_t rids[]={CE_COPA,CE_SUPER,CE_CLASSIFICATORIA,CE_PREVIA,CE_SERIE_A,224,341};
typedef struct {unsigned r,k,d,a,b,x,y,p,q,usado;} jogo_t;
static jogo_t jogos[53];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static int idx(uint16_t r)
{
  for (unsigned i=0;i<7;i++) if (r==rids[i]) return i;
  return -1;
}
static unsigned char* reg_test(uint16_t r){int i=idx(r);return i<0?NULL:regs[i];}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  int i=idx(r);return i<0 || k<50 || k>54?NULL:rounds[i][k-50];
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static unsigned partida(jogo_t j)
{
  unsigned id=++qtd;assert(id<60);
  unsigned char* m=pool[id];*(uint16_t*)m=id;*(uint16_t*)(m+4)=j.r;m[6]=j.k;
  *(uint16_t*)(m+8)=year_test;dates[id]=j.d;
  unsigned mes=11;while(j.d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=j.d-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=j.a<<14;*(uint32_t*)(m+0x18)=j.b<<14;
  m[0x1c]=j.x;m[0x1f]=j.y;m[0x1e]=j.p;m[0x21]=j.q;
  return id;
}
static unsigned preparar(uint16_t r,uint8_t k,unsigned a,unsigned b,unsigned d)
{
  unsigned z=0;
  while(z<53 && (jogos[z].r!=r || jogos[z].k!=k || jogos[z].a!=a || jogos[z].b!=b)) z++;
  if(z==53 || jogos[z].d!=d) fprintf(stderr,"Copa Ecuador: RID %u fase %u %u v %u data %u\n",r,k,a,b,d);
  assert(z<53 && jogos[z].d==d && !jogos[z].usado);
  jogos[z].usado=1;return partida(jogos[z]);
}
static int cadastrar(uint16_t r,uint8_t k,uint32_t* t,unsigned n,const uint16_t d[][2])
{
  unsigned char* rnd=round_test(r,k);assert(rnd && d && n<=32 && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=n/2;
  for (unsigned i=0;i<n/2;i++) {
    unsigned a=t[2*i]>>14,b=t[2*i+1]>>14;
    uint32_t* s=ko_slot(rnd,i);s[0]=t[2*i];s[1]=t[2*i+1];s[3]=i<<22;
    unsigned ida=preparar(r,k,a,b,d[i][0]),volta=d[i][1]?preparar(r,k,b,a,d[i][1]):0xffff;
    s[2]=ida|(volta<<16);
  }
  return 1;
}
int main(void)
{
  unsigned v=ler();
  for (unsigned i=0;i<53;i++) {
    jogos[i].r=ler();jogos[i].k=ler();jogos[i].d=ler();jogos[i].a=ler();jogos[i].b=ler();
    jogos[i].x=ler();jogos[i].y=ler();jogos[i].p=ler();jogos[i].q=ler();
  }
  *(uint32_t*)(regs[4]+0x80)=437;
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  for (day_test=0;day_test<365;day_test++) {
    for (unsigned i=1;i<=qtd;i++) if (dates[i]<=(unsigned)day_test) pool[i][7]|=0x40;
    ce_tick(year_test,day_test);unsigned n=qtd;ce_tick(year_test,day_test);assert(n==qtd);
  }
  unsigned campeao=v?73479:2659,vice=v?2659:73479;
  if (qtd!=53) for (unsigned i=0;i<53;i++) if (!jogos[i].usado) {
    jogo_t j=jogos[i];
    fprintf(stderr,"Ausente com %u partidas: RID %u fase %u, %u v %u, dia %u\n",qtd,j.r,j.k,j.a,j.b,j.d);
  }
  assert(qtd==53 && winner_now(CE_COPA)>>14==campeao && winner_now(CE_SUPER)>>14==2659);
  for (unsigned i=0;i<53;i++) assert(jogos[i].usado);
  uint16_t rr[8];uint8_t kk[8],rd[8];
  assert(br_cp_entries(br_cp_of(CE_COPA),rr,kk,rd,8)==8 && rr[0]==1563 && rr[2]==2587 && kk[7]==54);
  uint32_t top[]={2659,1907};
  day_test=362;chsc_reter(224,top,2);
  year_test=2027;day_test=20;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  uint32_t fecho[4],t[2];
  assert(fl26_swiss_copa_ecuador_fechamento(2026,fecho,4)==4);
  assert(fecho[0]==campeao && fecho[1]==vice && fecho[2]==1907 && fecho[3]==73481);
  day_test=100;
  assert(ce_super_campo(2027,t) && t[0]>>14==73479 && t[1]>>14==2659);
  *(uint32_t*)(regs[5]+0x308)=16<<16;*(uint32_t*)(regs[6]+0x308)=12<<16;
  for (unsigned i=0;i<16;i++) rec_clubs(regs[5])[15-i]=ce_elite[i]<<14;
  for (unsigned i=0;i<12;i++) rec_clubs(regs[6])[11-i]=ce_b[i]<<14;
  rec_clubs(regs[5])[0]=79550u<<14;rec_clubs(regs[6])[0]=79551u<<14;
  uint32_t elite[16],previa[32];
  assert(ce_campo(2027,elite,previa) && elite[15]>>14==79550 && ce_existe(previa,32,79551u<<14));
  printf("Copa Ecuador: 52 jogos de Copa, 1 de Supercopa, 8 paginas, campeao %u e virada da Serie A/B\n", campeao);
  free(block_test);return 0;
}
