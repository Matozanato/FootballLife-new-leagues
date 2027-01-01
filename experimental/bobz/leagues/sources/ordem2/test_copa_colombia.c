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
static void montar_grupos(const uint32_t*);
#ifdef COTORNEO_REPLAY
static void montar_quadrangular(uint16_t,const uint32_t*);
#endif
static int year_test=2026,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[740];
#include "fl26swiss.c"

#ifdef COTORNEO_REPLAY
#include "primera_bc_join.h"
#define COLOMBIA_JOIN_TEST
#include "colombia_ascenso_join.h"
static const uint16_t rids[]={168,169,340,1364,2388,3412};
#elif defined(COLSUPER_REPLAY)
static const uint16_t rids[]={168,169,160,1193,161,3412,131};
#else
static const uint16_t rids[]={168,340,1150,2174,3198,4222,126};
#endif
#define TEST_RIDS (sizeof rids/sizeof *rids)
static unsigned char regs[TEST_RIDS][0x314],rounds[TEST_RIDS][5][0x210],pool[740][MATCH_STRIDE];
typedef struct {unsigned r,k,d,a,b,x,y,p,q,rodada,usado;} jogo_t;
static jogo_t grupos[48],finais[34];
static unsigned variante,nfinais;

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned arq(uint16_t r){for(unsigned i=0;i<TEST_RIDS;i++)if(rids[i]==r)return i;return TEST_RIDS;}
static unsigned char* reg_test(uint16_t r){unsigned i=arq(r);return i<TEST_RIDS?regs[i]:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  unsigned i=arq(r);return i<TEST_RIDS && k>=50 && k<=54?rounds[i][k-50]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static unsigned partida(jogo_t j)
{
  unsigned id=++qtd;assert(id<740 && j.a!=j.b && j.a && j.b);
  unsigned char* m=pool[id];
  *(uint16_t*)m=id;*(uint16_t*)(m+4)=j.r;m[6]=j.k;*(uint16_t*)(m+8)=year_test;
  unsigned mes=11;while(j.d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=j.d-MONTH0[mes]+1;dates[id]=j.d;
  *(uint32_t*)(m+0x14)=j.a<<14;*(uint32_t*)(m+0x18)=j.b<<14;
  m[0x1c]=j.x;m[0x1f]=j.y;m[0x1e]=j.p;m[0x21]=j.q;
  return id;
}
static jogo_t ler_jogo(void)
{
  jogo_t j={0};
  j.r=ler();j.k=ler();j.d=ler();j.a=ler();j.b=ler();j.x=ler();j.y=ler();j.p=ler();j.q=ler();j.rodada=ler();
  return j;
}
static int cadastrar(uint16_t r,uint8_t k,uint32_t* times,unsigned n,const uint16_t d[][2])
{
  unsigned char* rnd=round_test(r,k);assert(rnd && d && n<=14 && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=n/2;
  for (unsigned i=0;i<n/2;i++) {
    uint32_t* s=ko_slot(rnd,i);s[0]=times[2*i];s[1]=times[2*i+1];s[3]=i<<22;
    uint16_t* ids=(uint16_t*)(s+2);ids[0]=ids[1]=0xffff;
    for (unsigned v=0;v<2 && d[i][v];v++) {
      unsigned a=times[2*i+v]>>14,b=times[2*i+(v^1)]>>14,z=0;
      while (z<nfinais && (finais[z].r!=r || finais[z].k!=k || finais[z].a!=a || finais[z].b!=b)) z++;
      if (z==nfinais || finais[z].d!=d[i][v])
        fprintf(stderr,"BetPlay %u:%u %u x %u data %u (esperada %u)\n",r,k,a,b,d[i][v],z<nfinais?finais[z].d:999);
      assert(z<nfinais && finais[z].d==d[i][v] && !finais[z].usado);
      finais[z].usado=1;ids[v]=partida(finais[z]);
    }
  }
  return 1;
}
static void montar_grupos(const uint32_t* t)
{
  assert(brgrid_count==2 && day_test<=126);
  const brgrid_t* g=brgrid+1;assert(g->reg==1150 && g->count==40);
  unsigned pos[32];assert(brgrid_slots(g,t,pos));
  for(unsigned i=0;i<g->count;i++) {
    const brgrid_pair_t* p=g->pairs+i;unsigned a=t[pos[p->home]]>>14,b=t[pos[p->away]]>>14,z=0;
    while(z<40 && (grupos[z].a!=a || grupos[z].b!=b))z++;
    assert(z<40 && grupos[z].rodada==p->md+1u && !grupos[z].usado);
    grupos[z].usado=1;partida(grupos[z]);
  }
}
#if !defined(COTORNEO_REPLAY) && !defined(COLSUPER_REPLAY)
int main(void)
{
  variante=ler();
  for(unsigned g=0;g<2;g++){
    unsigned n=g?16:20;*(uint32_t*)(regs[g]+0x308)=n<<16;
    for(unsigned i=0;i<n;i++)rec_clubs(regs[g])[i]=ler()<<14;
  }
  *(uint32_t*)(regs[2]+0x80)=123;
  uint32_t grade[574]={168,20,19,190};
  for(unsigned i=0;i<310;i++){
    jogo_t j=ler_jogo();partida(j);
    if(i<190){grade[4+3*i]=j.rodada;grade[5+3*i]=j.a;grade[6+3*i]=j.b;}
  }
  assert(fl26_swiss_brgrid(grade,574)==190);
  for(unsigned i=0;i<40;i++)grupos[i]=ler_jogo();
  nfinais=34;for(unsigned i=0;i<nfinais;i++)finais[i]=ler_jogo();
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  for(day_test=120;day_test<365;day_test++){
    for(unsigned i=1;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)pool[i][7]|=0x40;
    betcup_tick(year_test,day_test);
    unsigned n=qtd;betcup_tick(year_test,day_test);assert(n==qtd);
    if(day_test==270){
      uint32_t vencedores[7];
      assert(chcup_edicao(3198,50,2026,7,0,vencedores,NULL)==0);
      assert(br_reg_matches(3198,2026,NULL)==7 && br_reg_matches(4222,2026,NULL)==0);
    }
  }
  assert(qtd==384 && betcup_tabelas());
  uint32_t champ=variante?1257:2284;
  assert(winner_now(126)>>14==champ);
  uint16_t rr[8];uint8_t kk[8],rd[8];
  assert(br_cp_entries(br_cp_of(126),rr,kk,rd,8)==7);
  qtd=0;year_test=2027;day_test=2;*(uint16_t*)(block_test+TODAY_OFF+8)=2027;
  uint32_t retidos[2];
  assert(fl26_swiss_betcup_fechamento(2026,retidos,2)==2 && retidos[0]==champ &&
         retidos[1]==(variante?2284u:1257u));
  free(block_test);printf("Copa BetPlay %u: 72 placares publicados, 74 partidas e fechamento de janeiro\n",variante);
  return 0;
}
#elif defined(COTORNEO_REPLAY)
static void montar_quadrangular(uint16_t rid,const uint32_t* t)
{
  const brgrid_t* g=NULL;
  for(int i=0;i<brgrid_count;i++)if(brgrid[i].reg==rid)g=brgrid+i;
  assert(g && g->count==24);
  unsigned pos[32];assert(brgrid_slots(g,t,pos));
  for(unsigned i=0;i<g->count;i++) {
    const brgrid_pair_t* p=g->pairs+i;unsigned a=t[pos[p->home]]>>14,b=t[pos[p->away]]>>14,z=0;
    while(z<48 && (grupos[z].r!=rid || grupos[z].a!=a || grupos[z].b!=b))z++;
    assert(z<48 && grupos[z].rodada==p->md+1u && !grupos[z].usado);
    grupos[z].usado=1;partida(grupos[z]);
  }
}
int main(void)
{
  variante=ler();nfinais=variante?8:6;
  for(unsigned g=0;g<3;g++){
    unsigned n=g==2?16:20;*(uint32_t*)(regs[g]+0x308)=n<<16;
    for(unsigned i=0;i<n;i++)rec_clubs(regs[g])[i]=ler()<<14;
  }
  *(uint32_t*)(regs[5]+0x80)=226;
  for(unsigned etapa=0;etapa<2;etapa++){
    uint32_t grade[574]={168+etapa,20,19,190};
    for(unsigned i=0;i<190;i++){
      jogo_t j=ler_jogo();partida(j);
      grade[4+3*i]=j.rodada;grade[5+3*i]=j.a;grade[6+3*i]=j.b;
    }
    assert(fl26_swiss_brgrid(grade,574)==190);
  }
  for(unsigned i=0;i<240;i++)partida(ler_jogo());
  for(unsigned i=0;i<48;i++)grupos[i]=ler_jogo();
  for(unsigned i=0;i<nfinais;i++)finais[i]=ler_jogo();
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  for(day_test=100;day_test<365;day_test++){
    for(unsigned i=1;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)pool[i][7]|=0x40;
    cotorneo_tick(year_test,day_test);unsigned n=qtd;
    cotorneo_tick(year_test,day_test);assert(n==qtd);
  }
  assert(qtd==668+nfinais && cotorneo_tabelas(0) && cotorneo_tabelas(1));
  uint32_t retidos[4],descem[2],sobem[2];
  uint32_t a[3][20],b[16];const int sizes[]={20,20,20};
  memcpy(a[0],rec_clubs(regs[0]),sizeof a[0]);memcpy(a[1],rec_clubs(regs[1]),sizeof a[1]);
  for(unsigned i=0;i<20;i++)a[2][i]=a[0][19-i];
  memcpy(b,rec_clubs(regs[2]),sizeof b);
  qtd=0;year_test=2027;day_test=2;*(uint16_t*)(block_test+TODAY_OFF+8)=2027;
  assert(fl26_swiss_col_virada(2026,retidos,4)==4 && retidos[0]==5210 && retidos[1]==2195 &&
         retidos[2]==(variante?71673u:73468u) && retidos[3]==(variante?73468u:71673u));
  assert(colombia_distribuir(a,sizes,b,retidos,descem,sobem)==2);
  for(unsigned i=0;i<3;i++){
    assert(!has_club(a[i],20,descem[0]) && !has_club(a[i],20,descem[1]));
    assert(has_club(a[i],20,sobem[0]) && has_club(a[i],20,sobem[1]));
  }
  assert(!colombia_distribuir(a,sizes,b,retidos,descem,sobem));
  uint32_t hist[40];assert(fl26_swiss_kept_table(65530,400,hist,40)==40);
  free(block_test);printf("Torneo BetPlay %u: descenso, duas fases finais, repescagem e trocas em janeiro\n",variante);
  return 0;
}
#else
static void final_de_liga(jogo_t ida,jogo_t volta)
{
  unsigned char* rnd=round_test(ida.r,ida.k);assert(rnd && ida.a==volta.b && ida.b==volta.a);
  *(uint16_t*)rnd=ida.r;rnd[0x204]=1;
  uint32_t* s=ko_slot(rnd,0);s[0]=ida.a<<14;s[1]=ida.b<<14;
  uint16_t* ids=(uint16_t*)(s+2);ids[0]=partida(ida);ids[1]=partida(volta);
}
static void submeter(int dia_ini,int dia_fim)
{
  for(day_test=dia_ini;day_test<=dia_fim;day_test++){
    for(unsigned i=1;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)pool[i][7]|=0x40;
    col_super_tick(year_test,day_test);unsigned n=qtd;
    col_super_tick(year_test,day_test);assert(n==qtd);
  }
}
int main(void)
{
  variante=ler();nfinais=2;
  uint32_t primeiro=ler(),segundo=ler(),regresso[22];
  for(unsigned g=0;g<2;g++){
    *(uint32_t*)(regs[g]+0x308)=20u<<16;
    for(unsigned i=0;i<20;i++)rec_clubs(regs[g])[i]=ler()<<14;
  }
  *(uint32_t*)(reg_test(3412)+0x80)=226;*(uint32_t*)(reg_test(131)+0x80)=124;
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  finais[0]=(jogo_t){131,54,13,2285,2657,1,1,0,0,0,0};
  finais[1]=(jogo_t){131,54,20,2657,2285,3,0,0,0,0,0};
  submeter(10,22);assert(qtd==2 && winner_now(131)>>14==2657);
  for(unsigned etapa=0;etapa<2;etapa++){
    uint32_t grade[574]={168+etapa,20,19,190};
    for(unsigned i=0;i<190;i++){
      jogo_t j=ler_jogo();partida(j);
      grade[4+3*i]=j.rodada;grade[5+3*i]=j.a;grade[6+3*i]=j.b;
    }
    assert(fl26_swiss_brgrid(grade,574)==190);
  }
  for(unsigned i=0;i<36;i++)partida(ler_jogo());
  for(unsigned i=0;i<2;i++){
    jogo_t ida=ler_jogo();final_de_liga(ida,ler_jogo());
  }
  submeter(330,361);
  assert(fl26_swiss_col_liga_fechamento(2026,regresso,22)==22 && regresso[0]==(variante?2193u:2285u));
  assert(regresso[1]==2193 && qtd==422);
  qtd=0;year_test=2027;day_test=2;
  memset(rounds,0,sizeof rounds);
  *(uint16_t*)(block_test+TODAY_OFF+8)=2027;
  assert(fl26_swiss_col_liga_fechamento(2026,regresso,22)==22);
  uint32_t campo[2];assert(col_super_campo(regresso,campo) && campo[0]>>14==primeiro && campo[1]>>14==segundo);
  finais[0]=(jogo_t){131,54,13,primeiro,segundo,1,1,0,0,0,0};
  finais[1]=(jogo_t){131,54,20,segundo,primeiro,0,0,2,4,0,0};
  submeter(10,22);assert(qtd==2 && winner_now(131)>>14==primeiro);
  free(block_test);printf("Superliga %u: dois jogos reais, 420 jogos na acumulada e final da virada\n",variante);
  return 0;
}
#endif
