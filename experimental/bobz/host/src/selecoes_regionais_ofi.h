#define SRO_CID 878
#define SRO_RID 64093
#define SRO_REFERENCIA 2026
#define SRO_ABERTURA 2027
#define SRO_TIMES 35
#define SRO_GRUPOS 9
#define SRO_FASES 13

typedef struct { uint16_t rid; uint8_t n,jogos,rodadas; uint32_t ids[5]; uint16_t dias_2027[6]; } sro_grupo;
typedef struct { uint16_t rid; uint32_t casa,fora; uint16_t base,dia; } sro_ajuste;
typedef struct { uint32_t casa,fora; uint16_t ida,volta,ida_2027,volta_2027; } sro_duelo;
typedef struct { uint8_t kind,n,final,so_pontos; sro_duelo duelos[4]; } sro_fase;
#include "selecoes_regionais_ofi_dados.h"

static int sro_ativo;
static uint16_t sro_registrando;

static int sro_regra(int ano)
{
  for (int a=ano>SRO_ABERTURA?SRO_ABERTURA:ano;a>=SRO_REFERENCIA;a--) if (sro_ativo & (1<<(a-SRO_REFERENCIA))) return a;
  return 0;
}

static int sro_em_edicao(int ano)
{
  return sro_regra(ano)!=0;
}

static unsigned sro_largura(uint16_t reg)
{
  if (!sro_em_edicao(orc_cal_year())) return 0;
  for (unsigned i=0;i<SRO_GRUPOS;i++) if (reg==sro_grupos[i].rid) return sro_grupos[i].n;
  return 0;
}

static int sro_proprio(uint16_t reg)
{
  return sro_largura(reg) || (reg==SRO_RID && sro_em_edicao(orc_cal_year()));
}

static unsigned sro_dia_rodada(uint16_t reg,int ano,unsigned rodada,unsigned padrao)
{
  if (sro_regra(ano)==SRO_ABERTURA)
    for (unsigned i=0;i<SRO_GRUPOS;i++)
      if (reg==sro_grupos[i].rid && rodada<sro_grupos[i].rodadas) return sro_grupos[i].dias_2027[rodada];
  return padrao;
}

static unsigned sro_dia_partida(uint16_t reg,int ano,uint32_t casa,uint32_t fora,unsigned dia)
{
  if (sro_regra(ano)==SRO_ABERTURA)
    for (unsigned i=0;i<sizeof sro_ajustes_2027/sizeof *sro_ajustes_2027;i++) {
      const sro_ajuste* a=sro_ajustes_2027+i;
      if (a->rid==reg && a->casa==casa && a->fora==fora && a->base==dia) return a->dia;
    }
  return dia;
}

static int sro_paginas(uint16_t* reg,uint8_t* tipo,uint8_t* ordem,int max)
{
  int n=0,ano=orc_cal_year();
  if (!sro_em_edicao(ano)) return 0;
  for (unsigned i=0;i<SRO_FASES && n<max;i++) {
    uint8_t k=sro_fases[i].kind;
    unsigned char* rodada=ko_round(SRO_RID,k);
    if (!ko_slots(rodada)) continue;
    const unsigned char* m=ko_slot_match(rodada,0,0);
    if (!m || *(const uint16_t*)(m+4)!=SRO_RID || *(const uint16_t*)(m+8)!=ano) continue;
    reg[n]=SRO_RID; tipo[n]=k; ordem[n++]=(uint8_t)i;
  }
  return n;
}

__declspec(dllexport) int fl26_swiss_sr_ofi(const uint32_t* v,int n)
{
  if (!v || n<1 || n>2) return 0;
  int mascara=0;
  for (int i=0;i<n;i++) {
    if (v[i]<SRO_REFERENCIA || v[i]>SRO_ABERTURA || (i && v[i-1]>=v[i])) return 0;
    mascara|=1<<(v[i]-SRO_REFERENCIA);
  }
  sro_ativo=mascara;
  return n;
}

