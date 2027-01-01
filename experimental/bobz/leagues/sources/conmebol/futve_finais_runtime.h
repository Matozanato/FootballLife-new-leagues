#include "futve_finais_edicao.h"

#define VEN_ABSOLUTA 5348u
static const uint16_t ven_elite_rids[]={1252,2276,3300,4324,VEN_ABSOLUTA};
static uint16_t ven_elite_registrando;

static int ven_elite_ativo(void)
{
  unsigned char* r=get_rec(VEN_ABSOLUTA);
  return r && *(const uint32_t*)(r+0x80)==236;
}

static int ven_elite_reg(uint16_t r)
{
  for (unsigned i=0;i<sizeof ven_elite_rids/sizeof *ven_elite_rids;i++)
    if (ven_elite_rids[i]==r) return ven_elite_ativo();
  return 0;
}

static int ven_elite_ordem(uint16_t r,int ano,int turno,br_row_t* fila,unsigned n,unsigned corte,int ida_volta)
{
  ven_scores_t placares;
  return ven_table(r,ano,turno,fila,n,&placares) && ven_order(fila,n,corte,&placares,ida_volta);
}

static void ven_elite_cadastrar_grupos(uint16_t rid,const uint32_t* campo)
{
  ven_elite_registrando=rid;
  orc_list(rid,campo,8);
  start_stage(0,rid);
  struct {uint16_t *b,*e,*c;} lista={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&lista);
  run_flush();
  ven_elite_registrando=0;
}

static void ven_elite_grupos(unsigned turno,const br_row_t* fila,int ano,int abrir)
{
  uint16_t rid=ven_elite_rids[turno];
  uint32_t campo[8];
  uint32_t grade[4+3*24]={rid,8|BRGRID_RETURN,6,24};
  for (unsigned i=0;i<8;i++) campo[i]=fila[ven_elite_sorteio[turno][i]].club;
  for (unsigned i=0;i<24;i++) {
    const uint8_t* j=ven_elite_2026[turno][i];
    grade[4+3*i]=j[0];grade[5+3*i]=campo[j[1]]>>14;grade[6+3*i]=campo[j[2]]>>14;
  }
  if (fl26_swiss_brgrid(grade,sizeof grade/sizeof *grade)==24 && abrir && !br_reg_matches(rid,ano,NULL))
    ven_elite_cadastrar_grupos(rid,campo);
}

static int ven_elite_resultado(uint16_t rid,uint8_t kind,unsigned jogos,int voltas,int ano,uint32_t* vencedores,uint32_t* perdedores)
{
  brreg_t config={.cup=rid,.year=ano};
  brreg_phase_t fase={.count=jogos,.second=voltas};
  return brreg_kind_results(&config,kind,&fase,vencedores,perdedores);
}

static void ven_elite_mando(const br_row_t* fila,unsigned n,uint32_t* par,int volta)
{
  for (unsigned i=0;i<n;i++) {
    if (same_club(fila[i].club,par[0]) || same_club(fila[i].club,par[1])) {
      if (same_club(fila[i].club,par[volta?0:1])) {
        uint32_t c=par[0];par[0]=par[1];par[1]=c;
      }
      break;
    }
  }
}

static void ven_elite_agendar(uint16_t r,uint8_t kind,uint32_t* campo,unsigned n,int ano,int hoje,
                              int ida,int volta,int limite)
{
  uint32_t flags[2];
  if (!get_rec(r) || hoje<ida-3 || hoje>limite) return;
  br_new_edition(r,&kind,1,ano,"Liga FUTVE");
  if (!br_round_legs(r,kind,ano,n,flags) || br_all_legs(flags,n,volta!=0)) return;
  orc_list(r,campo,2*n);
  brreg_schedule(r,kind,campo,n,ano,hoje,ida,volta,limite,"Liga FUTVE");
}

static int ven_elite_finalistas(unsigned turno,int ano,const br_row_t* regular,uint32_t* campo)
{
  br_row_t grupos[8];
  uint16_t rid=ven_elite_rids[turno];
  ven_scores_t placar;
  if (!ven_table(rid,ano,0,grupos,8,&placar)) return 0;
  for (unsigned g=0;g<2;g++) {
    br_row_t rows[4];
    for (unsigned i=0;i<4;i++) {
      uint32_t c=regular[ven_elite_sorteio[turno][4*g+i]].club;
      unsigned j=0;
      while (j<8 && !same_club(c,grupos[j].club)) j++;
      if (j==8) return 0;
      rows[i]=grupos[j];
    }
    if (!ven_order(rows,4,1,&placar,1)) return 0;
    campo[g]=rows[0].club;
  }
  return 1;
}

