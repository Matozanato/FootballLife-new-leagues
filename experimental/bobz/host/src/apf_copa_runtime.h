#include "apf_copa_edicao.h"

static const uint16_t apf_copa_regs[]={1565,2589,4637,5661,3613,541};
static uint16_t apf_tri_registrando;

static int apf_copa_banco_ativo(void)
{
  unsigned char* r=get_rec(5661);
  return r && *(const uint32_t*)(r+0x80)==439;
}

static int apf_copa_proprio(uint16_t rid)
{
  for (unsigned i=0;i<sizeof apf_copa_regs/sizeof *apf_copa_regs;i++)
    if (apf_copa_regs[i]==rid) return apf_copa_banco_ativo();
  return 0;
}

static int apf_copa_campo(uint16_t rid,unsigned n,uint32_t* dst)
{
  unsigned char* r=get_rec(rid);
  if (!r || rec_count(r)!=n) return 0;
  for (unsigned i=0;i<n;i++) {
    uint32_t c=rec_clubs(r)[i];
    if (!(c>>14) || (c>>14)==0x3ffffu || has_club(dst,i,c)) return 0;
    dst[i]=canon_club(c);
  }
  return 1;
}

static int apf_copa_participantes(int ano,uint32_t* campo)
{
  for (unsigned i=0;i<74;i++) campo[i]=canon_club(apf_copa_ids[i]<<14);
  if (ano==2026) return 1;
  if (!apf_copa_campo(342,16,campo+46) || !apf_copa_campo(225,12,campo+62)) return 0;
  unsigned char* mr=get_rec(343);unsigned nm=mr?rec_count(mr):0;
  uint32_t metro[21];
  if (nm<16 || nm>21 || !apf_copa_campo(343,nm,metro)) return 0;
  for (unsigned i=0;i<46;i++) {
    if (!has_club(campo+46,28,campo[i])) continue;
    unsigned j=0;
    while (j<nm && has_club(campo,74,metro[j])) j++;
    if (j==nm) {

      uint32_t c=0;
      for (unsigned k=46;k<74 && !c;k++) {
        uint32_t x=canon_club(apf_copa_ids[k]<<14);
        if ((x>>14) && !has_club(campo,74,x)) c=x;
      }
      if (!c) return 0;
      campo[i]=c;
      continue;
    }

    campo[i]=metro[j];
  }
  return 1;
}

static int pe2_ordem_em(br_row_t*,int,const uint16_t*,int,int,const unsigned char*,uint32_t);
#include "apf_copa_atos.h"

static int apf_copa_tri_ordem(const apf_copa_tri_t* tri,int ano,uint32_t* selecionados)
{
  uint32_t cl[3];
  int jogados=0;
  if (!apf_copa_campo(tri->rid,3,cl)) return 0;
  br_row_t t[3]={0};
  for (unsigned i=0;i<3;i++) t[i].club=cl[i];
  int atos=apf_copa_tri_atos(tri->rid,ano,today(),t);
  if (!atos) return 0;
  if (atos<0) {
    if (br_reg_matches(tri->rid,ano,&jogados)!=3 || jogados!=3) return 0;
    br_count(t,3,&tri->rid,1,ano,0,NULL,0,1);
    if (!pe2_ordem(t,3,&tri->rid,1,ano)) return 0;
  }
  for (unsigned i=0;i<2;i++) selecionados[i]=t[i].club;
  return 1;
}

static void apf_copa_tri_abertura(const apf_copa_tri_t* tri,int ano,const uint32_t* cl)
{
  uint16_t rid=tri->rid;
  uint32_t grade[]={rid,3|BRGRID_TRAILING_BYE,3,3,
                    1,cl[tri->pares[0]]>>14,cl[tri->pares[1]]>>14,
                    2,cl[tri->pares[2]]>>14,cl[tri->pares[3]]>>14,
                    3,cl[tri->pares[4]]>>14,cl[tri->pares[5]]>>14};
  if (fl26_swiss_brgrid(grade,sizeof grade/sizeof *grade)!=3) return;
  apf_tri_registrando=rid;
  orc_list(rid,cl,3);
  br_rodadas_nova_edicao(rid,orc_cal_year(),"apf_copa_runtime");
  start_stage(0,rid);
  struct {uint16_t *b,*e,*c;} lista={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&lista);
  run_flush();
  apf_tri_registrando=0;
}

static int apf_copa_resultado(const apf_copa_etapa_t* etapa,int ano,uint32_t* ganha,uint32_t* perde)
{
  brreg_t config={.cup=etapa->rid,.year=ano};
  brreg_phase_t forma={.count=etapa->duelos};
  return brreg_kind_results(&config,etapa->kind,&forma,ganha,perde);
}

static uint32_t apf_copa_vencedor(int ano)
{
  uint32_t vencedor=0;
  return apf_copa_resultado(apf_copa_etapas+9,ano,&vencedor,NULL)?vencedor:0;
}

static void apf_copa_tick(int ano,int dia)
{
  if (ano<2026 || dia<149 || dia>345 || !apf_copa_banco_ativo()) return;
  uint32_t campeao=apf_copa_vencedor(ano);
  if (campeao) {
    int data=abs_day();
    cupwin_t* salvo=cupwin_of(541);
    if (salvo && retained_recent(data,salvo->day,60) && same_club(campeao,salvo->club)) return;
    if (!salvo && g_ncupwin<CUPWIN_MAX) salvo=&g_cupwin[g_ncupwin++];
    if (salvo) {
      *salvo=(cupwin_t){.reg=541,.day=data,.club=campeao};
      state_store();
    }
    return;
  }
  uint32_t selecao[150]={0};
  if (!apf_copa_participantes(ano,selecao)) return;
  for (unsigned i=0;i<2;i++) {
    const apf_copa_tri_t* g=apf_copa_tris+i;
    if (dia>=g->primeira-3 && dia<=g->primeira && !br_reg_matches(g->rid,ano,NULL))
      apf_copa_tri_abertura(g,ano,selecao+40+3*i);
    if (dia>=193) apf_copa_tri_ordem(g,ano,selecao+94+2*i);
  }
  for (unsigned i=0;i<10;i++) {
    const apf_copa_etapa_t* e=apf_copa_etapas+i;
    uint32_t campo[32], presentes[2];
    if (dia<e->primeira-3) continue;
    if (e->ganhador && apf_copa_resultado(e,ano,selecao+e->ganhador,i==7?selecao+148:NULL)) continue;
    if (dia>e->limite) continue;
    unsigned j=0;
    for (;j<2u*e->duelos;j++) {
      campo[j]=selecao[e->pares[j]];
      if (!(campo[j]>>14) || has_club(campo,j,campo[j])) break;
    }
    if (j!=2u*e->duelos || !get_rec(e->rid)) continue;
    br_new_edition(e->rid,&e->kind,1,ano,"Copa Paraguay");
    if (!br_round_legs(e->rid,e->kind,ano,e->duelos,presentes) ||
        presentes[0]==(1u<<e->duelos)-1) continue;
    orc_list(e->rid,campo,j);
    brreg_schedule_dates(e->rid,e->kind,campo,e->duelos,ano,dia,e->primeira,0,e->limite,
                         "Copa Paraguay",e->datas);
  }
}
