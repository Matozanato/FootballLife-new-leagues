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
static unsigned qtd,dates[64];
#include "fl26swiss.c"

static unsigned char regs[4][0x314],rounds[7][0x210],pool[64][MATCH_STRIDE];
typedef struct {unsigned r,k,d,a,b,x,y,p,q,usado;} jogo_t;
static jogo_t jogos[63];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r)
{
  return r==CA_CUP?regs[0]:r==CA_A?regs[1]:r==CA_B?regs[2]:r==NA_KO?regs[3]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  if (k==50 && r==CA_A) return rounds[0];
  if (k==50 && r==CA_B) return rounds[1];
  return r==CA_CUP && k>=50 && k<=54?rounds[k-48]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static unsigned partida(jogo_t j)
{
  unsigned id=++qtd;assert(id<64);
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
  unsigned char* rnd=round_test(r,k);assert(rnd && d && n<=32 && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=n/2;
  for (unsigned i=0;i<n/2;i++) {
    unsigned a=t[2*i]>>14,b=t[2*i+1]>>14,z=0;
    while(z<63 && (jogos[z].r!=r || jogos[z].k!=k || jogos[z].a!=a || jogos[z].b!=b)) z++;
    assert(z<63 && jogos[z].d==d[i][0] && !jogos[z].usado && !d[i][1]);jogos[z].usado=1;
    uint32_t* s=ko_slot(rnd,i);s[0]=t[2*i];s[1]=t[2*i+1];s[3]=i<<22;
    s[2]=partida(jogos[z])|0xffff0000u;
  }
  return 1;
}
int main(void)
{
  unsigned v=ler();
  for (unsigned i=0;i<63;i++) {
    jogos[i].r=ler();jogos[i].k=ler();jogos[i].d=ler();jogos[i].a=ler();jogos[i].b=ler();
    jogos[i].x=ler();jogos[i].y=ler();jogos[i].p=ler();jogos[i].q=ler();
  }
  for (unsigned i=0;i<3;i++) *(uint32_t*)(regs[i]+0x80)=49;
  *(uint32_t*)(regs[3]+0x80)=218;
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  for (day_test=0;day_test<365;day_test++) {
    for (unsigned i=1;i<=qtd;i++) if (dates[i]<=(unsigned)day_test) pool[i][7]|=0x40;
    ca_tick(year_test,day_test);unsigned n=qtd;ca_tick(year_test,day_test);assert(n==qtd);
  }
  unsigned campeao=v?jogos[62].b:jogos[62].a,vice=v?jogos[62].a:jogos[62].b;
  assert(qtd==63 && winner_now(CA_CUP)>>14==campeao);
  for (unsigned i=0;i<63;i++) assert(jogos[i].usado);
  uint16_t rr[7];uint8_t kk[7],rd[7];
  assert(br_cp_entries(br_cp_of(CA_CUP),rr,kk,rd,7)==7);
  assert(rr[0]==CA_A && rr[1]==CA_B && rr[6]==CA_CUP && kk[6]==54);

  uint32_t elite[30],na[21]={71967,73334};
  memcpy(elite,ca_projetado,sizeof elite);
  memcpy(na+6,ca_projetado+30,15*sizeof *na);
  year_test=2027;day_test=14;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  uint32_t campo[64],fecho[2];
  assert(fl26_swiss_copa_argentina_fechamento(2026,fecho,2)==2 && fecho[0]==campeao && fecho[1]==vice);
  assert(ca_campo(2027,campo) && !ca_campo(2028,campo));
  for (unsigned i=0;i<64;i++) {
    assert(has_club(campo,64,ca_projetado[i]<<14) && !has_club(campo,i,campo[i]));
  }
  year_test=2026;day_test=362;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  elite[0]=247;na[1]=248;
  chsc_reter(CA_ELITE,elite,30);chsc_reter(NA_KO,na,21);
  chsc_reter(METRO_REDUCIDO,ca_projetado+45,5);chsc_reter(PC_CHAVE,ca_projetado+50,4);
  chsc_reter(FA_REV,ca_projetado+54,10);
  year_test=2027;day_test=14;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  assert(fl26_swiss_nacional_fechamento(2026,na,21)==21);
  assert(ca_campo(2027,campo) && has_club(campo,64,247u<<14) && !has_club(campo,64,248u<<14));
  assert(!has_club(campo,64,ca_projetado[0]<<14));
  for (unsigned i=0;i<64;i++) assert(!has_club(campo,i,campo[i]));
  printf("Copa Argentina: %u jogos, campeao %u, vice %u, sete paginas e virada com 64 vagas\n",qtd,campeao,vice);
  free(block_test);return 0;
}
