static struct {
  int ano;
  uint32_t ids[2];
} tarija_ascenso[8];
static unsigned tarija_ascenso_n;
static uint16_t tarija_registrando;

#define TARIJA_RESTAURAR 64302u
#define TARIJA_RESTAURAR_IDADE 366000
enum { TARIJA_TX_ANO, TARIJA_TX_VERSAO, TARIJA_TX_A, TARIJA_TX_B=TARIJA_TX_A+16,
       TARIJA_TX_N=TARIJA_TX_B+12 };
_Static_assert(TARIJA_TX_N<=FINAL_MAX,"A recuperação precisa caber no estado existente");

__declspec(dllexport) int fl26_swiss_tarija_ascenso(const uint32_t* v,int n)
{
  if (!v || n!=3 || v[0]<2027 || v[0]>2999 || !v[1] || v[1]>=0x3ffffu ||
      !v[2] || v[2]>=0x3ffffu || v[1]==v[2] || v[1]==TARIJA_FILIAL || v[2]==TARIJA_FILIAL ||
      v[1]==TARIJA_PRINCIPAL || v[2]==TARIJA_PRINCIPAL) return 0;
  for (unsigned i=0;i<tarija_ascenso_n;i++) if (tarija_ascenso[i].ano==(int)v[0])
    return tarija_ascenso[i].ids[0]==v[1] && tarija_ascenso[i].ids[1]==v[2] ? n : 0;
  if (tarija_ascenso_n==sizeof tarija_ascenso/sizeof *tarija_ascenso) return 0;
  unsigned pos=tarija_ascenso_n++;
  tarija_ascenso[pos].ano=v[0];
  memcpy(tarija_ascenso[pos].ids,v+1,sizeof tarija_ascenso[pos].ids);
  return n;
}

static const uint32_t* tarija_ato(int ano)
{
  for (unsigned i=0;i<tarija_ascenso_n;i++) if (tarija_ascenso[i].ano==ano) return tarija_ascenso[i].ids;
  return NULL;
}

static int tarija_montar(uint16_t rid,unsigned cid,const uint32_t* ids,unsigned n,
                         uint32_t* novos,uint32_t* antigos)
{
  unsigned char* rec=get_rec(rid);
  if (!rec || *(uint32_t*)(rec+0x80)!=cid || (antigos && rec_count(rec)!=n)) return 0;
  for (unsigned i=0;i<n;i++) {
    novos[i]=br_registered_team(ids[i]);
    if (!ids[i] || novos[i]>>14!=ids[i]) return 0;
    for (unsigned j=0;j<i;j++) if (same_club(novos[i],novos[j])) return 0;
    if (antigos) {
      antigos[i]=rec_clubs(rec)[i];
      if (!(antigos[i]>>14)) return 0;
      for (unsigned j=0;j<i;j++) if (same_club(antigos[i],antigos[j])) return 0;
    }
  }
  return 1;
}

static int tarija_mesmo_campo(uint16_t rid,const uint32_t* novos,unsigned n)
{
  unsigned char* rec=get_rec(rid);
  if (!rec || rec_count(rec)!=n) return 0;
  for (unsigned i=0;i<n;i++) {
    uint32_t id=novos[i]>>14;
    unsigned j=0;
    while (j<n && (rec_clubs(rec)[j]>>14)!=id) j++;
    if (!id || j==n) return 0;
  }
  return 1;
}

static int tarija_tx_ler(uint32_t estado[TARIJA_TX_N])
{
  return fl26_swiss_kept_table(TARIJA_RESTAURAR,TARIJA_RESTAURAR_IDADE,estado,TARIJA_TX_N)==TARIJA_TX_N;
}

static int tarija_tx_gravar(const uint32_t estado[TARIJA_TX_N])
{
  uint32_t lido[TARIJA_TX_N];
  chsc_reter(TARIJA_RESTAURAR,estado,TARIJA_TX_N);
  return tarija_tx_ler(lido) && !memcmp(lido,estado,sizeof lido);
}

