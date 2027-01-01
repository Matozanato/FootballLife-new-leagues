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
static void montar(uint16_t,uint32_t*);
static int direitos(unsigned,int,uint32_t*,int);
static int year_test=2027,day_test,alternativa;
static unsigned char* block_test;
static unsigned qtd,dates[1000];
#include "fl26swiss.c"

static unsigned char regs[13][0x314],rounds[3][0x210],pool[1000][MATCH_STRIDE];
static uint32_t dados[65],regional[16],federal[6];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t rid)
{
  for(unsigned i=0;i<8;i++) if(rid==trfa_regs[i]) return regs[5+i];
  if(rid>=TI_GRUPO && rid<TI_GRUPO+4) return regs[rid-TI_GRUPO];
  return rid==TI_CHAVE?regs[4]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  if(r!=TI_CHAVE) return NULL;
  return k==51?rounds[0]:k==52?rounds[1]:k==54?rounds[2]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static int direitos(unsigned tipo,int ano,uint32_t* out,int cap)
{
  const unsigned n=tipo?6:16;
  if(ano!=2026 || cap<(int)n) return 0;
  memcpy(out,tipo?federal:regional,n*sizeof *out);return n;
}

static unsigned partida(uint16_t r,uint8_t fase,unsigned a,unsigned b,unsigned dia,unsigned g,unsigned h,unsigned p,unsigned q)
{
  unsigned id=++qtd;assert(id<1000 && a!=b);
  unsigned char* m=pool[id];*(uint16_t*)m=id;*(uint16_t*)(m+4)=r;m[6]=fase;*(uint16_t*)(m+8)=year_test;
  dates[id]=dia;
  unsigned mes=11;while(dia<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=dia-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=a<<14;*(uint32_t*)(m+0x18)=b<<14;
  m[0x1c]=g;m[0x1f]=h;m[0x1e]=p;m[0x21]=q;
  return id;
}

static void montar(uint16_t r,uint32_t* times)
{
  const brgrid_t* g=NULL;
  for(int i=0;i<brgrid_count;i++)if(brgrid[i].reg==r)g=brgrid+i;
  assert(g && g->rounds==30 && g->count==240);
  unsigned char* reg=reg_test(r);*(uint32_t*)(reg+0x308)=16<<16;
  memcpy(rec_clubs(reg),times,16*sizeof *times);
  for(unsigned i=0;i<240;i++) {
    const brgrid_pair_t* p=g->pairs+i;
    unsigned a=g->ids[p->home],b=g->ids[p->away];
    assert(has_club(times,16,a<<14) && has_club(times,16,b<<14));
    int vence=alternativa?a>b:a<b;
    partida(r,0,a,b,91+6*p->md,vence?2:0,vence?0:2,0,0);
  }
}

static int cadastrar(uint16_t r,uint8_t k,uint32_t* t,unsigned n,const uint16_t d[][2])
{
  unsigned char* rnd=round_test(r,k);assert(rnd && d && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=n/2;
  for(unsigned i=0;i<n/2;i++) {
    unsigned a=t[2*i]>>14,b=t[2*i+1]>>14;
    uint32_t* s=ko_slot(rnd,i);s[0]=t[2*i];s[1]=t[2*i+1];s[3]=i<<22;
    unsigned empate=k==54 || alternativa;
    unsigned ida=partida(r,k,a,b,d[i][0],0,empate?0:1,0,0);
    unsigned volta=partida(r,k,b,a,d[i][1],empate?0:1,0,k==54?4:0,k==54?3:0);
    s[2]=ida|(volta<<16);
  }
  return 1;
}

int main(void)
{
  alternativa=ler();dados[0]=2027;
  for(unsigned i=1;i<65;i++)dados[i]=ler();
  for(unsigned i=0;i<16;i++)regional[i]=ler();
  for(unsigned i=0;i<6;i++)federal[i]=ler();
  unsigned n=ler();assert(n==181);
  for(unsigned z=0,pos=0;z<8;z++) {
    unsigned k=n/8+(z<n%8);*(uint32_t*)(regs[5+z]+0x308)=k<<16;
    for(unsigned j=0;j<k;j++,pos++)rec_clubs(regs[5+z])[j]=ler()<<14;
  }
  for(unsigned i=0;i<5;i++)*(uint32_t*)(regs[i]+0x80)=TI_CID;
  block_test=calloc(TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  state_sync();day_test=87;
  ti_tick(2027,day_test);assert(!qtd);
  assert(fl26_swiss_interior_inscritos(dados,65)==64);
  for(;day_test<365;day_test++) {
    for(unsigned i=1;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)pool[i][7]|=0x40;
    ti_tick(2027,day_test);unsigned antes=qtd;ti_tick(2027,day_test);assert(qtd==antes);
  }
  assert(qtd==988);
  const brreg_t* ligas=br_comp_groups(TI_CID);
  assert(ligas && ligas->ngroups==4 && br_make_group_view(ligas));
  for(unsigned g=0;g<4;g++) {
    assert(br_group_rows[g][0].rank==1 && br_group_rows[g][0].played==30);
    assert(br_group_rows[g][15].rank==16 && br_group_rows[g][15].played==30);
  }
  uint16_t vistos[3];uint8_t tipos[3],paginas[3];
  int menu=br_cp_of(TI_CHAVE);
  assert(menu>=0 && br_cp_entries(menu,vistos,tipos,paginas,3)==3);
  assert(vistos[0]==TI_CHAVE && vistos[1]==TI_CHAVE && vistos[2]==TI_CHAVE);
  assert(tipos[0]==51 && tipos[1]==52 && tipos[2]==54 && paginas[2]==2);
  uint32_t v[22],p[65];
  assert(fl26_swiss_interior_movimentos(2027,v,22)==22 && ti_leitura(2027,p));
  assert(!memcmp(p,dados,sizeof dados) && ti_lista(v,22));
  g_nfinal=0;year_test=2028;day_test=10;g_st_off=-0x7fffffff;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;state_sync();
  uint32_t depois[22];
  assert(fl26_swiss_interior_movimentos(2027,depois,22)==22 && !memcmp(v,depois,sizeof v));
  free(block_test);
  puts("Interior: 960 jogos regulares, 28 eliminatórias e 22 direitos lidos após recarga.");
}
