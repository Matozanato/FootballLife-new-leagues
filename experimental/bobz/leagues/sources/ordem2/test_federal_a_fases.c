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
static void montar_grupos(uint16_t,const uint32_t*,unsigned);
static int year_test=2026,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[550];
#include "fl26swiss.c"

static unsigned char regs[10][0x314],rounds[2][8][0x210],pool[550][MATCH_STRIDE];
typedef struct {unsigned r,k,d,a,b,x,y,p,q,rodada,usado;} jogo_t;
static jogo_t grupos[153],finais[66];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r)
{
  for (unsigned g=0;g<4;g++) {
    if (r==fa_primeira[g]) return regs[g];
    if (r==fa_segunda[g]) return regs[g+4];
  }
  return r==FA_CAM?regs[8]:r==FA_REV?regs[9]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  return (r==FA_CAM || r==FA_REV) && k>=50 && k<=57?rounds[r==FA_REV][k-50]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static unsigned partida(jogo_t j)
{
  unsigned id=++qtd;assert(id<550 && j.a!=j.b);
  unsigned char* m=pool[id];*(uint16_t*)m=id;*(uint16_t*)(m+4)=j.r;m[6]=j.k;*(uint16_t*)(m+8)=year_test;
  dates[id]=j.d;
  unsigned mes=11;while(j.d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=j.d-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=j.a<<14;*(uint32_t*)(m+0x18)=j.b<<14;
  m[0x1c]=j.x;m[0x1f]=j.y;m[0x1e]=j.p;m[0x21]=j.q;
  return id;
}
static jogo_t ler_jogo(void)
{
  jogo_t j={0};j.r=ler();j.k=ler();j.d=ler();j.a=ler();j.b=ler();j.x=ler();j.y=ler();j.p=ler();j.q=ler();j.rodada=ler();return j;
}

static void montar_grupos(uint16_t r,const uint32_t* t,unsigned n)
{
  const brgrid_t* g=NULL;
  for(int i=0;i<brgrid_count;i++) if(brgrid[i].reg==r && brgrid[i].clubs==n) g=brgrid+i;
  unsigned pos[32];assert(g && g->count==n*(n-1)/2 && brgrid_slots(g,t,pos));
  unsigned char* reg=reg_test(r);
  *(uint32_t*)(reg+0x308)=n<<16;memcpy(rec_clubs(reg),t,n*sizeof *t);
  for(unsigned i=0;i<g->count;i++) {
    const brgrid_pair_t* p=g->pairs+i;unsigned a=t[pos[p->home]]>>14,b=t[pos[p->away]]>>14,z=0;
    while(z<153 && (grupos[z].r!=r || grupos[z].a!=a || grupos[z].b!=b))z++;
    assert(z<153 && grupos[z].rodada==p->md+1u && !grupos[z].usado);
    grupos[z].usado=1;partida(grupos[z]);
  }
}
static unsigned fazer(uint16_t r,uint8_t k,unsigned a,unsigned b,unsigned d)
{
  unsigned i=0;
  while (i<66 && (finais[i].r!=r || finais[i].k!=k || finais[i].a!=a || finais[i].b!=b)) i++;
  if(i==66 || finais[i].d!=d) fprintf(stderr,"RID %u fase %u %u - %u, dia %u esperado %u\n",r,k,a,b,d,i<66?finais[i].d:999u);
  assert(i<66 && finais[i].d==d && !finais[i].usado);finais[i].usado=1;return partida(finais[i]);
}
static int cadastrar(uint16_t r,uint8_t k,uint32_t* t,unsigned n,const uint16_t d[][2])
{
  unsigned char* rnd=round_test(r,k);assert(rnd && d && n<=24 && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=n/2;
  for (unsigned i=0;i<n/2;i++) {
    unsigned a=t[2*i]>>14,b=t[2*i+1]>>14;
    uint32_t* s=ko_slot(rnd,i);s[0]=t[2*i];s[1]=t[2*i+1];s[3]=i<<22;
    unsigned ida=fazer(r,k,a,b,d[i][0]),volta=d[i][1]?fazer(r,k,b,a,d[i][1]):0xffff;
    s[2]=ida|(volta<<16);
  }
  return 1;
}
int main(void)
{
  unsigned segundo=ler();
  for (unsigned g=0;g<4;g++) {
    unsigned n=g?9:10;
    *(uint32_t*)(regs[g]+0x308)=n<<16;
    for (unsigned i=0;i<n;i++) rec_clubs(regs[g])[i]=ler()<<14;
  }
  for (unsigned i=0;i<306;i++) partida(ler_jogo());
  for (unsigned i=0;i<153;i++) grupos[i]=ler_jogo();
  for (unsigned i=0;i<66;i++) finais[i]=ler_jogo();
  *(uint32_t*)(regs[8]+0x80)=821;
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  for (day_test=200;day_test<365;day_test++) {
    for (unsigned i=1;i<=qtd;i++) if (dates[i]<=(unsigned)day_test) pool[i][7]|=0x40;
    fa_tick(year_test,day_test);unsigned n=qtd;fa_tick(year_test,day_test);assert(qtd==n);
  }
  assert(qtd==525);
  uint16_t rr[7];uint8_t kk[7],rd[7];
  assert(br_cp_entries(br_cp_of(FA_CAM),rr,kk,rd,7)==3);
  assert(br_cp_entries(br_cp_of(FA_REV),rr,kk,rd,7)==6);
  int total=0;for(unsigned g=0;g<4;g++) total+=br_reg_matches(fa_segunda[g],2026,NULL);assert(total==153);
  year_test=2027;day_test=2;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  uint32_t m[6];assert(fl26_swiss_federal_movimentos(2026,m,6)==6);
  assert(m[0]==77900 && m[1]==segundo && m[2]==77919 && m[3]==77917 && m[4]==77935 && m[5]==77936);
  uint32_t alternativa[10];for(unsigned i=0;i<10;i++) alternativa[i]=(81000u+i)<<14;
  assert(fa_grade(2,alternativa,10) && fa_grade(3,alternativa,9));
  printf("Federal A: 525 partidas, segundo acesso %u e quatro descensos conferidos\n",segundo);
  free(block_test);return 0;
}