static int tarija_recuperar(int ano)
{
  uint32_t estado[TARIJA_TX_N];
  if (!tarija_tx_ler(estado) || !(estado[TARIJA_TX_VERSAO]&1u)) return 1;
  uint32_t a[16],b[12];
  if (estado[TARIJA_TX_ANO]!=(uint32_t)ano ||
      br_reg_matches(TARIJA_A,ano,NULL) || br_reg_matches(TARIJA_B,ano,NULL) ||
      !tarija_montar(TARIJA_A,104,estado+TARIJA_TX_A,16,a,NULL) ||
      !tarija_montar(TARIJA_B,105,estado+TARIJA_TX_B,12,b,NULL)) return 0;
  if (!tarija_mesmo_campo(TARIJA_A,a,16)) orc_list(TARIJA_A,a,16);
  if (!tarija_mesmo_campo(TARIJA_B,b,12)) orc_list(TARIJA_B,b,12);
  int restaurou_a=tarija_mesmo_campo(TARIJA_A,a,16);
  int restaurou_b=tarija_mesmo_campo(TARIJA_B,b,12);
  if (!restaurou_a || !restaurou_b) {
    logf("fl26swiss: Tarija %u -- restauracao pendente A=%d B=%d",
         estado[TARIJA_TX_ANO],restaurou_a,restaurou_b);
    return 0;
  }
  estado[TARIJA_TX_VERSAO]++;
  return tarija_tx_gravar(estado);
}

static int tarija_atualizar_local(int ano,const uint32_t* ato)
{
  uint32_t ids_a[16],ids_b[12],simon[8],a[16],b[12],old_a[16],old_b[12];
  if (!tarija_campos(ano,ato,ids_a,ids_b,simon) ||
      !tarija_montar(TARIJA_A,104,ids_a,16,a,old_a) ||
      !tarija_montar(TARIJA_B,105,ids_b,12,b,old_b)) return 0;
  int mesma_a=tarija_mesmo_campo(TARIJA_A,a,16),mesma_b=tarija_mesmo_campo(TARIJA_B,b,12);
  if (mesma_a && mesma_b) return 1;
  if (br_reg_matches(TARIJA_A,ano,NULL) || br_reg_matches(TARIJA_B,ano,NULL)) return 0;
  uint32_t estado[TARIJA_TX_N]={0};
  tarija_tx_ler(estado);
  if (estado[TARIJA_TX_VERSAO]&1u) return 0;
  estado[TARIJA_TX_ANO]=ano;
  estado[TARIJA_TX_VERSAO]++;

  for (unsigned i=0;i<16;i++) estado[TARIJA_TX_A+i]=old_a[i]>>14;
  for (unsigned i=0;i<12;i++) estado[TARIJA_TX_B+i]=old_b[i]>>14;
  if (!tarija_tx_gravar(estado)) return 0;
  if (!mesma_a) orc_list(TARIJA_A,a,16);
  if (tarija_mesmo_campo(TARIJA_A,a,16)) {
    if (!mesma_b) orc_list(TARIJA_B,b,12);
    if (tarija_mesmo_campo(TARIJA_A,a,16) && tarija_mesmo_campo(TARIJA_B,b,12)) {
      estado[TARIJA_TX_VERSAO]++;
      return tarija_tx_gravar(estado);
    }
  }
  tarija_recuperar(ano);
  return 0;
}

static void tarija_abrir(uint16_t rid,int ano,int dia,unsigned rodada)
{
  unsigned inicio=pe_local_data_liga(rid,rodada);
  if (!inicio || dia<(int)inicio-3 || dia>(int)inicio || br_reg_matches(rid,ano,NULL)) return;
  tarija_registrando=rid;
  br_rodadas_nova_edicao(rid,orc_cal_year(),"tarija_carreira");
  start_stage(0,rid);
  struct {uint16_t *b,*e,*c;} lista={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&lista);
  run_flush();
  tarija_registrando=0;
}

static int tarija_memoria(int ano,uint32_t estado[TARIJA_ITENS])
{
  return fl26_swiss_kept_table(TARIJA_FECHO,400,estado,TARIJA_ITENS)==TARIJA_ITENS &&
         estado[TARIJA_ANO]==(uint32_t)(ano-1);
}

#include "simon_santa_cruz.h"

static int simon_noutra(uint32_t c,const uint32_t* vagas,unsigned nv)
{
  for (unsigned j=0;j<nv;j++) if (vagas[j]==c) return 1;

  unsigned char* pro=get_rec(223);
  if (pro && has_club(rec_clubs(pro),rec_count(pro),c<<14)) return 1;
  for (uint16_t outro=429;outro<=1453;outro+=1024) {
    unsigned char* r=get_rec(outro);
    if (r && has_club(rec_clubs(r),rec_count(r),c<<14)) return 1;
  }
  return 0;
}

