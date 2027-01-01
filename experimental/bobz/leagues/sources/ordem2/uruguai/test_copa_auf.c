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
static int year_test=2026,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[250];
#include "fl26swiss.c"

static const uint16_t rids[]={1568,2592,3616,544,227,345};
static unsigned char regs[6][0x314],rounds[6][5][0x210],pool[250][MATCH_STRIDE];
typedef struct {unsigned r,k,d,a,b,x,y,p,q,rodada,usado;} jogo_t;
static jogo_t grupos[36],finais[35];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned arq(uint16_t r){for(unsigned i=0;i<6;i++)if(rids[i]==r)return i;return 6;}
static unsigned char* reg_test(uint16_t r){unsigned i=arq(r);return i<6?regs[i]:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  unsigned i=arq(r);return i<6 && k>=50 && k<=54?rounds[i][k-50]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static unsigned partida(jogo_t j)
{
  unsigned id=++qtd;assert(id<250 && j.a!=j.b && j.a && j.b);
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
  unsigned char* rnd=round_test(r,k);assert(rnd && d && n<=16 && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=n/2;
  for (unsigned i=0;i<n/2;i++) {
    uint32_t* s=ko_slot(rnd,i);s[0]=times[2*i];s[1]=times[2*i+1];s[3]=i<<22;
    unsigned a=times[2*i]>>14,b=times[2*i+1]>>14,z=0;
    while(z<35 && (finais[z].r!=r || finais[z].k!=k || finais[z].a!=a || finais[z].b!=b))z++;
    if(z==35 || finais[z].d!=d[i][0])
      fprintf(stderr,"Copa AUF %u:%u %u x %u data %u (esperada %u)\n",r,k,a,b,d[i][0],z<35?finais[z].d:999);
    assert(z<35 && finais[z].d==d[i][0] && !finais[z].usado && !d[i][1]);
    finais[z].usado=1;s[2]=0xffff0000u|partida(finais[z]);
  }
  return 1;
}
static void montar_grupos(const uint32_t* t)
{
  assert(brgrid_count==1 && brgrid[0].reg==1568 && brgrid[0].count==36);
  const brgrid_t* g=brgrid;unsigned pos[32];assert(brgrid_slots(g,t,pos));
  for(unsigned i=0;i<g->count;i++) {
    const brgrid_pair_t* p=g->pairs+i;unsigned a=t[pos[p->home]]>>14,b=t[pos[p->away]]>>14,z=0;
    while(z<36 && (grupos[z].a!=a || grupos[z].b!=b))z++;
    assert(z<36 && grupos[z].rodada==p->md+1u && !grupos[z].usado);
    grupos[z].usado=1;partida(grupos[z]);
  }
}
static void ciclo(int inicio,int fim)
{
  for(day_test=inicio;day_test<=fim;day_test++){
    for(unsigned i=1;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)pool[i][7]|=0x40;
    aucup_tick(year_test,day_test);unsigned n=qtd;
    aucup_tick(year_test,day_test);assert(n==qtd);
  }
}
static void projetar(void)
{
  const uint32_t primeira[]={1262,1263,73574,73575,73576,73577,73578,73579,73580,73581,73582,73583,73584,73585,73586,73587};
  const uint32_t segunda[]={73588,73589,73590,73591,73592,73593,73594,73595,73596,73597,73598,73599,73600,73601};
  uint32_t campo[24];
  for(unsigned g=0;g<2;g++){
    unsigned n=g?14:16,rid=g?345:227;
    const uint32_t* t=g?segunda:primeira;
    *(uint32_t*)(reg_test(rid)+0x308)=n<<16;
    for(unsigned i=0;i<n;i++)rec_clubs(reg_test(rid))[i]=t[i]<<14;
    for(unsigned i=0;i<n;i++)for(unsigned j=i+1;j<n;j++){
      unsigned id=partida((jogo_t){.r=rid,.d=150,.a=t[i],.b=t[j],.x=1});
      pool[id][7]|=0x40;
    }
  }
  assert(aucup_campo(2027,campo) && aucup_grade(campo));
  unsigned a=0,b=0;
  for(unsigned g=0;g<6;g++){
    unsigned grupo_b=0;
    for(unsigned j=0;j<4;j++){
      uint32_t c=campo[4*g+j];
      assert(!has_club(campo,4*g+j,c));
      for(unsigned i=0;i<14;i++)grupo_b+=c>>14==segunda[i];
    }
    assert(grupo_b>=1 && grupo_b<=2);
    b+=grupo_b;a+=4-grupo_b;
  }
  assert(a==16 && b==8);
}
int main(void)
{
  unsigned variante=ler();
  for(unsigned i=0;i<36;i++)grupos[i]=ler_jogo();
  for(unsigned i=0;i<35;i++)finais[i]=ler_jogo();
  *(uint32_t*)(regs[0]+0x80)=442;
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  ciclo(220,365-1);
  uint32_t camp=variante?73581:1262;
  assert(qtd==71 && winner_now(544)>>14==camp && aucup_menu_tabelas());
  uint16_t rr[7];uint8_t kk[7],rd[7];
  assert(br_cp_entries(br_cp_of(544),rr,kk,rd,7)==7);
  qtd=0;year_test=2027;day_test=2;*(uint16_t*)(block_test+TODAY_OFF+8)=2027;
  uint32_t fechamento[2];assert(fl26_swiss_aucup_fechamento(2026,fechamento,2)==2 && fechamento[0]==camp);
  projetar();
  free(block_test);printf("Copa AUF %u: 69 placares publicados, 71 jogos e grupos da temporada seguinte\n",variante);
  return 0;
}
