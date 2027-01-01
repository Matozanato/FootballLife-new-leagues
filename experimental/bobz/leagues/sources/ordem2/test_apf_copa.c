#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define FL26_STATE_TEST 1
static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int cadastrar(uint16_t,uint8_t,uint32_t*,unsigned,const uint16_t[][2]);
static void lista(uint16_t,const uint32_t*,unsigned);
static void triangular_test(uint16_t,int,const uint32_t*,const uint8_t*);
static int year_test,day_test;
static unsigned char* block_test;
static unsigned qtd, dates[79],triangulares;
#include "fl26swiss.c"

typedef struct {uint16_t rid,kind,d;uint32_t a_hi,b_hi;uint8_t ga,gb,pa,pb,used;} partida;
static partida edicao[78];
static unsigned char regs[8][0x314],rondas[10][0x210],partidas[79][MATCH_STRIDE];
static int alternativa;

int state_test_date(void){return year_test*365+day_test;}
uint32_t state_test_user(void){return 73507;}
const char* state_test_path(void){return "copa-apf-state.bin";}

static unsigned ler(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static unsigned char* reg_test(uint16_t r){
  const uint16_t ids[]={1565,2589,4637,5661,3613,541,225,342};
  static unsigned char metropolitana[0x314];
  if(r==343)return metropolitana;
  for(unsigned i=0;i<8;i++)if(ids[i]==r)return regs[i];
  return NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k){
  for(unsigned i=0;i<10;i++)if(apf_copa_etapas[i].rid==r && apf_copa_etapas[i].kind==k)return rondas[i];
  return NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?partidas[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return partidas[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b){
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}

static void lista(uint16_t rid,const uint32_t* c,unsigned n){
  unsigned char* r=reg_test(rid);assert(r && n<=32);
  *(uint32_t*)(r+0x308)=n<<16;
  memcpy(rec_clubs(r),c,n*sizeof *c);
}

static unsigned jogo(uint16_t rid,uint8_t kind,unsigned dia,uint32_t a,uint32_t b,unsigned seed){
  assert(qtd<78 && dia<365 && a!=b);
  unsigned id=++qtd;
  unsigned char* m=partidas[id];
  *(uint32_t*)m=id;*(uint16_t*)(m+4)=rid;m[6]=kind;*(uint16_t*)(m+8)=year_test;
  unsigned mes=11;while(dia<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=dia-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;dates[id]=dia;
  if(year_test==2026) {
    unsigned j=0;
    while(j<78 && (edicao[j].rid!=rid || edicao[j].kind!=kind || edicao[j].a_hi!=a>>14 || edicao[j].b_hi!=b>>14))++j;
    if(j==78)fprintf(stderr,"RID %u tipo %u dia %u times %u %u\n",rid,kind,dia,a>>14,b>>14);
    assert(j<78 && edicao[j].d==dia && !edicao[j].used);
    partida* p=edicao+j;p->used=1;
    m[0x1c]=p->ga;m[0x1f]=p->gb;m[0x1e]=p->pa;m[0x21]=p->pb;
    if(rid==541 && kind==54) {m[0x1c]=!alternativa;m[0x1f]=alternativa;}
  } else {
    m[0x1c]=kind?1:2;
    m[0x1f]=kind?0:seed;
  }
  return id;
}

static int cadastrar(uint16_t rid,uint8_t kind,uint32_t* lista,unsigned n,const uint16_t d[][2]){
  unsigned char* r=round_test(rid,kind);assert(r && !ko_slots(r) && n%2==0 && d);
  *(uint16_t*)r=rid;r[0x204]=(uint8_t)(n/2);
  for(unsigned i=0;i<n/2;i++) {
    uint32_t* s=ko_slot(r,i);s[0]=lista[2*i];s[1]=lista[2*i+1];s[3]=i<<22;
    s[2]=0xffff0000u | jogo(rid,kind,d[i][0],s[0],s[1],i);
  }
  return 1;
}

static void triangular_test(uint16_t rid,int ano,const uint32_t* campo,const uint8_t* pares){
  assert(ano==year_test);
  lista(rid,campo,3);
  unsigned n=0;
  for(unsigned i=0;i<78;i++)if(edicao[i].rid==rid){
    jogo(rid,0,edicao[i].d,campo[pares[n*2]],campo[pares[n*2+1]],n);
    ++n;
  }
  assert(n==3);triangulares++;
}

static unsigned temporada(int ano){
  qtd=triangulares=0;year_test=ano;
  memset(partidas,0,sizeof partidas);memset(rondas,0,sizeof rondas);
  *(uint16_t*)(block_test+TODAY_OFF+8)=ano;
  for(day_test=145;day_test<=345;day_test++) {
    for(unsigned i=1;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)partidas[i][7]|=0x40;
    unsigned antes=qtd;
    apf_copa_tick(ano,day_test);
    apf_copa_tick(ano,day_test);
    assert(qtd>=antes);
    if(day_test<339)assert(!ccup_ko_winner(541) && !winner_now(541));
  }
  if(qtd!=78) fprintf(stderr,"%d: %u jogos, %u triangulares\n",ano,qtd,triangulares);
  assert(qtd==78 && triangulares==2);
  assert(ccup_ko_winner(541)==winner_now(541));
  unsigned vencedor=winner_now(541)>>14;
  year_test++;
  day_test=10;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  assert(!winner_now(541));
  assert((fl26_swiss_kept_winner(541,60)>>14)==vencedor);
  return vencedor;
}

static void conferir_triangular(void){
  const apf_copa_tri_t* tri=apf_copa_tris+1;
  unsigned char* partidas_tri[3];
  unsigned m=0;
  for(unsigned i=1;i<=qtd;i++) {
    if(*(uint16_t*)(partidas[i]+4)==tri->rid) {assert(m<3);partidas_tri[m++]=partidas[i];}
  }
  assert(m==3);
  uint32_t campo[3],classificados[2]={1,2};
  assert(apf_copa_campo(tri->rid,3,campo));
  unsigned char* wo=partidas_tri[0];
  assert(wo[0x1c]==3 && wo[0x1f]==0);
  *(uint16_t*)(wo+4)=0;
  assert(!apf_copa_tri_ordem(tri,2026,classificados));
  *(uint16_t*)(wo+4)=tri->rid;
  wo[7]&=~0x40;
  assert(!apf_copa_tri_ordem(tri,2026,classificados));
  assert(classificados[0]==1 && classificados[1]==2);
  wo[7]|=0x40;
  assert(apf_copa_tri_ordem(tri,2026,classificados));
  assert(classificados[0]==campo[0] && classificados[1]==campo[1]);
  for(unsigned i=0;i<3;i++) partidas_tri[i][0x1c]=partidas_tri[i][0x1f]=1;
  classificados[0]=1;classificados[1]=2;
  assert(!apf_copa_tri_ordem(tri,2026,classificados));
  assert(classificados[0]==1 && classificados[1]==2);
  puts("Triangular Oeste: partida ausente ou adiada fica pendente, W.O. concluído classifica e empate integral não tem saída automática.");
}

int main(int argc,char** argv){
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint32_t*)(regs[3]+0x80)=439;
  if(argc==4 && !strcmp(argv[1],"recarga")){
    year_test=atoi(argv[2]);day_test=10;
    *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
    unsigned vencedor=(unsigned)atoi(argv[3]);
    assert(!winner_now(541) && (fl26_swiss_kept_winner(541,60)>>14)==vencedor);
    puts("RID 541: campeão recuperado do arquivo de estado com o processo e as partidas vazios.");
    free(block_test);
    return 0;
  }
  assert(argc==2);alternativa=atoi(argv[1]);
  for(unsigned i=0;i<78;i++){
    partida* p=edicao+i;
    p->rid=ler();p->kind=ler();p->d=ler();p->a_hi=ler();p->b_hi=ler();p->ga=ler();p->gb=ler();p->pa=ler();p->pb=ler();
  }
  unsigned esperado=ler(),outro=ler();
  assert(temporada(2026)==(alternativa?outro:esperado));
  for(unsigned i=0;i<78;i++)assert(edicao[i].used);
  conferir_triangular();
  uint32_t c[74];assert(apf_copa_participantes(2026,c));
  c[46]=c[0];
  lista(342,c+46,16);lista(225,c+62,12);
  uint32_t m[18];for(unsigned j=0;j<18;j++)m[j]=(80000+j)<<14;
  lista(343,m,18);
  assert(apf_copa_participantes(2027,c) && c[0]==m[0] && (c[46]>>14)==apf_copa_ids[0]);
  for(unsigned j=0;j<74;j++)assert(!has_club(c,j,c[j]));
  unsigned campeao27=temporada(2027);
  assert(campeao27);
  free(block_test);
  printf("campeao27 %u\n",campeao27);
  puts("Copa Paraguay: 74 inscritos, 78 jogos em 2026 e 2027; campeão e troca de categoria conferidos.");
}
