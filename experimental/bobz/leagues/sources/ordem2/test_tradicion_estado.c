#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int agendar_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int,int,int,int,const uint16_t[][2]);
static void inscricao_test(uint16_t,const uint32_t*,unsigned);
static int year_test=2026,day_test=362,ajuste,dates[76];
static unsigned char* block_test;
#include "fl26swiss.c"
#ifdef TC_CID
#define TC_INTEGRADA 1
#else
#include <tradicion_runtime.h>
#endif

static unsigned char mundo[128][MATCH_STRIDE],rondas[3][0x210],regbuf[0x314];
static unsigned usados,registros,etapas,cenario;
static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){return r==TC_CHAVE?regbuf:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){return r==TC_CHAVE && k>=51 && k<=53?rondas[k-51]:NULL;}
static unsigned char* match_test(uint16_t id){return id<usados?mundo[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=usados;return mundo[0];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)t;(void)n;(void)a;(void)b;abort();
}

typedef struct {unsigned g,a,b,x,y;} placar;

static void gravar(unsigned jan,const placar* p)
{
  unsigned id=usados++;assert(id<111);
  unsigned char* m=mundo[id];
  *(uint16_t*)m=(uint16_t)id;
  *(uint16_t*)(m+4)=TC_REG+p->g-1+4*jan;m[7]=0x40;
  *(uint16_t*)(m+8)=2026+jan;
  *(uint32_t*)(m+0x14)=p->a<<14;*(uint32_t*)(m+0x18)=p->b<<14;
  m[0x1c]=p->x;m[0x1f]=p->y;
}

static unsigned decisivo(uint16_t rid,uint8_t k,uint32_t h,uint32_t a,unsigned x,unsigned y)
{
  unsigned id=usados++;assert(id<128);
  unsigned char* m=mundo[id];
  *(uint16_t*)m=(uint16_t)id;*(uint16_t*)(m+4)=rid;m[6]=k;m[7]=0x40;
  *(uint16_t*)(m+8)=2027;*(uint32_t*)(m+0x14)=h;*(uint32_t*)(m+0x18)=a;
  m[0x1c]=x;m[0x1f]=y;
  return id;
}

static int agendar_test(uint16_t rid,uint8_t k,uint32_t* t,unsigned n,int ano,int hoje,
                        int ida,int volta,int limite,const uint16_t d[][2])
{
  assert(rid==TC_CHAVE && ano==2027 && k>=51 && k<=53 && hoje==volta);
  assert(n==(4u>>(k-51)) && limite==volta+3);
  assert(ida==tc_datas[k-51][0] && volta==tc_datas[k-51][1]);
  unsigned char* r=round_test(rid,k);assert(!ko_slots(r));
  *(uint16_t*)r=rid;r[0x204]=n;
  for(unsigned i=0;i<n;i++) {
    assert(d[i][0]==ida && d[i][1]==volta && t[2*i]!=t[2*i+1]);
    uint32_t* s=ko_slot(r,i);s[0]=t[2*i];s[1]=t[2*i+1];s[3]=i<<22;
    unsigned a=decisivo(rid,k,s[0],s[1],cenario?0:2,cenario?2:0);
    unsigned b=decisivo(rid,k,s[1],s[0],0,0);
    s[2]=a|(b<<16);
  }
  etapas++;
  return 1;
}

static void inscricao_test(uint16_t rid,const uint32_t* t,unsigned n)
{
  assert(rid==TC_REG+registros);
  int jan=registros>=4;
  unsigned g=registros%4;
  assert(n==(jan && g==1?4u:tc_larguras[g]));
  const brgrid_t* g1=brreg_grid(rid,n);unsigned slots[6];
  assert(g1 && g1->count==(jan?tc_janeiro[g]:tc_corte(g)) && brgrid_slots(g1,t,slots));
  registros++;
}

static void iguais(const br_row_t* r,const int* v)
{
  assert(r->pts==v[0] && r->played==v[1] && r->w==v[2] && r->played-r->w-v[4]==v[3]);
  assert(r->gf==v[5] && r->gf-r->gd==v[6] && r->gd==v[7]);
}

