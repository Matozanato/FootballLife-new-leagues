#include "copa_chile_nacional_2026.h"

#define CHCUP_MAIN 68u
#define CHCUP_CID 56u
static const uint16_t chcup_grupos[]={1092,2116};
static const uint16_t chcup_quartas[]={3140,4164,5188,5188};
static uint16_t chcup_registrando;

static int chcup_ativo(void)
{
  const unsigned char* r=get_rec(chcup_grupos[1]);
  return r && *(const uint32_t*)(r+0x80)==CHCUP_CID;
}

static int chcup_proprio(uint16_t r)
{
  return (r==CHCUP_MAIN || (r>CHCUP_MAIN && r<=5188 && (r&1023)==CHCUP_MAIN)) && chcup_ativo();
}

static int chcup_abertura(uint32_t* campo)
{
  uint32_t origem[2][16];
  if (!apf_copa_campo(338,16,origem[0]) || !apf_copa_campo(67,16,origem[1])) return 0;
  for (unsigned i=0;i<16;i++) if (has_club(origem[0],16,origem[1][i])) return 0;
  for (unsigned i=0;i<32;i++) {
    uint32_t c=chcup_sementes[i]<<14;
    campo[i]=has_club(origem[i%4>=2],16,c)?canon_club(c):0;
  }

  for (unsigned i=0;i<32;i++) if (!campo[i]) {
    const uint32_t* lista=origem[i%4>=2];uint32_t melhor=0;
    for (unsigned j=0;j<16;j++) {
      int existe=0;
      for (unsigned k=0;k<32;k++) existe|=(campo[k]>>14)==(lista[j]>>14);
      if (!existe && (!melhor || lista[j]<melhor)) melhor=lista[j];
    }
    if (!melhor) return 0;
    campo[i]=melhor;
  }
  return 1;
}

