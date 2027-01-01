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
static void grupos_teste(uint16_t,const uint32_t*,unsigned);
static int year_test,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[206];
#include "fl26swiss.c"

typedef struct {unsigned rid,kind,d,a,b,x,y,p,q,uso;} partida;
static partida edicao[205];
static unsigned char regs[7][0x314],rondas[5][0x210],partidas[206][MATCH_STRIDE];
static unsigned classificacao[50],finalistas[2],cefut,nacional,alternativa;

static unsigned ler(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static unsigned char* reg_test(uint16_t r)
{
  if(r>=62984 && r<=62989)return regs[r-62984];
  return r==64008?regs[6]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  return r==64008 && k>=50 && k<=54?rondas[k-50]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?partidas[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return partidas[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static void lista(uint16_t rid,const uint32_t* c,unsigned n)
{
  unsigned char* r=reg_test(rid);assert(r && n<=32 && n);
  *(uint32_t*)(r+0x308)=n<<16;
  memcpy(rec_clubs(r),c,n*sizeof *c);
}
static partida* apurar_jogo(uint16_t r,uint8_t k,unsigned a,unsigned b,int* trocar)
{
  for(unsigned i=0;i<205;i++) {
    partida* p=edicao+i;
    if(p->rid!=r || p->kind!=k)continue;
    if(p->a==a && p->b==b){*trocar=0;return p;}
    if(k>=52 && p->a==b && p->b==a){*trocar=1;return p;}
  }
  fprintf(stderr,"RID %u fase %u: %u v %u\n",r,k,a,b);
  abort();
}
static unsigned jogo(uint16_t rid,uint8_t kind,unsigned dia,uint32_t a,uint32_t b)
{
  assert(qtd<205 && dia<365 && a!=b && a>>14 && b>>14);
  unsigned id=++qtd;
  unsigned char* m=partidas[id];
  *(uint32_t*)m=id;*(uint16_t*)(m+4)=rid;m[6]=kind;*(uint16_t*)(m+8)=year_test;
  unsigned mes=11;while(dia<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=dia-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;dates[id]=dia;
  int troca;
  partida* p=apurar_jogo(rid,kind,a>>14,b>>14,&troca);
  if(p->d!=dia)fprintf(stderr,"RID %u fase %u dia %u, esperado %u\n",rid,kind,dia,p->d);
  assert(p->d==dia);
  p->uso++;
  unsigned x=p->x,y=p->y,px=p->p,py=p->q;
  /* Representa o avanço excepcional definido na Resolução 034 no replay,
     sem alterar a regra de placar aplicada a uma carreira simulada. */
  if(kind==50 && p->a==nacional && p->b==cefut) {x=5;px=5;py=4;}
  if(kind==54) {x=!alternativa;y=alternativa;}
  m[0x1c]=troca?y:x;m[0x1f]=troca?x:y;m[0x1e]=troca?py:px;m[0x21]=troca?px:py;
  return id;
}
static int cadastrar(uint16_t rid,uint8_t kind,uint32_t* times,unsigned n,const uint16_t d[][2])
{
  unsigned char* r=round_test(rid,kind);assert(r && !ko_slots(r) && n%2==0 && d);
  *(uint16_t*)r=rid;r[0x204]=(uint8_t)(n/2);
  for(unsigned i=0;i<n/2;i++) {
    uint32_t* s=ko_slot(r,i);s[0]=times[2*i];s[1]=times[2*i+1];s[3]=i<<22;
    uint16_t* ids=(uint16_t*)(s+2);
    ids[0]=jogo(rid,kind,d[i][0],s[0],s[1]);
    ids[1]=d[i][1]?jogo(rid,kind,d[i][1],s[1],s[0]):0xffff;
  }
  return 1;
}
static void grupos_teste(uint16_t rid,const uint32_t* times,unsigned n)
{
  lista(rid,times,n);
  const brgrid_t* grade=NULL;
  for(int i=0;i<brgrid_count;i++)if(brgrid[i].reg==rid)grade=brgrid+i;
  assert(grade && grade->count==n && grade->rounds==2);
  unsigned slots[32];assert(brgrid_slots(grade,rec_clubs(reg_test(rid)),slots));
  for(unsigned i=0;i<grade->count;i++) {
    const brgrid_pair_t* p=grade->pairs+i;
    uint32_t a=times[slots[p->home]],b=times[slots[p->away]];
    int troca;
    partida* m=apurar_jogo(rid,0,a>>14,b>>14,&troca);
    assert(!troca && p->md==p->leg);
    jogo(rid,0,m->d,a,b);
  }
}
static void temporada(int ano)
{
  qtd=0;year_test=ano;
  memset(partidas,0,sizeof partidas);memset(rondas,0,sizeof rondas);
  *(uint16_t*)(block_test+TODAY_OFF+8)=ano;
  for(day_test=248;day_test<342;day_test++) {
    for(unsigned i=1;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)partidas[i][7]|=0x40;
    cperu_tick(ano,day_test);
    unsigned n=qtd;
    cperu_tick(ano,day_test);
    assert(qtd==n);
  }
  if(qtd!=205)fprintf(stderr,"%d: %u jogos de 205 na Copa Perú\n",ano,qtd);
  assert(qtd==205);
  cperu_linha tabela[50];
  assert(cperu_tabela(ano,tabela,1));
  for(unsigned i=0;i<50;i++)assert((tabela[i].row.club>>14)==classificacao[i]);
  assert(br_comp_groups(833)==&cperu_menu && br_make_group_view(&cperu_menu));
  for(unsigned i=0;i<50;i++) {
    const br_screen_row* linha=&br_group_rows[i/25][i%25];
    assert(linha->rank==i+1 && linha->played==6 && linha->club>>14==classificacao[i]);
  }
  uint32_t premiados[2];
  assert(fl26_swiss_copa_peru_acessos(ano,premiados,2)==2);
  assert(premiados[0]==finalistas[alternativa] && premiados[1]==finalistas[!alternativa]);
  assert(!fl26_swiss_copa_peru_acessos(ano-1,premiados,2));
}
int main(int argc,char** argv)
{
  assert(argc==2);alternativa=atoi(argv[1]);assert(alternativa<=1);
  for(unsigned i=0;i<205;i++) {
    partida* p=edicao+i;
    p->rid=ler();p->kind=ler();p->d=ler();p->a=ler();p->b=ler();p->x=ler();p->y=ler();p->p=ler();p->q=ler();
  }
  for(unsigned i=0;i<50;i++)classificacao[i]=ler();
  finalistas[0]=ler();finalistas[1]=ler();cefut=ler();nacional=ler();
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint32_t*)(regs[5]+0x80)=833;
  temporada(2026);temporada(2027);
  for(unsigned i=0;i<205;i++)assert(edicao[i].uso==2);
  free(block_test);
  printf("Copa Perú: 50 clubes, 150 jogos zonais, 55 eliminatórias em duas edições; acessos %u e %u.\n",
         finalistas[alternativa],finalistas[!alternativa]);
}