static int simon_tem(const uint32_t* ids,unsigned n,uint32_t c)
{
  for (unsigned i=0;i<n;i++) if (ids[i]==c) return 1;
  return 0;
}

static int simon_base_salva(const uint32_t plano[23],uint32_t base[23])
{
  unsigned char* rec=get_rec(2477);
  if (!rec || rec_count(rec)!=23) return 0;
  uint32_t viva[23];
  for (unsigned i=0;i<23;i++) viva[i]=rec_clubs(rec)[i]>>14;
  for (unsigned i=0;i<23;i++) {
    if (simon_tem(viva,23,plano[i])) base[i]=plano[i];
    else if (viva[i] && viva[i]<0x3ffffu && !simon_tem(plano,23,viva[i])) base[i]=viva[i];
    else return 0;
  }
  return 1;
}

static int simon_tem_casa(uint32_t c)
{
  const uint16_t casas[]={TARIJA_A,TARIJA_B,64445,223};
  for (unsigned i=0;i<4;i++) {
    unsigned char* r=get_rec(casas[i]);
    if (r && has_club(rec_clubs(r),rec_count(r),c<<14)) return 1;
  }
  return 0;
}

static void simon_manter_sem_casa(uint32_t ids[23],const uint32_t base[23],const unsigned pos[8],const uint32_t vagas[8])
{
  for (unsigned p=0;p<8;p++) {
    uint32_t x=base[pos[p]];
    if (simon_tem(ids,23,x) || simon_tem_casa(x)) continue;
    for (int k=7;k>=0;k--) {
      unsigned q=0;
      while (q<8 && ids[pos[q]]!=vagas[k]) q++;
      if (q==8) continue;
      ids[pos[q]]=ids[pos[p]];ids[pos[p]]=x;
      break;
    }
  }
}

