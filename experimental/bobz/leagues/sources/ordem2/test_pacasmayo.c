#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>

static int year_test=2026;
static int day_test;
static unsigned dates[128],total,list_calls;
static unsigned char* block_test;
static unsigned char *reg_test(uint16_t),*round_test(uint16_t,uint32_t),*match_test(uint16_t),*matches_test(uint32_t*);
static void lista(uint16_t,const uint32_t*,unsigned);
static char criar_pac(void*,void*,uint64_t,uint64_t,uint64_t,uint64_t);
static char agendar_pac(void*,uint64_t,uint64_t);
#include "fl26swiss.c"
#include "pacasmayo_fixture.h"

static unsigned char regs[3][0x314],rodadas[2][0x210],jogos[128][MATCH_STRIDE];

static unsigned char* reg_test(uint16_t r)
{
  if (r==PE_PAC_LIGA) return regs[0];
  if (r==PE_PAC_CHAVE) return regs[1];
  if (r==PE_PAC_DESTINO) return regs[2];
  return NULL;
}

static unsigned char* round_test(uint16_t r,uint32_t kind)
{
  if (r!=PE_PAC_CHAVE || (kind!=0x34 && kind!=0x35)) return NULL;
  return rodadas[kind==0x35];
}

static unsigned char* match_test(uint16_t id) {return id && id<=total?jogos[id]:NULL;}
static unsigned char* matches_test(uint32_t* n) {*n=total;return jogos[1];}

static void lista(uint16_t r,const uint32_t* t,unsigned n)
{
  unsigned char* reg=reg_test(r);
  assert(reg);
  memcpy(rec_clubs(reg),t,n*sizeof *t);
  *(uint32_t*)(reg+0x308)=n<<16;
  list_calls++;
}

static void inscritos(uint16_t r,const uint32_t* ids,unsigned n)
{
  uint32_t field[32];
  for (unsigned i=0;i<n;i++) field[i]=ids[i]<<14;
  lista(r,field,n);
}

