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
static void montar_inter(uint16_t,const uint32_t*);
static int year_test=2026,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[700];
#include "fl26swiss.c"

static const uint16_t rids[]={333,334,1357,2381,3405};
static unsigned char regs[5][0x314],rounds[5][0x210],pool[700][MATCH_STRIDE];
typedef struct {unsigned r,k,d,a,b,x,y,p,q,rodada,usado;} jogo_t;
static jogo_t grupos[36],finais[22];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r)
{
  for (unsigned g=0;g<5;g++) if (r==rids[g]) return regs[g];
  return NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k){return r==NA_KO && k>=50 && k<=54?rounds[k-50]:NULL;}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static unsigned partida(jogo_t j)
{
  unsigned id=++qtd;assert(id<700 && j.a!=j.b);
  unsigned char* m=pool[id];*(uint16_t*)m=id;*(uint16_t*)(m+4)=j.r;m[6]=j.k;*(uint16_t*)(m+8)=year_test;
  dates[id]=j.d;unsigned mes=11;while(j.d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=j.d-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=j.a<<14;*(uint32_t*)(m+0x18)=j.b<<14;
  m[0x1c]=j.x;m[0x1f]=j.y;m[0x1e]=j.p;m[0x21]=j.q;
  return id;
}
static jogo_t ler_jogo(void)
{
  jogo_t j={0};j.r=ler();j.k=ler();j.d=ler();j.a=ler();j.b=ler();j.x=ler();j.y=ler();j.p=ler();j.q=ler();j.rodada=ler();return j;
}
static void montar_inter(uint16_t r,const uint32_t* t)
{
  const brgrid_t* g=NULL;
  for(int i=0;i<brgrid_count;i++) if(brgrid[i].reg==r) g=brgrid+i;
  unsigned pos[32];assert(g && g->count==18 && brgrid_slots(g,t,pos));
  unsigned char* reg=reg_test(r);
  *(uint32_t*)(reg+0x308)=18<<16;memcpy(rec_clubs(reg),t,18*sizeof *t);
  for(unsigned i=0;i<18;i++) {
    const brgrid_pair_t* p=g->pairs+i;unsigned a=t[pos[p->home]]>>14,b=t[pos[p->away]]>>14,z=0;
    while(z<36 && (grupos[z].r!=r || grupos[z].a!=a || grupos[z].b!=b)) z++;
    assert(z<36 && grupos[z].rodada==p->md+1u && !grupos[z].usado);
    grupos[z].usado=1;partida(grupos[z]);
  }
}
static unsigned fazer(uint8_t k,unsigned a,unsigned b,unsigned d)
{
  unsigned i=0;
  while (i<22 && (finais[i].k!=k || finais[i].a!=a || finais[i].b!=b)) i++;
  if(i==22 || finais[i].d!=d) fprintf(stderr,"Nacional fase %u %u - %u, dia %u esperado %u\n",k,a,b,d,i<22?finais[i].d:999u);
  assert(i<22 && finais[i].d==d && !finais[i].usado);finais[i].usado=1;return partida(finais[i]);
}
static int cadastrar(uint16_t r,uint8_t k,uint32_t* t,unsigned n,const uint16_t d[][2])
{
  unsigned char* rnd=round_test(r,k);assert(rnd && d && n<=14 && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=n/2;
  for (unsigned i=0;i<n/2;i++) {
    unsigned a=t[2*i]>>14,b=t[2*i+1]>>14;
    uint32_t* s=ko_slot(rnd,i);s[0]=t[2*i];s[1]=t[2*i+1];s[3]=i<<22;
    unsigned ida=fazer(k,a,b,d[i][0]),volta=d[i][1]?fazer(k,b,a,d[i][1]):0xffff;
    s[2]=ida|(volta<<16);
  }
  return 1;
}
int main(void)
{
  uint32_t esperado[21];for(unsigned i=0;i<21;i++) esperado[i]=ler();
  for(unsigned g=0;g<2;g++) {
    *(uint32_t*)(regs[g]+0x308)=18<<16;
    for(unsigned i=0;i<18;i++) rec_clubs(regs[g])[i]=ler()<<14;
    uint32_t v[922]={rids[g],18|BRGRID_REPLACE|BRGRID_RETURN,34,306};
    for(unsigned i=0;i<306;i++) {
      jogo_t j=ler_jogo();
      v[4+3*i]=j.rodada;v[5+3*i]=j.a;v[6+3*i]=j.b;partida(j);
    }
    assert(fl26_swiss_brgrid(v,sizeof v/sizeof *v)==306);
  }
  for (unsigned i=0;i<36;i++) grupos[i]=ler_jogo();
  for (unsigned i=0;i<22;i++) finais[i]=ler_jogo();
  *(uint32_t*)(regs[4]+0x80)=218;
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  for (day_test=25;day_test<365;day_test++) {
    for (unsigned i=1;i<=qtd;i++) if (dates[i]<=(unsigned)day_test) pool[i][7]|=0x40;
    na_tick(year_test,day_test);unsigned n=qtd;na_tick(year_test,day_test);assert(n==qtd);
  }
  assert(qtd==670 && na_menu_tabelas());
  assert(br_group_rows[0][0].club>>14==71967 && br_group_rows[1][0].club>>14==73362);
  assert(br_group_rows[0][0].played==36 && br_group_rows[1][0].played==36);
  uint16_t rr[5];uint8_t kk[5],rd[5];assert(br_cp_entries(br_cp_of(NA_KO),rr,kk,rd,5)==5);
  year_test=2027;day_test=2;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  uint32_t m[21];assert(fl26_swiss_nacional_fechamento(2026,m,21)==21 && !memcmp(m,esperado,sizeof m));
  for(unsigned g=0;g<2;g++) for(unsigned j=0;j<18;j++) {
    uint32_t* t=rec_clubs(regs[g]);
    if (t[j]>>14==71967) t[j]=5659u<<14;
    if (t[j]>>14==73353) t[j]=73379u<<14;
    if (t[j]>>14==73355) t[j]=77900u<<14;
  }
  uint32_t t[36];assert(na_interzonais(0,t) && na_interzonais(1,t+18));
  for (unsigned i=0;i<36;i++) assert(!has_club(t,i,t[i]));
  assert(has_club(t,36,5659u<<14) && has_club(t,36,73379u<<14) && has_club(t,36,77900u<<14));
  printf("Primera Nacional: 648 jogos regulares, 22 eliminatorios e acessos %u e %u\n",m[0],m[1]);
  free(block_test);return 0;
}