static void tarija_simon(int ano,int dia)
{

  static int visto[8];
#define simon_recusa(ano,m,porque) do { if (visto[m]!=(ano)) { visto[m]=(ano);     logf("fl26swiss: Simon Bolivar 2477 %d -- sem edicao: %s (CAL-1012-01)",(ano),(porque)); } } while (0)
  const uint16_t rid=2477;
  unsigned inicio=pe_local_data_liga(rid,6);
  if (!inicio || dia<(int)inicio-3) return;
  uint32_t estado[TARIJA_ITENS];
  int com_tarija=tarija_memoria(ano,estado),com_santa=ano==simon_santa_ano;
  if (!com_tarija && !com_santa) { simon_recusa(ano,0,"sem estado de Tarija nem campo de Santa Cruz"); return; }
  brgrid_t* plano=NULL;
  for (int i=0;i<brgrid_count;i++)
    if (brgrid[i].reg==rid && brgrid[i].clubs==23 && brgrid[i].count==66) plano=brgrid+i;
  if (!plano) { simon_recusa(ano,1,"sem a grade 2477 (23 clubes, 66 jogos)"); return; }
  const unsigned pos[]={0,1,4,5,6,12,13,7};
  const uint32_t referencia[]={140549,141015,140953,140919,141175,141367,140094,140156};
  const unsigned santa_pos[]={14,16,15,17,18,19,21,20};
  const uint32_t santa_ref[]={140834,140339,141040,141359,141097,140281,141007,140569};
  uint32_t ids[23],campo[23],antes[23],base[23],vagas[8];
  if (!simon_base_salva(plano->ids,base)) memcpy(base,plano->ids,sizeof base);
  memcpy(ids,base,sizeof ids);
  if (com_tarija) {

    const uint32_t ref[2]={141175,140953};
    unsigned nv=0,k=0;
    for (unsigned r=0;r<8;r++) {
      uint32_t c=r<6?0:ref[r-6];
      if (!c || simon_noutra(c,vagas,nv)) {
        c=0;
        while (k<14 && !c) { uint32_t x=estado[TARIJA_CAMPO_A+k++]; if (!simon_noutra(x,vagas,nv)) c=x; }
        if (!c) { simon_recusa(ano,2,"vaga de Tarija sem clube livre na Primera A"); return; }
      }
      vagas[nv++]=c;
    }
    if (!simon_repor_oito(ids,pos,referencia,vagas)) { simon_recusa(ano,3,"vagas de Tarija nao cabem na grade"); return; }
  }
  if (com_santa && !simon_repor_oito(ids,santa_pos,santa_ref,simon_santa_campo)) { simon_recusa(ano,3,"vagas de Santa Cruz nao cabem na grade"); return; }
  if (com_tarija) simon_manter_sem_casa(ids,base,pos,vagas);
  if (com_santa) simon_manter_sem_casa(ids,base,santa_pos,simon_santa_campo);
  if (!simon_repor_promovidos(ids,plano->ids,rid) || (com_santa && !simon_sem_pro(ids))) {
    simon_recusa(ano,4,"campo recusado (clube da Profesional sem substituto)");
    return;
  }
  if (!tarija_montar(rid,SIMON_CID,ids,23,campo,antes)) { simon_recusa(ano,5,"campo sem inscricao montavel (tarija_montar)"); return; }
  for (uint16_t outro=429;outro<=1453;outro+=1024) {
    unsigned char* rec=get_rec(outro);
    if (!rec || *(uint32_t*)(rec+0x80)!=SIMON_CID || rec_count(rec)!=23) { simon_recusa(ano,6,"lista 429/1453 ausente ou fora do formato"); return; }
    for (unsigned j=0;j<23;j++) if (has_club(rec_clubs(rec),23,campo[j])) { simon_recusa(ano,6,"clube do campo ja na lista 429/1453"); return; }
  }
  int mesma=tarija_mesmo_campo(rid,campo,23);
  if (!mesma) {
    if (dia>(int)inicio || br_reg_matches(rid,ano,NULL)) { simon_recusa(ano,7,"campo diferente e a edicao ja comecou ou passou do dia"); return; }
    orc_list(rid,campo,23);
    if (!tarija_mesmo_campo(rid,campo,23)) { orc_list(rid,antes,23); simon_recusa(ano,7,"a lista nao aceitou o campo"); return; }
  }
  memcpy(plano->ids,ids,sizeof ids);

  static const unsigned potosi_pos[]={8,11,10,9,22,2,3};
  for (int i=0;i<brreg_count;i++) {
    brreg_t* c=brreg+i;
    if (c->league!=rid || c->ngroups!=6 || c->group_sizes[0]!=4 || c->group_sizes[1]!=3 ||
        c->group_sizes[4]!=4 || c->group_sizes[5]!=4) continue;
    for (unsigned k=0;k<8;k++) {
      c->ids[4+k/4][k%4]=ids[pos[k]];
      c->ids[2+k/4][k%4]=ids[santa_pos[k]];
    }
    for (unsigned k=0;k<7;k++) c->ids[k/4][k%4]=ids[potosi_pos[k]];
  }
  tarija_abrir(rid,ano,dia,6);
#undef simon_recusa
}

static void tarija_tick(int ano,int dia)
{
  unsigned char* a=get_rec(TARIJA_A),*b=get_rec(TARIJA_B);
  if (!a || !b || *(uint32_t*)(a+0x80)!=104 || *(uint32_t*)(b+0x80)!=105) return;
  if (!tarija_recuperar(ano)) return;
  if (dia>=270) tarija_fechar(ano);
  tarija_simon(ano,dia);
  const uint32_t* ato=tarija_ato(ano);
  unsigned inicio_b=pe_local_data_liga(TARIJA_B,22);
  if (!ato || !inicio_b || dia>(int)inicio_b || !tarija_atualizar_local(ano,ato)) return;
  tarija_abrir(TARIJA_A,ano,dia,30);
  tarija_abrir(TARIJA_B,ano,dia,22);
}

static int tarija_tomada(uint16_t rid,int ano)
{
  if (rid!=TARIJA_A && rid!=TARIJA_B && rid!=2477) return 0;
  if (rid==tarija_registrando) return 0;
  unsigned char* a=get_rec(TARIJA_A),*b=get_rec(TARIJA_B);
  if (!a || !b || *(uint32_t*)(a+0x80)!=104 || *(uint32_t*)(b+0x80)!=105) return 0;
  uint32_t estado[TARIJA_TX_N];
  if (tarija_tx_ler(estado) && (estado[TARIJA_TX_VERSAO]&1u)) return 1;
  if (rid!=2477 && !tarija_ato(ano)) return 0;
  uint32_t anterior[TARIJA_ITENS];
  return (tarija_memoria(ano,anterior) || (rid==2477 && ano==simon_santa_ano));
}