static unsigned partida(uint16_t r,uint8_t kind,uint32_t a,uint32_t b,int jogado,int x,int y)
{
  unsigned id=++total;
  assert(id<sizeof jogos/sizeof jogos[0]);
  unsigned char* m=jogos[id];
  *(uint32_t*)m=id;*(uint16_t*)(m+4)=r;m[6]=kind;m[7]=jogado?0x40:0;
  *(uint16_t*)(m+8)=year_test;*(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;
  m[0x1c]=x;m[0x1f]=y;
  return id;
}

static char criar_pac(void* ctx,void* vec,uint64_t r,uint64_t kind,uint64_t perna,uint64_t serie)
{
  assert(!ctx && r==PE_PAC_CHAVE && perna<=1 && serie<4);
  uint32_t* campo=*(uint32_t**)vec;
  unsigned char* round=round_test((uint16_t)r,(uint8_t)kind);
  *(uint16_t*)round=(uint16_t)r;
  uint32_t* slot=ko_slot(round,(int)serie);
  if (round[0x204]<=serie) {
    assert(round[0x204]++==serie);
    slot[2]=UINT32_MAX;slot[3]=(unsigned)serie<<22;
  }
  slot[0]=campo[2*serie];slot[1]=campo[2*serie+1];
  ((uint16_t*)(slot+2))[perna]=partida((uint16_t)r,(uint8_t)kind,slot[perna],slot[1-perna],0,0,0);
  jogos[total][7]|=(uint8_t)(perna<<4);
  return 1;
}

static char agendar_pac(void* ctx,uint64_t dia,uint64_t id)
{
  assert(ctx && id<=total && dia>=143 && dia<=153);
  dates[id]=(unsigned)dia;
  return 1;
}

static void placar(const uint32_t j[5],unsigned fase)
{
  for (unsigned k=21;k<=total;k++) {
    unsigned char* m=jogos[k];
    if (m[6]!=fase || (*(uint32_t*)(m+0x14)>>14)!=j[1] || (*(uint32_t*)(m+0x18)>>14)!=j[2]) continue;
    assert(!(m[7]&0x40) && dates[k]==j[0]);
    m[7]|=0x40;m[0x1c]=(uint8_t)j[3];m[0x1f]=(uint8_t)j[4];
    return;
  }
  assert(!"Partida da série ausente ou com mando divergente.");
}

static int config(int (*registrar)(const uint32_t*,int),
                  const uint32_t* v,unsigned n,unsigned coluna)
{
  uint32_t dados[80];
  assert(n<=80);
  memcpy(dados,v,n*sizeof *dados);
  dados[coluna]=year_test;
  return registrar(dados,n);
}

#define CONFIG(fn,v,i) config(fn,v,sizeof v/sizeof *v,i)
static void carregar(int alternativa)
{
  brreg_count=pe_local_n=brgrid_count=0;
  assert(fl26_swiss_brgrid(pac_grade,sizeof pac_grade/sizeof *pac_grade)==20);
  assert(fl26_swiss_brgrid(lib_grade,sizeof lib_grade/sizeof *lib_grade)==48);
  assert(CONFIG(fl26_swiss_brregional,lib_config,2)==2);
  assert((alternativa ? CONFIG(fl26_swiss_brregional,pac_carreira,2)
                      : CONFIG(fl26_swiss_brregional,pac_referencia,2))==2);
  assert(CONFIG(fl26_swiss_peru_etapa,lib_rota,0)==11);
  assert(CONFIG(fl26_swiss_peru_etapa,pac_rota,0)==12);
}

static void validar_mandos(uint32_t campeao,uint32_t vice)
{
  const brgrid_t* plano=brreg_grid(PE_PAC_DESTINO,16);
  assert(plano && plano->count==48);
  for (unsigned j=0;j<48;j++) {
    const brgrid_pair_t* jogo=plano->pairs+j;
    uint32_t id_a=lib_grade[5+3*j],id_b=lib_grade[6+3*j];
    if (id_a==PAL) id_a=campeao; else if (id_a==ADEJ) id_a=vice;
    if (id_b==PAL) id_b=campeao; else if (id_b==ADEJ) id_b=vice;
    assert(jogo->md+1==lib_grade[4+3*j]);
    assert(plano->ids[jogo->home]==id_a && plano->ids[jogo->away]==id_b);
  }
  const brreg_t* c=pe_group_config(PE_PAC_DESTINO,year_test);
  assert(c && c->ids[0][1]==vice && c->ids[0][2]==campeao);
}

int main(int argc,char** argv)
{
  assert(argc==3);
  year_test=atoi(argv[1]);
  int alternativa=atoi(argv[2]);
  assert(year_test==2026 || (year_test==2027 && alternativa));
  g_base=1;g_tramp_setcl=(void*)1;
  carregar(alternativa);
  inscritos(PE_PAC_LIGA,pac_campo,10);
  inscritos(PE_PAC_DESTINO,lib_campo,16);
  for (unsigned j=0;j<20;j++) {
    const uint32_t* jogo=pac_grupo[j];
    partida(PE_PAC_LIGA,0,jogo[1]<<14,jogo[2]<<14,j<19,jogo[3],jogo[4]);
  }
  const brreg_t* coord=pe_group_config(PE_PAC_LIGA,year_test);
  assert(coord);
  day_test=143;brreg_tick();assert(total==20);
  jogos[20][7]|=0x40;
  br_row_t tabela[BRREG_GROUPS][BRREG_GROUP_SIZE],geral[BRREG_GROUP_SIZE];
  assert(brreg_tables(coord,year_test,tabela,geral)==10);
  for (unsigned i=0;i<10;i++) assert((geral[i].club>>14)==pac_ordem[i] && geral[i].played==4);
  brreg_tick();
  assert(total==(alternativa?28:26));
  for (unsigned i=0;i<6;i++) placar(pac_quartas[i],0x34);
  if (alternativa) {
    const uint32_t quartas[][5]={{143,SDM,DV,0,2},{146,DV,SDM,4,1}};
    for (unsigned i=0;i<2;i++) placar(quartas[i],0x34);
  } else {
    for (unsigned i=21;i<=total;i++) {
      assert((*(uint32_t*)(jogos[i]+0x14)>>14)!=DV && (*(uint32_t*)(jogos[i]+0x18)>>14)!=DV);
    }
  }
  day_test=150;brreg_tick();
  assert(total==(alternativa?32:30));
  if (alternativa) {
    const uint32_t finais[][5]={{150,PAL,DV,0,2},{153,DV,PAL,3,0},{150,FCI,ADEJ,2,0},{153,ADEJ,FCI,0,3}};
    for (unsigned i=0;i<4;i++) placar(finais[i],0x35);
    uint32_t empate[4];
    assert(!fl26_swiss_peru_etapa_fechamento(year_test,PE_PAC_LIGA,empate,4));
    jogos[total][0x1f]=4;
    assert(fl26_swiss_peru_etapa_fechamento(year_test,PE_PAC_LIGA,empate,4)==2);
    assert(empate[0]==FCI && empate[1]==DV);
    jogos[total][0x1c]=1;jogos[total][0x1f]=1;
  } else {
    for (unsigned i=0;i<4;i++) placar(pac_finais[i],0x35);
  }
  day_test=154;brreg_tick();
  const uint32_t campeao=alternativa?DV:PAL,vice=alternativa?FCI:ADEJ;
  uint32_t vagas[4];assert(fl26_swiss_peru_etapa_fechamento(year_test,PE_PAC_LIGA,vagas,4)==2);
  assert(vagas[0]==campeao && vagas[1]==vice);
  assert(cupwin_of(PE_PAC_CHAVE) && (cupwin_of(PE_PAC_CHAVE)->club>>14)==campeao);
  if (alternativa) {
    unsigned char* partida=ko_match(((const uint16_t*)(ko_slot(round_test(PE_PAC_CHAVE,0x35),0)+2))[1]);
    unsigned char* outra=ko_match(((const uint16_t*)(ko_slot(round_test(PE_PAC_CHAVE,0x35),1)+2))[1]);
    partida[0x1c]=0;partida[0x1f]=1;outra[0x1c]=0;outra[0x1f]=2;
    assert(fl26_swiss_peru_etapa_fechamento(year_test,PE_PAC_LIGA,vagas,4)==2);
    assert(vagas[0]==vice && vagas[1]==campeao);
    partida[0x1c]=3;partida[0x1f]=0;outra[0x1c]=outra[0x1f]=1;
  }
  day_test=175;pe_local_tick(year_test,day_test);
  for (unsigned j=0;j<16;j++) {
    uint32_t esperado=j==4?campeao:j==3?vice:lib_campo[j];
    assert(rec_clubs(reg_test(PE_PAC_DESTINO))[j]>>14==esperado);
  }
  validar_mandos(campeao,vice);
  partida(PE_PAC_DESTINO,0,campeao<<14,vice<<14,1,2,0);
  unsigned total_before=total,lists_before=list_calls;
  carregar(alternativa);
  day_test=180;pe_local_tick(year_test,day_test);
  validar_mandos(campeao,vice);
  assert(list_calls==lists_before && total==total_before && jogos[total][0x1c]==2);
  printf("%d %s: 20 jogos, %s quartas e duas finais; La Libertad %u/%u, 48 mandos relidos.\n",
         year_test,alternativa?"Contrafactual":"Referência",alternativa?"quatro":"três",campeao,vice);
  return 0;
}


