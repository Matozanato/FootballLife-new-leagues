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
static void caliente_grupos_teste(uint16_t,const uint32_t*);
static int year_test,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[60];
#include "fl26swiss.c"

typedef struct {unsigned rid,kind,round,d,a,b,x,y,p1,p2,used;} partida;
static partida edicao[59];
static unsigned char regs[5][0x314],rondas[4][0x210],partidas[60][MATCH_STRIDE];
static const uint8_t kinds[]={50,51,52,54};
static int alternativa;

static unsigned ler(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static unsigned char* reg_test(uint16_t r)
{
  const uint16_t ids[]={1567,2591,543,226,344};
  for(unsigned i=0;i<5;i++)if(ids[i]==r)return regs[i];
  return NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  for(unsigned i=0;i<4;i++)if(r==543 && kinds[i]==k)return rondas[i];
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
  memcpy(rec_clubs(r),c,n*sizeof *c);
}
static unsigned jogo(uint16_t rid,uint8_t kind,unsigned dia,uint32_t a,uint32_t b,unsigned seed)
{
  assert(qtd<59 && dia<365 && a!=b);
  unsigned id=++qtd;
  unsigned char* m=partidas[id];
  *(uint32_t*)m=id;*(uint16_t*)(m+4)=rid;m[6]=kind;*(uint16_t*)(m+8)=year_test;
  unsigned mes=11;while(dia<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=dia-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;dates[id]=dia;
  if(year_test==2026) {
    unsigned j=0;
    while(j<59 && (edicao[j].rid!=rid || edicao[j].kind!=kind || edicao[j].a!=a>>14 || edicao[j].b!=b>>14))++j;
    if(j==59 || edicao[j].d!=dia)
      fprintf(stderr,"RID %u tipo %u dia %u times %u %u (esperado dia %u)\n",rid,kind,dia,a>>14,b>>14,j<59?edicao[j].d:0);
    assert(j<59 && edicao[j].d==dia && !edicao[j].used);
    partida* p=edicao+j;p->used=1;
    m[0x1c]=p->x;m[0x1f]=p->y;m[0x1e]=p->p1;m[0x21]=p->p2;
    if(kind==54 && alternativa) {m[0x1c]=0;m[0x1f]=2;}
  } else {
    m[0x1c]=kind?3:2;
    m[0x1f]=kind?0:seed%4;
    if(kind==52 && seed%2) m[0x1c]=1;
  }
  return id;
}
static int cadastrar(uint16_t rid,uint8_t kind,uint32_t* times,unsigned n,const uint16_t d[][2])
{
  unsigned char* r=round_test(rid,kind);assert(r && !ko_slots(r) && n%2==0 && d);
  *(uint16_t*)r=rid;r[0x204]=(uint8_t)(n/2);
  for(unsigned i=0;i<n/2;i++) {
    uint32_t* s=ko_slot(r,i);s[0]=times[2*i];s[1]=times[2*i+1];s[3]=i<<22;
    uint16_t* ids=(uint16_t*)(s+2);
    ids[0]=jogo(rid,kind,d[i][0],s[0],s[1],2*i);
    ids[1]=d[i][1]?jogo(rid,kind,d[i][1],s[1],s[0],2*i+1):0xffff;
  }
  return 1;
}
static void caliente_grupos_teste(uint16_t rid,const uint32_t* campo)
{
  lista(rid,campo,17);
  const brgrid_t* grade=NULL;
  for(int i=0;i<brgrid_count;i++)if(brgrid[i].reg==rid)grade=brgrid+i;
  assert(grade && grade->count==21);
  unsigned slots[32];assert(brgrid_slots(grade,rec_clubs(reg_test(rid)),slots));
  for(unsigned i=0;i<grade->count;i++) {
    const brgrid_pair_t* p=grade->pairs+i;
    uint32_t a=campo[slots[p->home]],b=campo[slots[p->away]];
    unsigned d=160+7*p->md;
    if(year_test==2026) {
      unsigned j=0;
      while(j<42 && (edicao[j].rid!=rid || edicao[j].a!=a>>14 || edicao[j].b!=b>>14))j++;
      assert(j<42 && edicao[j].round==1+p->md);
      d=edicao[j].d;
    }
    jogo(rid,0,d,a,b,i);
  }
}
static void temporada(int ano,uint32_t premiados[2])
{
  qtd=0;year_test=ano;
  memset(partidas,0,sizeof partidas);memset(rondas,0,sizeof rondas);
  *(uint16_t*)(block_test+TODAY_OFF+8)=ano;
  for(day_test=151;day_test<=350;day_test++) {
    for(unsigned i=1;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)partidas[i][7]|=0x40;
    caliente_tick(ano,day_test);
    unsigned n=qtd;
    caliente_tick(ano,day_test);
    assert(qtd==n);
    if(day_test<318)assert(!ccup_ko_winner(543) && !winner_now(543));
  }
  if(qtd!=59)fprintf(stderr,"%d: %u partidas da Copa Caliente\n",ano,qtd);
  assert(qtd==59 && fl26_swiss_caliente_premios(ano,premiados,2)==2);
  assert((ccup_ko_winner(543)>>14)==premiados[0] && (winner_now(543)>>14)==premiados[0]);
}
int main(int argc,char** argv)
{
  assert(argc==2);alternativa=atoi(argv[1]);
  for(unsigned i=0;i<59;i++) {
    partida* p=edicao+i;
    p->rid=ler();p->kind=ler();p->round=ler();p->d=ler();p->a=ler();p->b=ler();
    p->x=ler();p->y=ler();p->p1=ler();p->p2=ler();
  }
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint32_t*)(regs[1]+0x80)=441;
  uint32_t premios[2],campo[34],elite[18],liga2[18];
  temporada(2026,premios);
  assert(premios[0]==(alternativa?73545:2216) && premios[1]==(alternativa?2216:73545));
  for(unsigned i=0;i<59;i++)assert(edicao[i].used);
  assert(caliente_campos(2026,campo));
  memcpy(elite,campo,sizeof elite);memcpy(liga2,campo+18,16*sizeof *liga2);
  caliente_trocar(campo+17);elite[17]=campo[17];liga2[0]=campo[18];
  liga2[15]=78721u<<14;liga2[16]=78700u<<14;liga2[17]=78702u<<14;
  lista(226,elite,18);lista(344,liga2,18);
  assert(caliente_campos(2027,campo) && has_club(campo,34,78721u<<14) && !has_club(campo,34,78702u<<14));
  for(unsigned i=0;i<18;i++)assert(has_club(campo,34,elite[i]));
  for(unsigned i=0;i<34;i++)assert(!has_club(campo,i,campo[i]));
  year_test=2027;day_test=10;*(uint16_t*)(block_test+TODAY_OFF+8)=2027;
  memset(rondas,0,sizeof rondas);
  uint32_t retidos[2];
  assert(fl26_swiss_caliente_premios(2026,retidos,2)==2 && !memcmp(premios,retidos,sizeof premios));
  assert(!fl26_swiss_caliente_premios(2025,retidos,2) && !winner_now(543));
  br_row_t bonus[3]={{.club=premios[0]<<14,.pts=11},{.club=premios[1]<<14,.pts=20},{.club=73770u<<14,.pts=2}};
  caliente_bonus(bonus,3,2026);
  assert(bonus[0].pts==11 && bonus[1].pts==20 && bonus[2].pts==2);
  caliente_bonus(bonus,3,2027);
  assert(bonus[0].pts==13 && bonus[1].pts==21 && bonus[2].pts==2);
  memcpy(retidos,premios,sizeof premios);
  temporada(2027,premios);
  uint32_t ano_anterior[2];
  assert(fl26_swiss_caliente_premios(2026,ano_anterior,2)==2 && !memcmp(retidos,ano_anterior,sizeof retidos));
  free(block_test);
  puts("Copa Caliente: 34 clubes, 59 jogos em 2026 e 2027, mandos, campeão, vice e virada.");
}