static int sro_quadro(const sro_grupo* g,br_row_t* out,int ano,unsigned origem)
{
  int jogados;
  if (br_reg_matches(g->rid,ano,&jogados)!=g->jogos || jogados!=g->jogos) return 0;
  for (unsigned j=0;j<g->n;j++) out[j]=(br_row_t){.club=canon_club(g->ids[j]<<14),.pos=(int)origem};
  br_count(out,g->n,&g->rid,1,ano,0,NULL,0,1);
  for (unsigned j=0;j<g->n;j++) if (out[j].played!=2*g->jogos/g->n) return 0;
  ofib_ordenar(out,g->n,ano);
  return 1;
}

static int sro_pontos(int saldo) { return saldo>0?3:saldo==0; }

static int sro_equilibrio(const sro_fase* f,int ida_c,int ida_f,int volta_c,int volta_f)
{
  int ida=ida_c-ida_f,volta=volta_f-volta_c;
  return sro_pontos(ida)+sro_pontos(volta)==sro_pontos(-ida)+sro_pontos(-volta) &&
         (f->so_pontos || ida+volta==0);
}

static int sro_resultado(const sro_fase* f,const unsigned char* a,const unsigned char* b,
                         uint32_t* ganha,br_row_t* perde)
{
  int ida=a[0x1c]-a[0x1f],volta=b[0x1f]-b[0x1c];
  int p=sro_pontos(ida)+sro_pontos(volta),q=sro_pontos(-ida)+sro_pontos(-volta);
  int dif=p-q;
  if (!dif && !f->so_pontos) dif=ida+volta;
  if (!dif && f->final) dif=b[0x20]-b[0x1d];
  if (!dif) dif=b[0x21]-b[0x1e];
  if (!dif) return 0;
  uint32_t clube[2]={*(const uint32_t*)(a+0x14),*(const uint32_t*)(a+0x18)};
  *ganha=canon_club(clube[dif<0]);
  if (perde) *perde=(br_row_t){.club=canon_club(clube[dif>0]),.played=2,
                 .pts=dif>0?q:p,.gd=dif>0?-(ida+volta):ida+volta,
                 .gf=dif>0?a[0x1f]+b[0x1c]:a[0x1c]+b[0x1f]};
  return 1;
}

static int sro_mata(unsigned fase,const uint32_t* pares,int ano,int hoje,uint32_t* ganha,br_row_t* perde)
{
  const sro_fase* f=sro_fases+fase;
  if (!get_rec(SRO_RID)) return 0;
  uint32_t mandos[8];
  uint16_t dias[4][2];
  unsigned primeiro=365;
  for (unsigned i=0;i<f->n;i++) {
    uint32_t a=pares[2*i],b=pares[2*i+1];
    const sro_duelo* d=f->duelos+i;
    if (!sr_mesma_federacao(a>>14,SRO_CID) || !sr_mesma_federacao(b>>14,SRO_CID) ||
        same_club(a,b) || has_club(pares,2*i,a) || has_club(pares,2*i,b)) return 0;
    for (unsigned j=0;j<f->n;j++) {
      const sro_duelo* ref=f->duelos+j;
      if ((a>>14==ref->casa && b>>14==ref->fora) || (a>>14==ref->fora && b>>14==ref->casa)) {
        d=ref;
        break;
      }
    }
    int inverter=a>>14==d->fora && b>>14==d->casa;
    mandos[2*i]=inverter?b:a;
    mandos[2*i+1]=inverter?a:b;
    dias[i][0]=sro_regra(ano)==SRO_ABERTURA?d->ida_2027:d->ida;
    dias[i][1]=sro_regra(ano)==SRO_ABERTURA?d->volta_2027:d->volta;
    if (dias[i][0]<primeiro) primeiro=dias[i][0];
  }
  if (hoje+3<(int)primeiro) return 0;
  uint8_t k=f->kind;
  br_new_edition(SRO_RID,&k,1,ano,"Copa Nacional de Selecciones");
  uint32_t pernas[2];
  if (!br_round_legs(SRO_RID,k,ano,f->n,pernas)) return 0;
  if (!br_all_legs(pernas,f->n,1)) {
    unsigned atraso=hoje>(int)primeiro?(unsigned)hoje-primeiro:0;
    for (unsigned i=0;i<f->n;i++) {
      if (!(pernas[0]&(1u<<i))) dias[i][0]=(uint16_t)(dias[i][0]+atraso);
      if (!(pernas[1]&(1u<<i))) dias[i][1]=(uint16_t)(dias[i][1]+atraso);
      if (dias[i][1]>=365) return 0;
    }
    orc_list(SRO_RID,mandos,2*f->n);
    br_make_kind_dates(SRO_RID,k,mandos,2*f->n,dias[0][0],dias[0][1],dias,"Copa Nacional de Selecciones");
    return 0;
  }
  unsigned char* round=ko_round(SRO_RID,k);
  if (ko_slots(round)!=f->n) return 0;
  for (unsigned i=0;i<f->n;i++) {
    const uint32_t* slot=ko_slot(round,i);
    const uint16_t* ids=(const uint16_t*)(slot+2);
    unsigned t=(slot[3]>>22)&31;
    const unsigned char *a=ko_slot_match(round,i,0),*b=ko_slot_match(round,i,1);
    if (!a || !b || t>=f->n || !(a[7]&0x40) || !(b[7]&0x40) ||
        !same_club(*(const uint32_t*)(a+0x14),mandos[2*t]) ||
        !same_club(*(const uint32_t*)(a+0x18),mandos[2*t+1]) ||
        !same_club(*(const uint32_t*)(b+0x14),mandos[2*t+1]) ||
        !same_club(*(const uint32_t*)(b+0x18),mandos[2*t]) ||
        !sro_resultado(f,a,b,ganha+t,perde?perde+t:NULL)) return 0;
  }
  return 1;
}