static void chcup_listar(uint16_t reg,const uint32_t* times)
{
  chcup_registrando=reg;
  orc_list(reg,times,16);
  br_rodadas_nova_edicao(reg,orc_cal_year(),"copa_chile_nacional_runtime");
  start_stage(0,reg);
  struct {uint16_t *b,*e,*c;} args={&reg,&reg+1,&reg+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();
  chcup_registrando=0;
}

static int chcup_grade(unsigned g,const uint32_t* times)
{
  uint32_t a[4+3*48]={chcup_grupos[g],16|BRGRID_RETURN,6,48};
  for (unsigned i=0;i<48;i++) {
    const uint8_t* m=chcup_grade_2026[g][i];
    a[4+3*i]=m[0];a[5+3*i]=times[m[1]]>>14;a[6+3*i]=times[m[2]]>>14;
  }
  return fl26_swiss_brgrid(a,4+3*48)==48;
}

static int chcup_tabelas(int ano,uint32_t* vagas)
{
  uint32_t inscritos[32];
  if (!chcup_abertura(inscritos)) return 0;
  for (unsigned h=0;h<2;h++) {
    uint32_t campo[16];
    for (unsigned i=0;i<16;i++) campo[i]=inscritos[16*h+i]>>14;
    for (unsigned g=0;g<4;g++) {
      ch_row t[4];
      if (!ch_table(chcup_grupos[h],ano,campo+4*g,4,t,2)) return 0;
      for (unsigned j=0;j<2;j++) vagas[8*h+2*g+j]=canon_club(t[j].club<<14);
    }
  }
  return 1;
}

static int chcup_edicao(uint16_t reg,uint8_t k,int ano,unsigned n,int volta,uint32_t* ganha,uint32_t* perde)
{
  brreg_t conf={.cup=reg,.year=ano};brreg_phase_t forma={.count=n,.second=volta};
  return brreg_kind_results(&conf,k,&forma,ganha,perde);
}

static unsigned chcup_ordem(uint32_t c)
{
  for (unsigned i=0;i<32;i++) if (chcup_sementes[i]==c>>14) return chcup_ranking[i];
  return 65535u;
}

static void chcup_mando(uint32_t* t,int ano)
{
  unsigned a=chcup_ordem(t[0]),b=chcup_ordem(t[1]);
  unsigned sorteio=(((t[0]>>14)*41u+(t[1]>>14)*17u+(unsigned)ano)*2654435761u)>>31;
  if (a<b || (a==b && sorteio)) {uint32_t temp=t[0];t[0]=t[1];t[1]=temp;}
}

static int chcup_dito(uint16_t reg,uint8_t k,int ano,unsigned motivo)
{
  static uint32_t vistos[512];static unsigned prox;
  uint32_t chave=(uint32_t)reg<<16|(uint32_t)k<<8|((uint32_t)ano&63u)<<2|motivo;
  for (unsigned i=0;i<512;i++) if (vistos[i]==chave) return 1;
  vistos[prox++%512]=chave;
  return 0;
}

#define CHJ_MAX 256
static struct { uint16_t reg; uint8_t kind, volta; uint16_t ano, ini, fim; } g_chj[CHJ_MAX];
static unsigned g_nchj;
static void chcup_janela_grava(uint16_t reg,uint8_t k,int ano,const uint16_t d[][2],unsigned n)
{
  unsigned ini=365,fim=0;
  for (unsigned i=0;i<n;i++) {
    if (d[i][0]<ini) ini=d[i][0];
    unsigned u=d[i][1]?d[i][1]:d[i][0];
    if (u>fim) fim=u;
  }
  if (ini>=365 || fim>=365) return;
  for (unsigned i=0;i<CHJ_MAX && i<g_nchj;i++)
    if (g_chj[i].reg==reg && g_chj[i].kind==k && g_chj[i].ano==(uint16_t)ano) return;
  unsigned s=g_nchj++%CHJ_MAX;
  g_chj[s].reg=reg;g_chj[s].kind=k;g_chj[s].ano=(uint16_t)ano;g_chj[s].ini=(uint16_t)ini;g_chj[s].fim=(uint16_t)fim;
  g_chj[s].volta=d[0][1]!=0;
}

static int chcup_janela(uint16_t reg,uint8_t k,int ano,int nominal,int* latest,int* volta)
{
  for (unsigned i=0;i<CHJ_MAX && i<g_nchj;i++)
    if (g_chj[i].reg==reg && g_chj[i].kind==k && g_chj[i].ano==(uint16_t)ano) {
      int fim=g_chj[i].fim<nominal?nominal:g_chj[i].fim;
      if (*latest>fim) *latest=fim;
      *volta=g_chj[i].volta;
      return 1;
    }
  return 0;
}
static void chcup_agendar(uint16_t reg,uint8_t k,int ano,int hoje,uint32_t* t,unsigned n,
                         const uint16_t d[][2],int abre,int limite)
{
  if (hoje<abre-3) return;
#ifdef CHJ_MAX
  if (hoje<=limite) chcup_janela_grava(reg,k,ano,d,n);
#endif
  uint32_t flags[2];
  if (hoje>limite) {
    if (chcup_dito(reg,k,ano,0)) return;
    if (!br_round_legs(reg,k,ano,n,flags) || !br_all_legs(flags,n,d[0][1]!=0))
      logf("fl26swiss: reg %u kind %u %d -- janela da fase (dias %d..%d) passou sem as %u chave(s) agendadas "
           "(ida %x, volta %x): fase nao aberta (E3)",reg,k,ano,abre-3,limite,n,flags[0],flags[1]);
    return;
  }
  for (unsigned i=0;i<2*n;i++) if (!(t[i]>>14) || has_club(t,i,t[i])) {
    if (!chcup_dito(reg,k,ano,1))
      logf("fl26swiss: reg %u kind %u %d dia %d -- campo da fase com clube %s na posicao %u de %u: nao agendada (E3)",
           reg,k,ano,hoje,t[i]>>14?"repetido":"vazio",i,2*n);
    return;
  }

  br_temporada_anterior_sai(reg,ano,"chcup_agendar (CAL-DESC-09)");
  br_new_edition(reg,&k,1,ano,"Copa Chile");
  if (!br_round_legs(reg,k,ano,n,flags)) {
    if (!chcup_dito(reg,k,ano,2))
      logf("fl26swiss: reg %u kind %u %d dia %d -- rodada com chave fora de 0..%u ou repetida: nao agendada (E3)",
           reg,k,ano,hoje,n-1);
    return;
  }
  if (br_all_legs(flags,n,d[0][1]!=0)) return;
  orc_list(reg,t,2*n);
  brreg_schedule_dates(reg,k,t,n,ano,hoje,d[0][0],d[0][1],limite,"Copa Chile",d);
}

static uint32_t chcup_campeao(int ano)
{
  uint32_t campeao=0;
  return chcup_edicao(CHCUP_MAIN,54,ano,1,0,&campeao,NULL)?campeao:0;
}

__declspec(dllexport) int fl26_swiss_chcup_fechamento(int ano,uint32_t* out,int cap)
{
  if (!out || cap<2 || !chcup_ativo()) return 0;
  if (orc_cal_year()==ano+1 && fl26_swiss_kept_table(CHCUP_MAIN,90,out,cap)==2) return 2;
  uint32_t c,v;
  if (!chcup_edicao(CHCUP_MAIN,54,ano,1,0,&c,&v)) return 0;
  out[0]=c>>14;out[1]=v>>14;return 2;
}

static int chcup_vaga(unsigned slot,int ano,uint32_t* ganha)
{
  unsigned char* rnd=ko_round(CHCUP_MAIN,50);
  for (int i=0;i<ko_slots(rnd) && i<16;i++) {
    const uint32_t* tie=ko_slot(rnd,i);
    if (((tie[3]>>22)&0x1f)!=slot) continue;
    const uint16_t* ids=(const uint16_t*)(tie+2);
    const unsigned char *a=ko_slot_match(rnd,i,0),*b=ko_slot_match(rnd,i,1);
    if (!a || !b || *(const uint16_t*)(a+4)!=CHCUP_MAIN || *(const uint16_t*)(b+4)!=CHCUP_MAIN ||
        *(const uint16_t*)(a+8)!=ano || *(const uint16_t*)(b+8)!=ano) return 0;
    return brreg_score_winner(tie,ganha);
  }
  return 0;
}

static void chcup_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<27 || !chcup_ativo()) return;
  if (hoje<=29) {
    uint32_t campo[32];
    if (!chcup_abertura(campo)) return;
    for (unsigned i=0;i<2;i++) if (!br_reg_matches(chcup_grupos[i],ano,NULL) && chcup_grade(i,campo+16*i))
      chcup_listar(chcup_grupos[i],campo+16*i);
  }
  if (hoje<261) return;
  if (hoje<=282) {
    uint32_t vagas[16],jogos[16];
    if (chcup_tabelas(ano,vagas)) {
      for (unsigned i=0;i<16;i++) jogos[i]=vagas[chcup_oitavas[i]];
      chcup_agendar(CHCUP_MAIN,50,ano,hoje,jogos,8,chcup_datas_oitavas,264,285);
    }
  }
  uint32_t classificados[4]={0};
  for (unsigned i=0;i<3;i++) {
    static const int dias[]={307,279,271},limites[]={332,313,312};
    unsigned n=i==2?2:1;
    const uint16_t* d=chcup_datas_quartas[i];
    if (chcup_edicao(chcup_quartas[i],51,ano,n,1,classificados+i,NULL)) continue;
    if (hoje<dias[i]-3 || hoje>limites[i]) continue;
    uint32_t t[4];unsigned j=0;
    for (;j<2*n;j++) if (!chcup_vaga(2*i+j,ano,t+j)) break;
    if (j!=2*n) continue;
    for (unsigned j=0;j<n;j++) chcup_mando(t+2*j,ano);
    chcup_agendar(chcup_quartas[i],51,ano,hoje,t,n,(const uint16_t (*)[2])d,dias[i],limites[i]);
  }
  if (hoje>=332 && hoje<=346) {
    chcup_mando(classificados,ano);chcup_mando(classificados+2,ano);
    chcup_agendar(CHCUP_MAIN,52,ano,hoje,classificados,2,chcup_datas_semis,335,346);
  }
  uint32_t final[2];
  if (hoje>=343 && hoje<=355 && chcup_edicao(CHCUP_MAIN,52,ano,2,1,final,NULL))
    chcup_agendar(CHCUP_MAIN,54,ano,hoje,final,1,chcup_datas_final,346,355);
  uint32_t c,v;
  if (!chcup_edicao(CHCUP_MAIN,54,ano,1,0,&c,&v)) return;
  int data=abs_day();final_t* f=final_of(CHCUP_MAIN);
  if (f && f->n==2 && retained_recent(data,f->day,50)) return;
  if (!f) f=final_new(CHCUP_MAIN);
  if (f) {
    *f=(final_t){.reg=CHCUP_MAIN,.n=2,.day=data,.club={c>>14,v>>14}};
    caliente_registrar(CHCUP_MAIN,data,c);
    state_store();
  }
}