static void ven_elite_turno(unsigned turno,int ano,int hoje)
{
  const uint16_t* cal=ven_elite_datas[turno];
  if (hoje<cal[0]-3 || hoje>cal[6]+3) return;
  br_row_t regular[14];
  if (!ven_elite_ordem(VEN_TOP,ano,1+turno,regular,14,8,0)) return;
  uint16_t rid=ven_elite_rids[turno+2];
  uint32_t campo[8];
  if (ano==2026) {
    if (get_rec(ven_elite_rids[turno])) ven_elite_grupos(turno,regular,ano,hoje<=cal[0]);
    if (hoje<cal[6]-3 || !ven_elite_finalistas(turno,ano,regular,campo)) return;
    ven_elite_mando(regular,8,campo,0);
    ven_elite_agendar(rid,54,campo,1,ano,hoje,cal[6],0,cal[6]+3);
    return;
  }
  /* shortcut: o anúncio de 2027 aprovou ida/volta e mandos; o diagrama
     por classificação e as janelas usam uma projeção enquanto falta o boletim. */
  const uint8_t chave[]={7,0,4,3,6,1,5,2};
  for (unsigned i=0;i<8;i++) campo[i]=regular[chave[i]].club;
  ven_elite_agendar(rid,50,campo,4,ano,hoje,cal[0],cal[1],cal[1]+3);
  if (hoje<cal[2]-3 || !ven_elite_resultado(rid,50,4,1,ano,campo,NULL)) return;
  for (unsigned i=0;i<4;i+=2) ven_elite_mando(regular,8,campo+i,1);
  ven_elite_agendar(rid,52,campo,2,ano,hoje,cal[2],cal[3],cal[3]+3);
  if (hoje<cal[5]-3 || !ven_elite_resultado(rid,52,2,1,ano,campo,NULL)) return;
  ven_elite_mando(regular,8,campo,1);
  ven_elite_agendar(rid,54,campo,1,ano,hoje,cal[5],cal[6],cal[6]+3);
}

static int ven_elite_campeoes(int ano,uint32_t* titulos,uint32_t* vices)
{
  for (unsigned i=0;i<2;i++)
    if (!ven_elite_resultado(ven_elite_rids[i+2],54,1,ano!=2026,ano,titulos+i,vices?vices+i:NULL)) return 0;
  return 1;
}

__declspec(dllexport) int fl26_swiss_ven_elite(int ano,uint32_t* ids,int n)
{
  uint32_t titulos[2],vices[2],vencedor=0,vice=0;
  if (n<6 || !ids || !ven_elite_ativo() || !ven_elite_campeoes(ano,titulos,vices)) return 0;
  if (same_club(titulos[0],titulos[1])) vencedor=titulos[0];
  else if (!ven_elite_resultado(VEN_ABSOLUTA,54,1,1,ano,&vencedor,&vice)) return 0;
  const uint32_t ordem[]={vencedor,vice,titulos[0],vices[0],titulos[1],vices[1]};
  for (unsigned i=0;i<6;i++) ids[i]=ordem[i]>>14;
  return 6;
}

static void ven_elite_tick(int ano,int hoje)
{
  if (ano<2026 || !ven_elite_ativo()) return;
  for (unsigned i=0;i<2;i++) ven_elite_turno(i,ano,hoje);
  const int ida=342,volta=349;
  if (hoje<ida-3 || hoje>volta+3) return;
  uint32_t titulos[2];
  if (!ven_elite_campeoes(ano,titulos,NULL) || same_club(titulos[0],titulos[1])) return;
  br_row_t anual[14];
  if (ano==2026 && (titulos[0]>>14)==73604 && (titulos[1]>>14)==71675) {
    uint32_t c=titulos[0];titulos[0]=titulos[1];titulos[1]=c;
  } else {
    /* shortcut: fora da final publicada de 2026, a ordem acumulada supre
       o tempo efetivo indisponível na simulação daquela edição. */
    if (!ven_elite_ordem(VEN_TOP,ano,3,anual,14,14,1)) return;
    ven_elite_mando(anual,14,titulos,1);
  }
  ven_elite_agendar(VEN_ABSOLUTA,54,titulos,1,ano,hoje,ida,volta,volta+3);
}
