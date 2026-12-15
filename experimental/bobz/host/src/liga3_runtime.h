#include "liga3_2026.h"

#define LIGA3_BASE 62976u
#define LIGA3_CHAVE 64000u
static uint16_t liga3_registrando;
static const uint16_t liga3_regs[]={62976,62977,62978,62979,62980,62981,62982,62983};

static int liga3_ativo(void)
{
  unsigned char* r=get_rec(liga3_regs[7]);
  return r && *(const uint32_t*)(r+0x80)==832;
}

static int liga3_proprio(uint16_t rid)
{
  return (rid==LIGA3_CHAVE || (rid>=LIGA3_BASE && rid<=liga3_regs[7])) && liga3_ativo();
}

static void liga3_listar(uint16_t rid,const uint32_t* campo,unsigned n)
{
  liga3_registrando=rid;
  if (rid<LIGA3_BASE+4 && pe_inf_publicado(orc_cal_year())) {
    unsigned char* r=get_rec(rid);
    if (r) {uint32_t* meta=(uint32_t*)(r+0x30c);*meta=(*meta & ~0x7fu)|n;}
  }
  orc_list(rid,campo,n);
  br_rodadas_nova_edicao(rid,orc_cal_year(),"liga3_runtime");
  start_stage(0,rid);
  struct {uint16_t *b,*e,*c;} args={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();
  liga3_registrando=0;
}

#include "peru_liga3_grade.h"

static int liga3_grade(unsigned g,const uint32_t* times)
{
  if (g<4 && pe_inf_publicado(orc_cal_year())) return pe_liga3_grade_oito(liga3_regs[g],times);
  unsigned n=g<4?liga3_larguras[g]:4,d=g<4?18:6,j=n*(n-1);
  uint32_t v[4+3*90]={liga3_regs[g],n|BRGRID_RETURN,d,j};
  const uint8_t (*modelo)[3]=g<4?liga3_grade_regional[g]:liga3_grade_final[g-4];
  if (n&1) v[1]|=BRGRID_TRAILING_BYE;
  for (unsigned i=0;i<j;i++) {
    v[4+3*i]=modelo[i][0];v[5+3*i]=times[modelo[i][1]]>>14;v[6+3*i]=times[modelo[i][2]]>>14;
  }
  return fl26_swiss_brgrid(v,4+3*j)==(int)j;
}

static int liga3_campo(unsigned g,uint32_t* times)
{
  const uint32_t* edicao=liga3_inscritos[g];
  unsigned n=liga3_larguras[g];
  unsigned char* r=get_rec(liga3_regs[g]);
  if (!r) return 0;
  const uint32_t* campo=rec_clubs(r);
  if (pe_inf_publicado(orc_cal_year())) return pe_liga3_campo_oito(g,r,times);
  if (rec_count(r)!=n) {
    for (unsigned i=0;i<n;i++) times[i]=canon_club(edicao[i]<<14);
    return 1;
  }

  uint32_t novos[10];unsigned qtd=0,k=0;
  for (unsigned i=0;i<n;i++) {
    if (!(campo[i]>>14) || has_club(campo,i,campo[i])) return 0;
    uint32_t id=campo[i]>>14;unsigned p=0;
    while(p<n && edicao[p]!=id) p++;
    if (p==n) novos[qtd++]=canon_club(campo[i]);
  }
  for (unsigned i=0;i<n;i++) {
    if (has_club(campo,n,edicao[i]<<14)) times[i]=canon_club(edicao[i]<<14);
    else if (k<qtd) times[i]=novos[k++];
    else return 0;
  }
  return 1;
}

static int liga3_tabela(unsigned g,int ano,const uint32_t* times,br_row_t* tabela,const br_row_t regionais[4][10])
{
  unsigned n=liga3_largura(g,ano);
  uint16_t rid=liga3_regs[g];
  int jogados=0,total=br_reg_matches(rid,ano,&jogados);

  int cancelado_a=0,cancelado_b=0;
  if (g==3 && ano==2026 && total==70) {
    cancelado_a=has_club(times,n,LIGA3_CANCELADO_A<<14);
    cancelado_b=has_club(times,n,LIGA3_CANCELADO_B<<14);
  }
  if (jogados!=total || total!=(int)(n*(n-1)-2*(cancelado_a&&cancelado_b))) return 0;
  for (unsigned i=0;i<n;i++) tabela[i]=(br_row_t){.club=times[i],.pos=(int)i};
  br_count(tabela,n,&rid,1,ano,0,NULL,0,1);
  for (unsigned i=0;i<n;i++) {
    unsigned cancelado=cancelado_a && cancelado_b &&
      (times[i]>>14==LIGA3_CANCELADO_A || times[i]>>14==LIGA3_CANCELADO_B);
    if (tabela[i].played!=(int)(2*(n-1)-2*cancelado)) return 0;
    if (g>=4) for (unsigned z=0;z<4;z++)for (unsigned p=0;p<2;p++)
      if (same_club(times[i],regionais[z][p].club)) tabela[i].pts+=2-p;
  }
  return pe2_ordem(tabela,n,&rid,1,ano);
}

static int liga3_resultado(int ano,uint8_t kind,unsigned n,uint32_t* vence,uint32_t* perde)
{
  brreg_t c={.cup=LIGA3_CHAVE,.year=ano};
  brreg_phase_t p={.count=n,.second=1};
  return brreg_kind_results(&c,kind,&p,vence,perde);
}

static uint32_t liga3_adversario(uint32_t c)
{
  unsigned id=c>>14;
  if (id<150500 || id>=150537) return 0;
  return liga3_principais[id-150500]<<14;
}

__declspec(dllexport) int fl26_swiss_liga3_movimentos(int ano,uint32_t* out,int cap)
{
  if (!out || cap<9 || !liga3_ativo()) return 0;
  uint32_t campeao;
  if (!liga3_resultado(ano,54,1,&campeao,NULL)) return 0;
  uint32_t principal=liga3_adversario(campeao);
  unsigned char* l2=get_rec(344);
  if (principal && (!l2 || has_club(rec_clubs(l2),rec_count(l2),principal))) return 0;
  uint32_t movimentos[9]={campeao>>14};
  for (unsigned g=0;g<4;g++) {
    br_row_t t[10];uint32_t clubes[10];
    if (!liga3_campo(g,clubes) || !liga3_tabela(g,ano,clubes,t,NULL)) return 0;
    unsigned n=liga3_largura(g,ano);
    movimentos[1+2*g]=t[n-1].club>>14;movimentos[2+2*g]=t[n-2].club>>14;
  }
  memcpy(out,movimentos,sizeof movimentos);
  return 9;
}

static int liga3_mandos(int ano,uint32_t* campo,unsigned n)
{
  br_row_t t[4];
  for (unsigned i=0;i<n;i++) t[i]=(br_row_t){.club=campo[i]};
  br_count(t,n,liga3_regs,8,ano,0,NULL,0,1);
  if (!pe2_ordem(t,n,liga3_regs,8,ano)) return 0;
  for (unsigned i=0;i<n;i+=2) {
    unsigned p=0;
    while (p<n && !same_club(t[p].club,campo[i]) && !same_club(t[p].club,campo[i+1])) p++;
    if (p==n) return 0;
    if (same_club(t[p].club,campo[i])) {
      uint32_t c=campo[i];campo[i]=campo[i+1];campo[i+1]=c;
    }
  }
  return 1;
}

static void liga3_agendar(int ano,int hoje,uint8_t kind,uint32_t* campo,unsigned n,
                          int ida,int volta,int ate,const uint16_t dias[][2])
{
  uint32_t flags[2];
  br_new_edition(LIGA3_CHAVE,&kind,1,ano,"Liga3 Perú");
  if (!br_round_legs(LIGA3_CHAVE,kind,ano,n,flags) || br_all_legs(flags,n,1)) return;
  orc_list(LIGA3_CHAVE,campo,2*n);
  brreg_schedule_dates(LIGA3_CHAVE,kind,campo,n,ano,hoje,ida,volta,ate,"Liga3 Perú",dias);
}

static void liga3_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<146 || !liga3_ativo()) return;
  uint32_t selecionados[37],regionais[4][10];
  unsigned inscritos=0;
  for (unsigned g=0;g<4;g++) {
    unsigned n=liga3_largura(g,ano);
    if (!liga3_campo(g,regionais[g]) || !liga3_grade(g,regionais[g])) return;
    for (unsigned i=0;i<n;i++) {
      if (has_club(selecionados,inscritos,regionais[g][i])) return;
      selecionados[inscritos++]=regionais[g][i];
    }
  }
  if (hoje<=150) for (unsigned g=0;g<4;g++)
    if (!br_reg_matches(liga3_regs[g],ano,NULL)) liga3_listar(liga3_regs[g],regionais[g],liga3_largura(g,ano));
  if (hoje<291) return;
  br_row_t t[4][10],f[4][4];
  for (unsigned g=0;g<4;g++) if (!liga3_tabela(g,ano,regionais[g],t[g],NULL)) return;
  uint32_t finais[4][4];
  for (unsigned i=0;i<4;i++) {
    uint32_t* c=finais[i];unsigned outro=i^1u;
    c[0]=t[i][0].club;c[1]=t[outro][1].club;c[2]=t[i][2].club;c[3]=t[outro][3].club;
    if (!liga3_grade(4+i,c)) return;
    if (hoje<=301 && !br_reg_matches(liga3_regs[4+i],ano,NULL)) liga3_listar(liga3_regs[4+i],c,4);
  }
  if (hoje<326) return;
  uint32_t jogos[8];
  if (hoje<=333) {
    for (unsigned i=0;i<4;i++) if (!liga3_tabela(4+i,ano,finais[i],f[i],t)) return;
    for (unsigned i=0;i<4;i++) {jogos[2*i]=f[i^1u][1].club;jogos[2*i+1]=f[i][0].club;}
    liga3_agendar(ano,hoje,51,jogos,4,328,332,336,liga3_datas_quartas);
  }
  if (hoje>=335 && hoje<=344 && liga3_resultado(ano,51,4,jogos,NULL) && liga3_mandos(ano,jogos,4))
    liga3_agendar(ano,hoje,52,jogos,2,339,346,349,NULL);
  if (hoje>=347 && hoje<=358 && liga3_resultado(ano,52,2,jogos,NULL) && liga3_mandos(ano,jogos,2))
    liga3_agendar(ano,hoje,54,jogos,1,352,359,363,NULL);
}
