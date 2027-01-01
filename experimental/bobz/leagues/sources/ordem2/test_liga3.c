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
static void liga3_grupos_teste(uint16_t,const uint32_t*,unsigned);
static int year_test,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[369];
#include "fl26swiss.c"

typedef struct {unsigned rid,round,d,a,b,x,y,uso;} partida;
static partida edicao[354],quartas[4];
static unsigned char regs[10][0x314],rondas[3][0x210],partidas[369][MATCH_STRIDE];
static const uint8_t kinds[]={51,52,54};
static unsigned quedas[8],alternativa;

static unsigned ler(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static unsigned char* reg_test(uint16_t r)
{
  if(r>=62976 && r<=62983)return regs[r-62976];
  return r==64000?regs[8]:r==344?regs[9]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  for(unsigned i=0;i<3;i++)if(r==64000 && kinds[i]==k)return rondas[i];
  return NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?partidas[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return partidas[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static void lista(uint16_t rid,const uint32_t* c,unsigned n)
{
  unsigned char* r=reg_test(rid);assert(r && n<=32);
  *(uint32_t*)(r+0x308)=n<<16;
  if(n)memcpy(rec_clubs(r),c,n*sizeof *c);
}
static unsigned jogo(uint16_t rid,uint8_t kind,unsigned dia,uint32_t a,uint32_t b,unsigned x,unsigned y)
{
  assert(qtd<368 && dia<365 && a!=b && a>>14 && b>>14);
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
  *(uint16_t*)r=rid;r[0x204]=(uint8_t)(n/2);
  for(unsigned i=0;i<n/2;i++) {
    uint32_t* s=ko_slot(r,i);s[0]=times[2*i];s[1]=times[2*i+1];s[3]=i<<22;
    uint16_t* ids=(uint16_t*)(s+2);
    unsigned a=alternativa?3:0,b=alternativa?0:3,c=alternativa?0:5,e=alternativa?5:0;
    if(kind==51 && year_test==2026) {
      assert((s[0]>>14)==quartas[i].a && (s[1]>>14)==quartas[i].b);
      assert(d[i][0]==328 && d[i][1]==331+(i>=2));
      a=quartas[i].x;b=quartas[i].y;
    }
    ids[0]=jogo(rid,kind,d[i][0],s[0],s[1],a,b);
    ids[1]=jogo(rid,kind,d[i][1],s[1],s[0],c,e);
  }
  return 1;
}
static void liga3_grupos_teste(uint16_t rid,const uint32_t* times,unsigned n)
{
  lista(rid,times,n);
  const brgrid_t* grade=NULL;
  for(int i=0;i<brgrid_count;i++)if(brgrid[i].reg==rid)grade=brgrid+i;
  assert(grade && grade->count==n*(n-1));
  unsigned slots[32];assert(brgrid_slots(grade,rec_clubs(reg_test(rid)),slots));
  unsigned g=rid-LIGA3_BASE;
  uint32_t ref[10];
  if(g<4)for(unsigned i=0;i<n;i++)ref[i]=liga3_inscritos[g][i];
  else for(unsigned i=0;i<n;i++)ref[i]=times[i]>>14;
  for(unsigned i=0;i<grade->count;i++) {
    const brgrid_pair_t* p=grade->pairs+i;
    uint32_t h=times[slots[p->home]],v=times[slots[p->away]];
    unsigned a=ref[slots[p->home]],b=ref[slots[p->away]],j=0;
    while(j<354 && (edicao[j].rid!=rid || edicao[j].a!=a || edicao[j].b!=b))j++;
    assert(j<354 && edicao[j].round==1+p->md);
    partida* m=edicao+j;
    m->uso++;
    if(m->x==255 && year_test==2026)continue;
    jogo(rid,0,m->d,h,v,m->x==255?1:m->x,m->x==255?1:m->y);
  }
}
static unsigned temporada(int ano)
{
  qtd=0;year_test=ano;
  memset(partidas,0,sizeof partidas);memset(rondas,0,sizeof rondas);
  *(uint16_t*)(block_test+TODAY_OFF+8)=ano;
  for(day_test=145;day_test<365;day_test++) {
    for(unsigned i=1;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)partidas[i][7]|=0x40;
    liga3_tick(ano,day_test);
    unsigned n=qtd;
    liga3_tick(ano,day_test);
    assert(qtd==n);
  }
  if(qtd!=(ano==2026?366:368)) {
    fprintf(stderr,"%d: %u partidas da Liga3\n",ano,qtd);
    for(unsigned g=0;g<4;g++) {
      uint32_t c[10];br_row_t r[10];
      assert(liga3_campo(g,c));
      int jogados=0,total=br_reg_matches(liga3_regs[g],ano,&jogados);
      fprintf(stderr,"Grupo %u: %d/%d, tabela %d, campo final %u\n",g,jogados,total,
              liga3_tabela(g,ano,c,r,NULL),rec_count(reg_test(liga3_regs[g+4])));
    }
  }
  assert(qtd==(ano==2026?366:368));
  uint32_t resultado[9];
  assert(fl26_swiss_liga3_movimentos(ano,resultado,9)==9);
  if(ano==2026)
    for(unsigned i=0;i<8;i++)assert(resultado[1+2*(i/2)]==quedas[i] || resultado[2+2*(i/2)]==quedas[i]);
  return resultado[0];
}
int main(int argc,char** argv)
{
  assert(argc==2);alternativa=atoi(argv[1]);
  for(unsigned i=0;i<354;i++) {
    partida* p=edicao+i;
    p->rid=ler();p->round=ler();p->d=ler();p->a=ler();p->b=ler();p->x=ler();p->y=ler();
  }
  for(unsigned i=0;i<4;i++) {
    partida* p=quartas+i;
    p->a=ler();p->b=ler();p->x=ler();p->y=ler();
  }
  for(unsigned i=0;i<8;i++)quedas[i]=ler();
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint32_t*)(regs[7]+0x80)=832;
  lista(344,NULL,0);
  unsigned campeao=temporada(2026);
  for(unsigned i=0;i<354;i++)assert(edicao[i].uso==1);
  uint32_t filial=liga3_adversario(campeao<<14);
  if(filial) {
    uint32_t bloqueio[9];
    lista(344,&filial,1);
    assert(!fl26_swiss_liga3_movimentos(2026,bloqueio,9));
    lista(344,NULL,0);
  }
  uint32_t futuros[10];
  assert(liga3_campo(0,futuros));
  futuros[8]=78700u<<14;lista(62976,futuros,9);
  unsigned novo=temporada(2027);
  assert(rec_clubs(reg_test(62976))[8]>>14==78700);
  for(unsigned i=0;i<354;i++)assert(edicao[i].uso==2);
  free(block_test);
  printf("Liga3: 304/306 mandos regionais jogados, 48 finais de grupo, 14 eliminatórias, oito descensos; campeões %u / %u.\n",campeao,novo);
}
