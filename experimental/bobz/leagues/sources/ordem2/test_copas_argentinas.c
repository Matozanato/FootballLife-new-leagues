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
static unsigned qtd,dates[20],repetido;
#include "fl26swiss.c"

static unsigned char regs[6][0x314],rounds[6][5][0x210],pool[20][MATCH_STRIDE];
static const uint16_t rids[]={LPF_AP,LPF_CL,ARG_SUPER,ARG_INT,ARG_TROFEO,ARG_RECOPA};

static int reg_idx(uint16_t r)
{
  for (unsigned i=0;i<6;i++) if (r==rids[i]) return i;
  return -1;
}
static unsigned char* reg_test(uint16_t r){int k=reg_idx(r);return k<0?NULL:regs[k];}
static unsigned char* round_test(uint16_t r,uint32_t k){int i=reg_idx(r);return i<0||k<50||k>54?NULL:rounds[i][k-50];}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}

static void partida(uint16_t r,unsigned k,unsigned d,unsigned a,unsigned b,unsigned x,unsigned y,unsigned p,unsigned q)
{
  unsigned id=++qtd;assert(id<20);
  unsigned char* m=pool[id];*(uint16_t*)m=id;*(uint16_t*)(m+4)=r;m[6]=k;
  *(uint16_t*)(m+8)=year_test;dates[id]=d;
  unsigned mes=11;while(d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=d-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=a<<14;*(uint32_t*)(m+0x18)=b<<14;
  m[0x1c]=x;m[0x1f]=y;m[0x1e]=p;m[0x21]=q;
  unsigned char* rnd=round_test(r,k);assert(rnd && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=1;
  uint32_t* t=ko_slot(rnd,0);t[0]=a<<14;t[1]=b<<14;t[2]=id|0xffff0000u;
}

static int cadastrar(uint16_t r,uint8_t k,uint32_t* t,unsigned n,const uint16_t d[][2])
{
  assert(n==2 && d && !d[0][1]);
  unsigned a=t[0]>>14,b=t[1]>>14,dd=d[0][0],x=1,y=0,p=0,q=0;
  if (r==ARG_SUPER) {assert(k==54 && a==1238 && b==2726 && dd==315);x=3;y=2;}
  else if (r==ARG_INT) {assert(k==54 && a==1238 && b==1242 && dd==268);x=1;y=3;}
  else if (r==ARG_TROFEO && k==53) {assert(repetido && a==139 && b==138 && dd==349);}
  else if (r==ARG_TROFEO) {assert(k==54 && a==(repetido?139u:1242u) && b==2536 && dd==352);}
  else if (r==ARG_RECOPA && k==52) {assert(a==1238 && b==1242 && dd==16);x=y=1;p=3;q=4;}
  else if (r==ARG_RECOPA && k==53) {assert(a==139 && b==1238 && dd==20);x=2;}
  else if (r==ARG_RECOPA && k==54) {assert(a==139 && b==1242 && dd==24);x=y=0;p=4;q=2;}
  else abort();
  partida(r,k,dd,a,b,x,y,p,q);return 1;
}

static void correr(int ini,int fim)
{
  for (day_test=ini;day_test<fim;day_test++) {
    for(unsigned i=1;i<=qtd;i++) if (dates[i]<=(unsigned)day_test) pool[i][7]|=0x40;
    arg_copas_tick(year_test,day_test);unsigned n=qtd;arg_copas_tick(year_test,day_test);assert(n==qtd);
  }
}

int main(void)
{
  assert(scanf("%u",&repetido)==1);
  *(uint32_t*)(regs[5]+0x80)=838;
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  partida(LPF_AP,54,143,138,2536,2,3,0,0);
  partida(LPF_CL,54,345,repetido?2536:1242,139,1,0,0,0);
  correr(0,345);
  uint32_t liga[36]={2536,repetido?2536:1242,138,139,5659,2717,139,1242,2536,138};
  uint32_t copa[2]={139,5454};
  chsc_reter(30,liga,36);chsc_reter(CA_CUP,copa,2);
  correr(345,365);
  assert(qtd==5+repetido && winner_now(ARG_SUPER)>>14==1238 && winner_now(ARG_INT)>>14==1242);
  assert(winner_now(ARG_TROFEO)>>14==(repetido?139u:1242u));
  uint16_t r[3];uint8_t k[3],pag[3];
  assert(br_cp_entries(br_cp_of(ARG_TROFEO),r,k,pag,3)==1+repetido);
  year_test=2027;day_test=0;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  uint32_t field[3];
  assert(arg_recopa_campo(2027,field) && field[0]==139 && field[1]==1238 && field[2]==1242);
  copa[0]=1238;chsc_reter(CA_CUP,copa,2);
  assert(arg_recopa_campo(2027,field) && field[1]==2726 && field[2]==1242);
  copa[0]=139;chsc_reter(CA_CUP,copa,2);
  correr(0,36);
  assert(qtd==8+repetido && winner_now(ARG_RECOPA)>>14==139);
  assert(br_cp_entries(br_cp_of(ARG_RECOPA),r,k,pag,3)==3);
  const final_t* t=final_of(ARG_RECOPA);
  assert(t && t->n==3 && t->club[1]==1242 && t->club[2]==1238);
  printf("Copas argentinas: Trofeo %s, Supercopas 2026 e triangular 2027 com 5/3/1 pontos\n",
         repetido?"com desempate":"com campeoes distintos");
  free(block_test);return 0;
}