static int sro_este_pares(const br_row_t* ordem,unsigned i,unsigned usados,uint32_t* campo)
{
  if (i==4) return 1;
  for (unsigned j=8;j-->4;) if (!(usados&(1u<<j)) && ordem[i].pos!=ordem[j].pos) {
    campo[2*i]=ordem[i].club;
    campo[2*i+1]=ordem[j].club;
    if (sro_este_pares(ordem,i+1,usados|(1u<<j),campo)) return 1;
  }
  return 0;
}

static int sro_norte(int ano,int hoje,uint32_t* vagas)
{
  br_row_t g[5];
  if (!sro_quadro(sro_grupos+3,g,ano,0)) return 0;
  uint32_t semis[]={g[0].club,g[3].club,g[1].club,g[2].club},final[2];
  br_row_t vice;
  if (!sro_mata(0,semis,ano,hoje,final,NULL) || !sro_mata(1,final,ano,hoje,vagas,&vice)) return 0;
  vagas[1]=vice.club;
  return 1;
}

static int sro_litoral(int ano,int hoje,uint32_t* vagas)
{
  br_row_t a[5],b[5],vice;
  if (!sro_quadro(sro_grupos+4,a,ano,0) || !sro_quadro(sro_grupos+5,b,ano,1)) return 0;
  uint32_t semis[]={a[0].club,b[1].club,b[0].club,a[1].club},final[2];
  if (!sro_mata(2,semis,ano,hoje,final,NULL) || !sro_mata(3,final,ano,hoje,vagas,&vice)) return 0;
  vagas[1]=vice.club;
  return 1;
}

static int sro_sur(int ano,int hoje,uint32_t* vagas)
{
  br_row_t g[3][5],lider[3],perde[3];
  for (unsigned i=0;i<3;i++) {
    if (!sro_quadro(sro_grupos+i,g[i],ano,i)) return 0;
    lider[i]=g[i][0];
    lider[i].pts*=12/lider[i].played;
  }
  uint32_t segunda[]={g[0][0].club,g[1][1].club,g[1][0].club,g[2][1].club,g[2][0].club,g[0][1].club};
  uint32_t ganha[3],final[2];
  if (!sro_mata(4,segunda,ano,hoje,ganha,perde)) return 0;
  ofib_ordenar(perde,3,ano);
  ofib_ordenar(lider,3,ano);
  uint32_t semis[]={ganha[lider[0].pos],perde[0].club,ganha[lider[1].pos],ganha[lider[2].pos]};
  if (!sro_mata(5,semis,ano,hoje,final,NULL) || !sro_mata(6,final,ano,hoje,vagas,perde)) return 0;
  vagas[1]=perde[0].club;
  return 1;
}

