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
static int year_test=2026,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[314];
#include "fl26swiss.c"

static unsigned char regs[4][0x314],rondas[3][0x210],partidas[314][MATCH_STRIDE];
static unsigned nsemis,certificado,duelos[3][2],esperado[18];

static unsigned ler(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static unsigned char* reg_test(uint16_t r)
{
  if(r==2591)return regs[2];
#ifdef PE1_RECOPA
  if(r==PE1_RECOPA)return regs[3];
#endif
  return r==226?regs[0]:r==1250?regs[1]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
#ifdef PE1_RECOPA
  if(r==PE1_RECOPA && k==54)return rondas[2];
#endif
  return r==1250 && (k==52 || k==54)?rondas[k==54]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?partidas[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return partidas[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static void lista(uint16_t rid,const uint32_t* c,unsigned n)
{
  unsigned char* r=reg_test(rid);assert(r && n<=18 && n);
  *(uint32_t*)(r+0x308)=n<<16;
  memcpy(rec_clubs(r),c,n*sizeof *c);
}
static unsigned jogo(uint16_t rid,uint8_t kind,unsigned dia,uint32_t a,uint32_t b,unsigned x,unsigned y)
{
  assert(qtd<313 && dia<365 && a!=b && a>>14 && b>>14);
  unsigned id=++qtd;
  unsigned char* m=partidas[id];
  *(uint32_t*)m=id;*(uint16_t*)(m+4)=rid;m[6]=kind;*(uint16_t*)(m+8)=year_test;
  unsigned mes=11;while(dia<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=dia-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;dates[id]=dia;
  m[0x1c]=x;m[0x1f]=y;
  return id;
}
static int cadastrar(uint16_t rid,uint8_t kind,uint32_t* times,unsigned n,const uint16_t d[][2])
{
  unsigned char* r=round_test(rid,kind);assert(r && !ko_slots(r) && n%2==0 && d);
#ifdef PE1_RECOPA
  if(rid==PE1_RECOPA) {
    assert(n==2 && d[0][0]==23 && !d[0][1]);
    *(uint16_t*)r=rid;r[0x204]=1;
    uint32_t* s=ko_slot(r,0);s[0]=times[0];s[1]=times[1];
    s[2]=0xffff0000u|jogo(rid,kind,23,s[0],s[1],1,0);
    return 1;
  }
#endif
  assert(n==2*(kind==52?nsemis:1));
  *(uint16_t*)r=rid;r[0x204]=(uint8_t)(n/2);
  for(unsigned i=0;i<n/2;i++) {
    uint32_t* s=ko_slot(r,i);s[0]=times[2*i];s[1]=times[2*i+1];s[3]=i<<22;
    const unsigned* par=duelos[kind==52?i:nsemis];
    assert(s[0]>>14==par[0] && s[1]>>14==par[1]);
    assert(d[i][0]==(kind==52?332:342) && d[i][1]==(kind==52?337:346));
    uint16_t* ids=(uint16_t*)(s+2);
    ids[0]=jogo(rid,kind,d[i][0],s[0],s[1],0,1);
    ids[1]=jogo(rid,kind,d[i][1],s[1],s[0],2,0);
  }
  return 1;
}
int main(void)
{
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  *(uint32_t*)(regs[1]+0x80)=232;
  uint32_t grade[4+3*306]={226,18|BRGRID_RETURN|BRGRID_REPLACE,34,306},clubes[18];
  unsigned nclubes=0;
  for(unsigned i=0;i<306;i++) {
    unsigned rodada=ler(),a=ler(),b=ler(),x=ler(),y=ler();
    if(!has_club(clubes,nclubes,a<<14))clubes[nclubes++]=a<<14;
    if(!has_club(clubes,nclubes,b<<14))clubes[nclubes++]=b<<14;
    assert(nclubes<=18);
    grade[4+3*i]=rodada;grade[5+3*i]=a;grade[6+3*i]=b;
    unsigned k=jogo(226,0,40+8*(rodada-1),a<<14,b<<14,x,y);
    partidas[k][7]|=0x40;
  }
  assert(nclubes==18 && fl26_swiss_brgrid(grade,sizeof grade/sizeof *grade)==306);
  lista(226,clubes,nclubes);
  nsemis=ler();certificado=ler();
  for(unsigned i=0;i<=nsemis;i++){duelos[i][0]=ler();duelos[i][1]=ler();}
  for(unsigned i=0;i<18;i++)esperado[i]=ler();
  for(day_test=325;day_test<=352;day_test++) {
    for(unsigned i=307;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)partidas[i][7]|=0x40;
    pe1_tick(year_test,day_test);
    unsigned n=qtd;
    pe1_tick(year_test,day_test);
    assert(n==qtd);
    if(day_test<341)assert((winner_now(226)>>14)==certificado);
  }
  assert(qtd==306+2*(nsemis+1) && winner_now(226)>>14==esperado[0]);
  uint32_t conclusao[18];
  assert(fl26_swiss_pe1_fechamento(year_test,conclusao,18)==18);
  assert(!memcmp(esperado,conclusao,sizeof esperado));
  uint32_t queda[2];assert(fl26_swiss_pe1_descensos(year_test,queda,2)==2 && queda[0]==esperado[16] && queda[1]==esperado[17]);
#ifdef PE1_RECOPA
  *(uint32_t*)(regs[2]+0x80)=441;*(uint32_t*)(regs[3]+0x80)=834;
  uint32_t copa=(certificado?esperado[0]:2216u)<<14;
  uint32_t vice=73545u<<14;
  caliente_reter(2026,copa,vice);
#endif
  year_test++;day_test=15;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  assert((fl26_swiss_kept_winner(226,60)>>14)==esperado[0]);
#ifdef PE1_RECOPA
  unsigned anteriores=qtd;
  for(day_test=18;day_test<=25;day_test++)recopa_peru_tick(year_test,day_test);
  assert(qtd==anteriores+1);
  uint32_t* s=ko_slot(rondas[2],0);
  assert(s[0]>>14==esperado[0] && same_club(s[1],certificado?vice:copa));
  puts(certificado?"Recopa: vice da Copa entra quando há dois títulos do mesmo clube.":
       "Recopa: os dois campeões retidos abrem o jogo de janeiro.");
#endif
  free(block_test);
  printf("Liga1: 306 jogos, %u semifinais, campeão %u e dois descensos.\n",nsemis,esperado[0]);
}