int main(int argc,char** argv)
{
  assert(argc==2);cenario=atoi(argv[1]);
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  g_base=1;
  assert(!tc_ativa());*(uint32_t*)(regbuf+0x80)=TC_CID;
  day_test=300;tc_tick(2026,day_test);assert(registros==4 && brgrid_count==4);
  day_test=362;
  state_sync();
  placar p[110];
  for(unsigned i=0;i<110;i++) p[i]=(placar){ler(),ler(),ler(),ler(),ler()};
  int tot[23][2][8];
  for(unsigned i=0;i<23;i++) for(unsigned j=0;j<2;j++)
    for(unsigned k=0;k<8;k++) assert(scanf("%d",&tot[i][j][k])==1);
  uint32_t esperado[10];for(unsigned i=0;i<10;i++) esperado[i]=ler();
  for(unsigned i=0;i<98;i++) gravar(0,p+i);
  unsigned g=p[98].g-1;
  assert(!tc_arquivar(g,2026));
  gravar(0,p+98);
  unsigned base=0;
  for(unsigned g=0;g<4;g++) {
    br_row_t t[6];
    assert(tc_arquivar(g,2026) && tc_tabela(g,2026,0,t));
    for(unsigned j=0;j<tc_larguras[g];j++) iguais(t+j,tot[base+j][0]);
    base+=tc_larguras[g];
  }
  g=p[0].g-1;
  gravar(0,p);uint32_t duplicado[30];assert(!tc_ler(g,2026,0,duplicado));
  memset(mundo,0,sizeof mundo);usados=0;g_nfinal=0;
  year_test=2027;day_test=2;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  ajuste=75-year_test*365;
  state_sync();
  assert(g_nfinal==4);
  tc_tick(2027,day_test);assert(registros==8 && brgrid_count==8);
  for(unsigned i=99;i<110;i++) gravar(1,p+i);
  base=0;
  for(unsigned g=0;g<4;g++) {
    br_row_t t[6];assert(tc_tabela(g,2026,1,t));
    for(unsigned j=0;j<tc_larguras[g];j++) iguais(t+j,tot[base+j][1]);
    base+=tc_larguras[g];
    assert(!tc_arquivo_ler(g,2025,duplicado));
  }
  uint32_t t[8],ret[2],premios[4];assert(tc_classificados(2026,t,ret));
  for(unsigned i=0;i<8;i++) assert(t[i]>>14==esperado[i]);
  for(unsigned i=0;i<2;i++) assert(ret[i]>>14==esperado[8+i]);
  assert(!fl26_swiss_tradicion_fecho(2026,premios,4));
  for(unsigned i=0;i<3;i++){day_test=tc_datas[i][1];tc_tick(2027,day_test);}
  assert(etapas==3 && usados==25);
  assert(fl26_swiss_tradicion_fecho(2026,premios,4)==4 && !fl26_swiss_tradicion_fecho(2027,premios,4));
  for(unsigned i=0;i<4;i++) assert(premios[i]==esperado[cenario?(i==0?7:i==1?3:6+i):(i==0?0:i==1?4:6+i)]);
#ifdef TC_INTEGRADA
  const brreg_t* menu=br_comp_groups(TC_CID);
  assert(menu==&tc_menu && br_make_group_view(menu));
  for(unsigned g=0;g<4;g++) {
    assert(br_group_view[g][1]-br_group_view[g][0]==tc_larguras[g]*sizeof(br_screen_row));
    for(unsigned j=0;j<tc_larguras[g];j++) assert(br_group_rows[g][j].played==2*(tc_larguras[g]-1));
  }
  uint16_t r[3];uint8_t k[3],pag[3];
  assert(br_cp_entries(BR_LOCAL_CP+32,r,k,pag,3)==3);
  for(unsigned i=0;i<3;i++)assert(r[i]==TC_CHAVE && k[i]==51+i && pag[i]==i);
  assert(fl26_swiss_cup_winner(TC_CHAVE)>>14==premios[0]);
#endif
  free(block_test);
  puts("Tradición Copera: 99 resultados gravados e relidos em janeiro após reinício, 11 novos, 14 decisivos e quatro destinos.");
}