static int sro_este(int ano,int hoje,uint32_t* vagas)
{
  br_row_t merito[8],g[5],vice;
  unsigned n=0;
  for (unsigned i=0;i<3;i++) {
    if (!sro_quadro(sro_grupos+6+i,g,ano,i)) return 0;
    for (unsigned j=0;j<(i==2?2u:3u);j++) {
      merito[n]=g[j];
      merito[n++].pts*=i==2?3:2;
    }
  }
  ofib_ordenar(merito,n,ano);
  uint32_t segunda[8],ganha[4],final[2];
  if (!sro_este_pares(merito,0,0,segunda) || !sro_mata(7,segunda,ano,hoje,ganha,NULL)) return 0;
  uint32_t semis[]={ganha[0],ganha[3],ganha[1],ganha[2]};
  if (!sro_mata(8,semis,ano,hoje,final,NULL) || !sro_mata(9,final,ano,hoje,vagas,&vice)) return 0;
  vagas[1]=vice.club;
  return 1;
}

static int sro_nacional(int ano,int hoje,uint32_t* resultado)
{
  uint32_t n[2],l[2],s[2],e[2],avanca[4],final[2];
  int norte=sro_norte(ano,hoje,n),litoral=sro_litoral(ano,hoje,l);
  int sur=sro_sur(ano,hoje,s),este=sro_este(ano,hoje,e);
  if (!norte || !litoral || !sur || !este) return 0;
  uint32_t quartas[]={n[0],e[1],l[0],n[1],s[0],l[1],e[0],s[1]};
  br_row_t vice;
  if (!sro_mata(10,quartas,ano,hoje,avanca,NULL) || !sro_mata(11,avanca,ano,hoje,final,NULL) ||
      !sro_mata(12,final,ano,hoje,resultado,&vice)) return 0;
  resultado[1]=vice.club;
  return 1;
}

static void sro_tick(void* bloco,int ano,int hoje)
{
  int ab=sro_regra(ano)==SRO_ABERTURA;
  int inicio=ab?SRO_INICIO_2027:SRO_INICIO;
  int corte=ab?SRO_CORTE_2027:SRO_INICIO;
  int abre=ab?corte:inicio-3;
  if (!sro_em_edicao(ano) || hoje<abre || hoje>364) return;
  uint32_t times[SRO_TIMES],resultado[2];

  final_t* guardada=final_of((uint16_t)(SR_ESTADO+sro_ids[0]-190200));
  uint64_t lista[SR_LISTA];
  int sem_lista=!guardada || !sr_recuperar(ano,guardada->club,guardada->n,lista);
  if (!sr_convocacoes(bloco,sro_ids,SRO_TIMES,ano,hoje<=corte || (sem_lista && hoje<=inicio),times)) return;
  for (unsigned i=0;i<SRO_GRUPOS;i++) {
    const sro_grupo* g=sro_grupos+i;
    if (!br_reg_matches(g->rid,ano,NULL) && hoje<=inicio) {
      uint32_t campo[5];
      for (unsigned j=0;j<g->n;j++) campo[j]=times[g->ids[j]-190200];
      sro_registrando=g->rid;
      br_temporada_anterior_sai(g->rid,ano,"selecoes_regionais_ofi");
      br_totais_clube_zera(g->rid,ano,"selecoes_regionais_ofi");
      orc_list(g->rid,campo,g->n);
      br_rodadas_nova_edicao(g->rid,orc_cal_year(),"selecoes_regionais_ofi");
      start_stage(0,g->rid);
      uint16_t r=g->rid;
      struct {uint16_t *b,*e,*c;} lista={&r,&r+1,&r+1};
      ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&lista);
      run_flush();
      sro_registrando=0;
    }
  }
  sro_nacional(ano,hoje,resultado);
}
