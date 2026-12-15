#include "tradicion_dados.h"
#include "tradicion_estado.h"

#define TC_CID 844u
#define TC_CHAVE 64128u
#define TC_PREMIOS 65484u
static uint16_t tc_registrando;

static int tc_ativa(void)
{
  const unsigned char* r=get_rec(TC_CHAVE);
  return r && *(const uint32_t*)(r+0x80)==TC_CID;
}

static void tc_listar(uint16_t rid,const uint32_t* campo,unsigned n)
{
  tc_registrando=rid;
  orc_list(rid,campo,n);
  start_stage(0,rid);
  struct {uint16_t *b,*e,*c;} args={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();
  tc_registrando=0;
}

static int tc_grade(unsigned g,int janeiro,int ano,int abrir)
{
  unsigned ini=janeiro?tc_corte(g):0,fim=janeiro?tc_jogos[g]:tc_corte(g),n=0;
  uint16_t rid=TC_REG+g+(janeiro?4:0);
  uint32_t v[4+3*30]={rid,0,janeiro?1:9,fim-ini},campo[6];
  for (unsigned j=ini;j<fim;j++) {
    unsigned k=4+3*(j-ini);
    v[k]=janeiro?1:tc_rodadas[g][j];
    for (unsigned lado=0;lado<2;lado++) {
      uint32_t id=pe_inf_tradicion_time(janeiro?ano-1:ano,g,tc_mandos[g][j][lado]);
      v[k+1+lado]=id;
      uint32_t h=canon_club(id<<14);
      if (!has_club(campo,n,h)) campo[n++]=h;
    }
  }
  v[1]=n|(janeiro?0:BRGRID_RETURN)|(n%2?BRGRID_TRAILING_BYE:0);
  if (fl26_swiss_brgrid(v,4+3*(fim-ini))!=(int)(fim-ini)) return 0;
  if (abrir && !br_reg_matches(rid,ano,NULL)) tc_listar(rid,campo,n);
  return 1;
}

static int tc_ordem(const br_row_t* a,const br_row_t* b,int ponderar)
{
  int x=ponderar?b->played:1,y=ponderar?a->played:1;
  if (a->pts*x!=b->pts*y) return a->pts*x-b->pts*y;
  if (a->gd*x!=b->gd*y) return a->gd*x-b->gd*y;
  return a->gf*x-b->gf*y;
}

static void tc_ordenar(br_row_t* t,unsigned n,int ponderar)
{

  for (unsigned i=1;i<n;i++) for (unsigned j=i;j && (tc_ordem(t+j,t+j-1,ponderar)>0 || (!tc_ordem(t+j,t+j-1,ponderar) &&
       pe2_sorteio(t[j].club,0)<pe2_sorteio(t[j-1].club,0)));j--) {
    br_row_t tmp=t[j];t[j]=t[j-1];t[j-1]=tmp;
  }
}

static int tc_classificados(int ano,uint32_t* chave,uint32_t* retornos)
{
  br_row_t l[23];unsigned usados=0;
  for (unsigned g=0;g<4;g++) {
    unsigned n=tc_larguras[g];
    br_row_t t[6];
    if (!tc_tabela(g,ano,1,t)) return 0;
    for (unsigned i=0;i<n;i++) if (t[i].played!=2*(n-1)) return 0;
    tc_ordenar(t,n,0);
    chave[g*2+1]=t[0].club;
    chave[(g^1)*2]=t[1].club;
    memcpy(l+usados,t,n*sizeof *t);usados+=n;
  }
  tc_ordenar(l,23,1);
  retornos[0]=l[22].club;retornos[1]=l[21].club;
  return 1;
}

static int tc_resultados(int ano,unsigned fase,uint32_t* w,uint32_t* l)
{
  return chcup_edicao(TC_CHAVE,51+fase,ano+1,4u>>fase,1,w,l);
}

__declspec(dllexport) int fl26_swiss_tradicion_fecho(int ano,uint32_t* out,int cap)
{
  uint32_t v[5];
  if (!out || cap<4 || !tc_ativa()) return 0;
  if (fl26_swiss_kept_table(TC_PREMIOS,350,v,5)!=5 || v[0]!=(uint32_t)ano) return 0;
  memcpy(out,v+1,4*sizeof *out);
  return 4;
}

static void tc_tick(int ano,int dia)
{
  if (ano<2026 || !tc_ativa()) return;
  if (dia>=300) {
    for (unsigned g=0;g<4;g++) {
      if (!tc_grade(g,0,ano,dia<=304)) return;
      if (dia>=355) tc_arquivar(g,ano);
    }
    return;
  }
  if (ano==2026 || dia>75) return;
  for (unsigned g=0;g<4;g++) {
    uint32_t p[30];
    if (!tc_arquivo_ler(g,ano-1,p) && !tc_arquivar(g,ano-1)) return;
    if (!tc_grade(g,1,ano,dia<=4)) return;
  }
  uint32_t t[8],ret[2];
  if (dia<27 || !tc_classificados(ano-1,t,ret)) return;
  for (unsigned i=0;i<3;i++) {
    if (i && !tc_resultados(ano-1,i-1,t,NULL)) return;
    unsigned n=4u>>i;
    uint16_t d[4][2];
    for (unsigned j=0;j<n;j++){d[j][0]=tc_datas[i][0];d[j][1]=tc_datas[i][1];}
    chcup_agendar(TC_CHAVE,51+i,ano,dia,t,n,d,d[0][0],d[0][1]+3);
  }
  if (tc_resultados(ano-1,2,t,t+1)) {
    const uint32_t v[]={(uint32_t)ano-1,t[0]>>14,t[1]>>14,ret[0]>>14,ret[1]>>14};
    chsc_reter(TC_PREMIOS,v,5);
  }
}
