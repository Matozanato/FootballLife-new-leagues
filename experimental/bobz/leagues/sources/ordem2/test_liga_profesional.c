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
static unsigned qtd,dates[512];
#include "fl26swiss.c"

static unsigned char regs[3][0x314],rounds[2][4][0x210],pool[512][MATCH_STRIDE];
typedef struct {unsigned s,f,d,a,b,x,y,p,q,usado;} jogo_t;
static jogo_t finais[27];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){return r==30?regs[0]:r==LPF_AP?regs[1]:r==LPF_CL?regs[2]:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  return (r==LPF_AP || r==LPF_CL) && k>=51 && k<=54?rounds[r==LPF_CL][k-51]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static unsigned partida(unsigned rid,unsigned kind,jogo_t j)
{
  unsigned id=++qtd;assert(id<512);
  unsigned char* m=pool[id];*(uint16_t*)m=id;*(uint16_t*)(m+4)=rid;m[6]=kind;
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
  unsigned s=r==LPF_CL,f=k-51;
  for (unsigned i=0;i<n/2;i++) {
    unsigned a=t[2*i]>>14,b=t[2*i+1]>>14,z=0;
    while(z<27 && (finais[z].s!=s || finais[z].f!=f || finais[z].a!=a || finais[z].b!=b)) z++;
    jogo_t j={.d=d[i][0],.a=a,.b=b,.x=1};
    if (s==0 || f<2) {
      if(z==27 || finais[z].d!=d[i][0])
        fprintf(stderr,"LPF s%u f%u [%u, %u] d%u, esperado %u\n",s,f,a,b,d[i][0],z==27?999u:finais[z].d);
      assert(z<27 && finais[z].d==d[i][0] && !finais[z].usado);finais[z].usado=1;j=finais[z];
    }
    assert(!d[i][1]);
    uint32_t* p=ko_slot(rnd,i);p[0]=t[2*i];p[1]=t[2*i+1];p[3]=i<<22;
    p[2]=partida(r,k,j)|0xffff0000u;
  }
  return 1;
}
static const brgrid_t* grade(int ano,unsigned n,unsigned r)
{
  *(uint16_t*)(regs[0]+0x2fc)=ano;assert(lpf_grade(30));
  assert(brgrid_count==1 && brgrid[0].count==n && brgrid[0].rounds==r);
  return brgrid;
}
int main(void)
{
  unsigned v=ler();
  for (unsigned i=0;i<3;i++) *(uint32_t*)(regs[i]+0x80)=22;
  *(uint32_t*)(regs[0]+0x308)=30<<16;
  uint32_t* campo=rec_clubs(regs[0]);
  for (unsigned i=0;i<30;i++) campo[29-i]=ler()<<14;
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  const brgrid_t* plano=grade(2026,480,32);
  unsigned slots[32];assert(brgrid_slots(plano,campo,slots));
  for (unsigned i=0;i<480;i++) {
    jogo_t j={0};unsigned rodada=ler();j.d=ler();j.a=ler();j.b=ler();j.x=ler();j.y=ler();
    const brgrid_pair_t* p=plano->pairs+i;
    assert(rodada==p->md+1u && j.a==campo[slots[p->home]]>>14 && j.b==campo[slots[p->away]]>>14);
    partida(30,0,j);
  }
  for (unsigned i=0;i<27;i++) {
    finais[i].s=ler();finais[i].f=ler();finais[i].d=ler();finais[i].a=ler();finais[i].b=ler();
    finais[i].x=ler();finais[i].y=ler();finais[i].p=ler();finais[i].q=ler();
  }
  for (day_test=0;day_test<365;day_test++) {
    for (unsigned j=1;j<=qtd;j++) if (dates[j]<=(unsigned)day_test) pool[j][7]|=0x40;
    lpf_tick(year_test,day_test);unsigned n=qtd;lpf_tick(year_test,day_test);assert(n==qtd);
  }
  for (unsigned i=0;i<27;i++) assert(finais[i].usado);
  assert(qtd==510);
  year_test=2027;day_test=15;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  uint32_t fecho[36],quedas[2];assert(fl26_swiss_lpf_fechamento(2026,fecho,36)==36);
  assert(fecho[0]==2536 && fecho[2]==138 && fecho[6]==139);
  assert(fl26_swiss_lpf_descensos(2026,quedas,2)==2 && quedas[0]==5659 && quedas[1]==2717);

  for (unsigned i=0;i<30;i++) {
    if (campo[i]>>14==5659) campo[i]=71967u<<14;
    if (campo[i]>>14==2717) campo[i]=73334u<<14;
  }
  plano=grade(2027,450,30);assert(brgrid_slots(plano,campo,slots));
  unsigned jogos[450][3],mandos[30]={0},ocupados[30]={0};
  for (unsigned i=0;i<450;i++) {
    const brgrid_pair_t* p=plano->pairs+i;
    unsigned a=slots[p->home],b=slots[p->away];
    assert(!(ocupados[p->md]&((1u<<a)|(1u<<b))));
    ocupados[p->md]|=(1u<<a)|(1u<<b);mandos[a]++;
    jogos[i][0]=a;jogos[i][1]=b;jogos[i][2]=p->md;
  }
  for (unsigned i=0;i<30;i++) assert(mandos[i]==15 && ocupados[i]==(1u<<30)-1u);
  plano=grade(2028,450,30);assert(brgrid_slots(plano,campo,slots));
  for (unsigned i=0;i<450;i++) {
    const brgrid_pair_t* p=plano->pairs+i;
    assert(jogos[i][2]==p->md && jogos[i][0]==slots[p->away] && jogos[i][1]==slots[p->home]);
  }
  printf("LPF: %u partidas no replay de 2026, Clausura %u (cenario %u), dois descensos, 450 mandos invertidos em 2028\n",
         qtd,fecho[1],v);
  free(block_test);return 0;
}
