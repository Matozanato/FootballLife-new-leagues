#include "copa_peru_potes.h"
enum { PE_DISTRITAL=1, PE_PROVINCIAL, PE_DEPARTAMENTAL };
enum { PE_BAGUA_DISTRITO=63240, PE_BAGUA_LIGUILLA=63241, PE_BAGUA_PROV=63055 };
enum { PE_CUMBA_LIGA=63237, PE_CUMBA_CHAVE=64261, PE_CUMBA_PROV=63236 };
enum { PE_TABELA=1, PE_FINAL, PE_TACNA, PE_AYACUCHO, PE_LIGA_FINAL };
#ifdef PE_GRUPOS_FINAIS
enum { PE_GRUPOS=6, PE_ULTIMO_MODO=PE_GRUPOS };
#else
enum { PE_ULTIMO_MODO=PE_LIGA_FINAL };
#endif
typedef struct {
  uint16_t ano, origem, resultado, jogos, destino, abertura;
  uint8_t etapa, modo, largura, slot, callao, segundo_slot, terceiro_slot;
#ifdef PE_GRUPOS_FINAIS
  uint16_t grupo_ref[4];
#endif
  uint8_t vagas_tabela;
} pe_local_t;
static pe_local_t pe_locais[512];
static unsigned pe_local_n;
#ifdef PE_AREQUIPA_PROVINCIAL
static int pe_areq_rid(unsigned,int);
static int pe_areq_em_curso(unsigned,int);
#endif
#ifdef PE_GRUPOS_SEQUENCIAIS
static int pe_group_rid(uint16_t,int);
static int pe_group_em_curso(uint16_t,int);
static unsigned pe_group_prazo(uint16_t,int);
#endif
#define PE_LOCAL_NACIONAL 65475u
#define PE_BAGUA_GRANDE_LIGUILLA 63239u
#define PE_BAGUA_GRANDE_FINAL 64263u
#ifdef BRREG_FINAL_WILDCARD
#define PE_MIN_QUADRANGULAR 6
#else
#define PE_MIN_QUADRANGULAR 8
#endif
static void chsc_reter(uint16_t,const uint32_t*,unsigned);
#ifdef BRREG_FINAL_FEED
static unsigned pe_local_data_liga(uint16_t,unsigned);
#endif
static int pe_local_liga_final(unsigned modo)
{
  return modo==PE_LIGA_FINAL
#ifdef PE_GRUPOS_FINAIS
      || modo==PE_GRUPOS
#endif
      ;
}

static unsigned pe_local_vagas(const pe_local_t* p)
{
  if (p->origem==PE_CUMBA_LIGA) return 1;
  if (p->vagas_tabela) return p->vagas_tabela;
  return p->terceiro_slot?3:p->etapa==PE_DISTRITAL && p->largura<=5?1:2;
}

__declspec(dllexport) int fl26_swiss_peru_etapa(const uint32_t* v,int n)
{
  if (!v || n<11 || v[0]<2026 || v[0]>2999 || v[1]<1 || v[1]>3 ||
      v[2]<PE_TABELA || v[2]>PE_ULTIMO_MODO || !v[3] || v[3]>65534 || !v[4] || v[4]>65534 ||
      !v[5] || v[5]>552 || v[6]<2 || v[6]>32 || !v[7] || v[7]>65534 ||
      v[7]==v[3] || v[9]>1 || (v[9] && v[1]!=PE_DISTRITAL) || v[10]<1 || v[10]>=251) return 0;
  unsigned cumba=v[3]==PE_CUMBA_LIGA;
  if (cumba && (n!=11 || v[1]!=PE_DISTRITAL || v[2]!=PE_FINAL || v[4]!=PE_CUMBA_CHAVE ||
                v[5]!=1 || v[6]!=7 || v[7]!=PE_CUMBA_PROV || v[8]!=9 || v[9])) return 0;
  unsigned bagua=v[3]==PE_BAGUA_DISTRITO;
  if (bagua && (n!=16 || v[1]!=PE_DISTRITAL || v[2]!=6 || v[4]!=PE_BAGUA_LIGUILLA ||
                v[5]!=6 || v[6]!=9 || v[7]!=PE_BAGUA_PROV || v[8]!=3 || v[9] ||
                v[11]!=257 || v[12]!=258 || v[13]!=1 || v[14]!=2 || v[15]!=1)) return 0;
  unsigned tabela_distrital=v[1]==PE_DISTRITAL && v[2]==PE_TABELA && v[6]>=4 &&
      v[3]>=FL27_EXT_EXTRA && v[3]<FL27_EXT_EXTRA+16 &&
      v[7]>=FL27_EXT_EXTRA && v[7]<FL27_EXT_EXTRA+16;
  unsigned tripla=tabela_distrital && n==13 && v[6]>=6;
#ifdef PE_HUANUCO_PROVINCIAL
  tripla|=n==13 && v[1]==PE_PROVINCIAL && v[2]==PE_LIGA_FINAL &&
         v[3]==63082 && v[4]==63083 && v[7]==63041;
#endif
  unsigned final_bagua=v[3]==PE_BAGUA_GRANDE_LIGUILLA;
  if (final_bagua && (n!=12 || v[1]!=PE_DISTRITAL || v[2]!=PE_FINAL || v[4]!=PE_BAGUA_GRANDE_FINAL ||
                      v[5]!=1 || v[6]!=4 || v[7]!=63236 || v[8]!=5 || v[9] || v[11]!=6)) return 0;
  unsigned vagas=final_bagua?2:tripla?3:(cumba || (v[1]==PE_DISTRITAL && v[6]<=5 && !(tabela_distrital && n==12)))?1:2;
  unsigned nacional=v[7]==PE_LOCAL_NACIONAL;
  unsigned liga_final=pe_local_liga_final(v[2]);
  unsigned grupos=0,slots_explicitos=0,final_distrital=0;
#ifdef PE_FINAIS_DISTRITAIS
  final_distrital=final_bagua || (v[1]==PE_DISTRITAL && v[2]==PE_FINAL && v[6]>=6);
#endif
#ifdef PE_VAGAS_LOCAIS
  slots_explicitos=n==12 && ((v[1]==PE_PROVINCIAL && v[2]==PE_FINAL) || final_distrital ||
                            (v[1]==PE_DISTRITAL && v[2]==PE_TABELA && vagas==2)
#ifdef PE_AREQUIPA_PROVINCIAL
                            || (v[1]==PE_PROVINCIAL && v[2]==PE_TABELA && v[3]==63080 && v[7]==63029)
#endif
                            );
#endif
#ifdef PE_GRUPOS_FINAIS
  grupos=v[2]==PE_GRUPOS;
  if (grupos && v[1]==PE_DISTRITAL) final_distrital=slots_explicitos=1;
  if (grupos && (n!=15+final_distrital || (v[5]!=6 && v[5]!=12) || v[6]<(v[3]==FL27_EXT_EXTRA?6u:8u))) return 0;
  for (int i=11;grupos && i<15;i++) {
    unsigned ref=v[i];
#ifdef BRREG_OPTIONAL_GROUP
    if (ref&0x8000u) { ref^=0x8000u; if ((ref&255u)!=1) return 0; }
#endif
    if (!ref || ref>=BRREG_GROUPS*256 || !(ref&255) || (ref&255)>BRREG_GROUP_SIZE) return 0;
    for (int j=11;j<i;j++) if (ref==(v[j]&0x7fffu)) return 0;
  }
#endif
  if (!grupos && !slots_explicitos && !tripla && n!=11) return 0;
  unsigned segundo_slot=slots_explicitos||tripla?v[grupos?15:11]:v[8]+1;
  unsigned terceiro_slot=tripla?v[12]:0;
#ifndef BRREG_FINAL_FEED
  if (liga_final) return 0;
#endif
  if ((v[1]==PE_DEPARTAMENTAL)!=nacional ||
      v[8]>=(nacional?50u:32u) || (nacional?!pe_local_potes[v[8]]:
        (vagas>=2 && (segundo_slot>=32u || segundo_slot==v[8]))) ||
      (tripla && (!terceiro_slot || terceiro_slot>=32u || terceiro_slot==v[8] || terceiro_slot==segundo_slot)) ||
      (v[1]==PE_DISTRITAL && ((v[2]!=PE_TABELA && !final_distrital) || v[6]>20)) ||
      (v[2]!=PE_TABELA && (v[4]==v[3] || (!liga_final && v[5]!=1))) ||
      (v[2]==PE_TABELA && v[4]!=v[3]) ||
      (liga_final && ((!nacional && !final_distrital && !tripla) || !((v[5]==3 && v[6]==6) ||
                                    ((v[5]==6 || v[5]==12) && v[6]>=PE_MIN_QUADRANGULAR && (!(v[6]&1) || bagua))) ||
                      !fl27_new_league(v[3]) || !fl27_new_league(v[4]))) ||
      ((v[2]==PE_TACNA || v[2]==PE_AYACUCHO) && (!nacional || v[8]!=(v[2]==PE_TACNA?48u:36u))) ||
      (nacional && (v[8]==48 || v[8]==36) && v[2]!=(v[8]==48?PE_TACNA:PE_AYACUCHO))) return 0;
  for (unsigned i=0;i<pe_local_n;i++) {
    const pe_local_t* p=pe_locais+i;
    if (p->ano!=v[0]) continue;
    if (p->origem==v[3]) {
#ifdef PE_GRUPOS_FINAIS
      for (int j=11;grupos && j<15;j++) if (p->grupo_ref[j-11]!=v[j]) return 0;
#endif
      return p->etapa==v[1] && p->modo==v[2] && p->resultado==v[4] &&
                                 p->jogos==v[5] && p->largura==v[6] && p->destino==v[7] &&
                                 p->slot==v[8] && p->segundo_slot==segundo_slot &&
                                 p->terceiro_slot==terceiro_slot &&
                                 pe_local_vagas(p)==vagas && p->callao==v[9] && p->abertura==v[10]?n:0;
    }
    if ((p->destino==v[3] && p->etapa+1+p->callao!=v[1]) ||
        (p->origem==v[7] && v[1]+1+v[9]!=p->etapa) ||
        (p->destino==v[3] && p->abertura>=v[10]) ||
        (p->origem==v[7] && p->abertura<=v[10])) return 0;
    if (p->destino!=v[7]) continue;
    unsigned atual[]={p->slot,p->segundo_slot,p->terceiro_slot};
    unsigned novo[]={v[8],segundo_slot,terceiro_slot};
    for (unsigned a=0;a<(nacional?1:pe_local_vagas(p));a++)
      for (unsigned b=0;b<(nacional?1:vagas);b++) if (atual[a]==novo[b]) return 0;
  }
  if (pe_local_n==sizeof pe_locais/sizeof *pe_locais) return 0;
  pe_local_t *p=pe_locais+pe_local_n++;
  *p=(pe_local_t){v[0],v[3],v[4],v[5],v[7],v[10],v[1],v[2],v[6],v[8],v[9],segundo_slot,terceiro_slot};
  if ((tabela_distrital && n>11) || final_bagua) p->vagas_tabela=(uint8_t)vagas;
#ifdef PE_GRUPOS_FINAIS
  for (int j=11;grupos && j<15;j++) p->grupo_ref[j-11]=v[j];
#endif
  return n;
}

static int pe_ano_regra(int ano)
{
  int r=0;
  for (unsigned i=0;i<pe_local_n;i++) if (pe_locais[i].ano<=ano && pe_locais[i].ano>r) r=pe_locais[i].ano;
  return r?r:ano;
}

static unsigned pe_local_largura_final(const pe_local_t* p)
{
  return p->jogos==3?3u:4u;
}

static int pe_local_classificados_final(const pe_local_t* p,int ano,uint32_t campo[4])
{
  for (int i=0;i<brreg_count;i++) {
    const brreg_t* c=brreg+i;
#ifdef PE_GRUPOS_FINAIS
    if (p->modo==PE_GRUPOS) {
      if (c->league!=p->origem || c->first_year!=pe_ano_regra(ano)) continue;
      int desempate=0;
#ifdef BRREG_OPTIONAL_GROUP
      desempate=c->cup==p->origem+1024 && c->active==BRREG_STATE && c->nphases==1 &&
                (c->phases[0].flags & BRREG_OPTIONAL_GROUP);
#endif
      if (!desempate && (c->cup!=p->origem || c->active!=BRREG_TABLE)) continue;
      if (p->origem==PE_BAGUA_DISTRITO && (c->games!=16 || c->ngroups!=2 ||
          c->group_sizes[0]!=4 || c->group_sizes[1]!=5)) return 0;
      int jogados;
      if (br_reg_matches(p->origem,ano,&jogados)!=c->games || jogados!=c->games) return 0;
      br_row_t tabela[BRREG_GROUPS][BRREG_GROUP_SIZE],geral[BRREG_GROUP_SIZE];
      if (brreg_tables(c,ano,tabela,geral)!=p->largura) return 0;
      for (unsigned j=0;j<4;j++) {
        unsigned ref=p->grupo_ref[j];
        if (ref&0x8000u) {
          ref^=0x8000u;
          if (!desempate || c->phases[0].ref[0][0]!=ref || !brreg_valid_ref(c,0,ref)) return 0;
          const br_row_t* g=tabela[ref>>8];
          if (g[0].pts==g[1].pts) {
            if (!brreg_results(c,0,&campo[j],NULL)) return 0;
            if (!same_club(campo[j],g[0].club) && !same_club(campo[j],g[1].club)) return 0;
            continue;
          }
        }
        if (!brreg_valid_ref(c,0,ref)) return 0;
        campo[j]=tabela[ref>>8][(ref&255)-1].club;
      }
      return 1;
    }
#endif
    if (c->league!=p->origem || c->cup!=p->origem+1024 || c->first_year!=pe_ano_regra(ano) ||
        (c->active!=BRREG_DIRECT && !(p->terceiro_slot && c->active==BRREG_STATE)) || !c->nphases) continue;
    unsigned f=c->nphases-1;
#ifdef BRREG_FINAL_WILDCARD
    unsigned flags=c->phases[f].flags;
    if (flags & BRREG_FINAL_WILDCARD) {
      uint32_t perdedores[BRREG_TIES];
      unsigned slot=(flags & BRREG_FINAL_SLOT)>>20;
      if (p->largura!=6 || pe_local_largura_final(p)!=4 ||
          !brreg_results(c,f,campo,perdedores)) return 0;
      uint32_t repescado=brreg_seed(BRREG_BEST_LOSER|1,c,NULL,NULL,NULL,NULL,perdedores);
      if (!repescado) return 0;
      memmove(campo+slot+1,campo+slot,(3-slot)*sizeof *campo);
      campo[slot]=repescado;
      return 1;
    }
#endif
    if (c->phases[f].count==pe_local_largura_final(p))
      return brreg_results(c,f,campo,NULL);
  }
  return 0;
}

static int pe_local_classifica(const pe_local_t* p,int ano,uint32_t* sobe,uint32_t* cai)
{
  unsigned char* r=get_rec(p->origem);
  if (!r || rec_count(r)!=p->largura) return 0;
  if (p->origem==PE_BAGUA_DISTRITO) cai=NULL;
  if (p->modo!=PE_TABELA && !pe_local_liga_final(p->modo)) {
    uint8_t kind=p->modo==PE_TACNA?54:p->modo==PE_AYACUCHO?53:50;
    brreg_t c={.cup=p->resultado,.year=ano};
    brreg_phase_t f={.count=1};
    uint32_t a,b;
    int ok=0;
    if (p->modo==PE_FINAL) {
      for (int i=0;i<brreg_count;i++) {
        if (brreg[i].league!=p->origem || brreg[i].cup!=p->resultado ||
            brreg[i].first_year!=pe_ano_regra(ano) || !brreg[i].nphases) continue;
        c=brreg[i];c.year=ano;
        if (p->origem==PE_CUMBA_LIGA) {
          int jogados;
          uint32_t semis[2];
          if (c.active!=BRREG_STATE || c.games!=21 || c.nphases!=2 || c.phases[0].count!=2 ||
              c.phases[0].second || c.phases[1].count!=1 || c.phases[1].second ||
              br_reg_matches(c.league,ano,&jogados)!=c.games || jogados!=c.games ||
              !brreg_results(&c,0,semis,NULL)) return 0;
          ok=brreg_results(&c,1,&a,&b);
          if (ok && !((same_club(a,semis[0]) && same_club(b,semis[1])) ||
                      (same_club(a,semis[1]) && same_club(b,semis[0])))) return 0;
        } else if (p->origem==PE_PAC_LIGA) {
          uint32_t vagas[2];
          ok=pe_pac_vagas(&c,vagas);
          if (ok) {a=vagas[0];b=vagas[1];}
        } else ok=brreg_results(&c,c.nphases-1,&a,&b);
        break;
      }
    } else ok=brreg_kind_results(&c,kind,&f,&a,&b);
    if (!ok || !a || !b || same_club(a,b)) return 0;
    int inscritos=0;
    for (unsigned i=0;i<p->largura;i++)
      inscritos+=same_club(rec_clubs(r)[i],a) || same_club(rec_clubs(r)[i],b);
    if (inscritos!=2) return 0;
    if (p->origem==PE_CUMBA_LIGA) {
      sobe[0]=a>>14;sobe[1]=0;
      return 1;
    }
#ifdef PE_FINAIS_DISTRITAIS
    if (cai && p->etapa==PE_DISTRITAL && p->modo==PE_FINAL && p->origem!=PE_BAGUA_GRANDE_LIGUILLA) {
      int jogados;
      if (br_reg_matches(p->origem,ano,&jogados)!=c.games || jogados!=c.games) return 0;
      br_row_t grupos[BRREG_GROUPS][BRREG_GROUP_SIZE],tabela[BRREG_GROUP_SIZE];
      if (brreg_tables(&c,ano,grupos,tabela)!=p->largura) return 0;
      cai[0]=tabela[p->largura-2].club>>14;cai[1]=tabela[p->largura-1].club>>14;
    }
#endif
    sobe[0]=a>>14;sobe[1]=b>>14;
    return 2;
  }
  unsigned n=p->largura;
  uint16_t rid=p->origem;
  if (pe_local_liga_final(p->modo)) {
    n=pe_local_largura_final(p);
    rid=p->resultado;r=get_rec(rid);
    uint32_t vencedores[4];
    if (!r || rec_count(r)!=n || !pe_local_classificados_final(p,ano,vencedores)) return 0;
    for (unsigned i=0;i<n;i++) {
      unsigned j=0;
      while (j<n && !same_club(rec_clubs(r)[i],vencedores[j])) j++;
      if (j==n) return 0;
    }
  }
  int jogados;
  if (br_reg_matches(rid,ano,&jogados)!=p->jogos || jogados!=p->jogos) return 0;
  br_row_t t[32];
  for (unsigned i=0;i<n;i++) {
    uint32_t c=rec_clubs(r)[i];
    if (!(c>>14)) return 0;
    for (unsigned j=0;j<i;j++) if (same_club(c,t[j].club)) return 0;
    t[i]=(br_row_t){.club=c};
  }
  br_count(t,n,&rid,1,ano,0,NULL,0,1);
  unsigned jogos=0;
  for (unsigned i=0;i<n;i++) jogos+=t[i].played;
  if (jogos!=2u*p->jogos) return 0;
  const int vitorias=p->origem>=FL27_EXT_EXTRA && p->origem<FL27_EXT_EXTRA+16;
  for (unsigned i=1;i<n;i++) {
    br_row_t c=t[i];unsigned j=i;
    while (j && (c.pts>t[j-1].pts || (c.pts==t[j-1].pts &&
           (c.gd>t[j-1].gd || (c.gd==t[j-1].gd &&
             (c.gf>t[j-1].gf || (vitorias && c.gf==t[j-1].gf && c.w>t[j-1].w))))))) {
      t[j]=t[j-1];j--;
    }
    t[j]=c;
  }
  unsigned vagas=pe_local_vagas(p);
  unsigned descem=n-2;

  for (unsigned i=0;i<vagas;i++) sobe[i]=t[i].club>>14;
  if (cai && p->etapa==PE_DISTRITAL) {
    if (pe_local_liga_final(p->modo)) {
      const brreg_t* base=NULL;
      for (int i=0;i<brreg_count;i++) if (brreg[i].league==p->origem && brreg[i].first_year==pe_ano_regra(ano)) base=brreg+i;
      br_row_t grupos[BRREG_GROUPS][BRREG_GROUP_SIZE],geral[BRREG_GROUP_SIZE];
      int disputados;
      if (!base || br_reg_matches(p->origem,ano,&disputados)!=base->games || disputados!=base->games ||
          brreg_tables(base,ano,grupos,geral)!=p->largura) return 0;
      cai[0]=geral[p->largura-2].club>>14;cai[1]=geral[p->largura-1].club>>14;
    } else {
      cai[0]=t[descem].club>>14;cai[1]=t[descem+1].club>>14;
    }
  }
  return vagas;
}

__declspec(dllexport) int fl26_swiss_peru_etapa_fechamento(int ano,unsigned origem,uint32_t* v,int max)
{
  if (!v || max<4) return 0;
  for (unsigned i=0;i<pe_local_n;i++) {
    const pe_local_t* p=pe_locais+i;
    if (p->ano!=pe_ano_regra(ano) || p->origem!=origem) continue;
    unsigned desc=pe_local_vagas(p)==3 && p->etapa==PE_DISTRITAL?3:2;
    if (max<(int)desc+2) return 0;
    v[desc]=v[desc+1]=0;
    return pe_local_classifica(p,ano,v,p->etapa==PE_DISTRITAL?v+desc:NULL);
  }
  return 0;
}

static int pe_local_compor(int ano,unsigned destino,uint32_t* campo,unsigned n)
{
  int alterado=0;
  for (unsigned i=0;i<pe_local_n;i++) {
    const pe_local_t* p=pe_locais+i;
    if (p->ano!=pe_ano_regra(ano) || p->destino!=destino) continue;

    if (((destino==PE_LOCAL_NACIONAL && today()>=251) ||
         (destino!=PE_LOCAL_NACIONAL && (p->callao || p->etapa==PE_PROVINCIAL
#ifdef PE_PROVINCIAL_DIRETA
                                       || p->origem==63057 || p->origem==63058 || p->origem==63059 ||
                                          p->origem==63071 || (p->origem>=63073 && p->origem<=63075) ||
                                          p->origem==63081
#endif
                                       ) && today()>p->abertura)) &&
        !br_reg_matches(p->origem,ano,NULL) &&
        ((p->modo!=PE_FINAL && !pe_local_liga_final(p->modo)) || !br_reg_matches(p->resultado,ano,NULL)) &&
        (p->modo!=PE_LIGA_FINAL || !br_reg_matches(p->origem+1024,ano,NULL))
#ifdef PE_GRUPOS_SEQUENCIAIS
        && !pe_group_em_curso(p->origem,ano)
#endif
#ifdef PE_AREQUIPA_PROVINCIAL
        && !pe_areq_em_curso(p->origem,ano)
#endif
        ) continue;
    unsigned vagas=pe_local_vagas(p);
    unsigned segunda=destino==PE_LOCAL_NACIONAL?pe_local_potes[p->slot]-1u:p->segundo_slot;
    uint32_t sobem[3];
    if (p->slot>=n || (vagas>=2 && segunda>=n) || (vagas==3 && p->terceiro_slot>=n) ||
        pe_local_classifica(p,ano,sobem,NULL)!=(int)vagas) return -1;
    campo[p->slot]=sobem[0];
    if (vagas>=2) campo[segunda]=sobem[1];
    if (vagas==3) campo[p->terceiro_slot]=sobem[2];
    alterado=1;
  }
  if (!alterado) return 0;
  for (unsigned i=0;i<n;i++) {
    if (!campo[i] || campo[i]>0x3ffffu) return -1;
    for (unsigned j=0;j<i;j++) if (campo[i]==campo[j]) return -1;
  }
  return 1;
}

static int pe_local_regulamento(int ano,uint16_t r)
{
#ifdef PE_AREQUIPA_PROVINCIAL
  if (pe_areq_rid(r,ano)) return 1;
#endif
#ifdef PE_GRUPOS_SEQUENCIAIS
  if (pe_group_rid(r,ano)) return 1;
#endif
  for (unsigned i=0;i<pe_local_n;i++) {
    const pe_local_t* p=pe_locais+i;
    if ((!ano || p->ano==pe_ano_regra(ano)) && (r==p->origem || (pe_local_liga_final(p->modo) && r==p->resultado))) return 1;
  }
  return 0;
}

#ifdef BRREG_FINAL_FEED
static unsigned pe_local_rodadas_final(const pe_local_t* p)
{
  return p->jogos==12?6u:3u;
}

static int pe_local_prazo_preliminar(uint16_t r,int ano)
{
  for (unsigned i=0;i<pe_local_n;i++) {
    const pe_local_t* p=pe_locais+i;
    if (p->ano==pe_ano_regra(ano) && pe_local_liga_final(p->modo) && p->origem==r)
      return pe_local_data_liga(p->resultado,pe_local_rodadas_final(p));
  }
#ifdef PE_GRUPOS_SEQUENCIAIS
  return pe_group_prazo(r,ano);
#else
  return 0;
#endif
}

static void pe_local_abrir_liga_final(const pe_local_t* p,int ano,int dia)
{
  unsigned n=pe_local_largura_final(p);
  unsigned rodadas=pe_local_rodadas_final(p);
  uint16_t r=p->resultado;
  int abertura=pe_local_data_liga(r,rodadas);
  if (!abertura || dia<abertura-3 || dia>abertura) return;
  const brgrid_t* g=brreg_grid(r,n);
  unsigned char* rec=get_rec(r);

  if (!g || g->count!=p->jogos || g->rounds!=rodadas || !rec || rec_count(rec)<n ||
      br_reg_matches(r,ano,NULL)) return;
  uint32_t campo[4];
  if (!pe_local_classificados_final(p,ano,campo)) return;
  uint32_t grade[4+12*3]={r,g->flags|n,rodadas,p->jogos};
  for (unsigned j=0;j<p->jogos;j++) {
    const brgrid_pair_t* jogo=g->pairs+j;
    grade[4+3*j]=jogo->md+1;
    grade[5+3*j]=campo[jogo->home]>>14;
    grade[6+3*j]=campo[jogo->away]>>14;
  }
  if (fl26_swiss_brgrid(grade,4+3*p->jogos)==p->jogos) cperu_listar(r,campo,n);
}
#endif

#ifdef PE_GRUPOS_SEQUENCIAIS
#include "copa_peru_grupos_runtime.h"
#endif
#ifdef PE_AREQUIPA_PROVINCIAL
#include "copa_peru_arequipa_runtime.h"
#endif

#ifdef PE_BAGUA_POSICOES
#include "copa_peru_bagua_posicoes.h"
#endif
#ifdef PE_AMAZONAS_POSICOES
#include "copa_peru_amazonas_posicoes.h"
#endif
#if defined(PE_BAGUA_POSICOES) || defined(PE_AMAZONAS_POSICOES)
static int pe_local_grade_posicoes(unsigned rid,const unsigned* posicoes,unsigned n,
                                   const uint32_t* inscritos,int ano)
{
  const brgrid_t* g=brreg_grid(rid,n);
  if (!g) return 0;
  uint32_t campo[32];
  int iguais=1;
  for (unsigned i=0;i<n;i++) {
    campo[i]=inscritos[posicoes[i]];
    if (!(campo[i]>>14) || campo[i]==UINT32_MAX) return 0;
    iguais&=g->ids[i]==campo[i]>>14;
  }
  return (iguais && pe_grid_ano[g-brgrid]==ano) || pe_group_remap(g,ano,campo);
}
#endif
#ifdef PE_BAGUA_POSICOES
static int pe_local_grade_bagua(const uint32_t* inscritos,int ano)
{
  return pe_local_grade_posicoes(63055,pe_bagua_posicoes,6,inscritos,ano);
}
#endif

static int pe_pac_rota(int ano)
{
  for (unsigned i=0;i<pe_local_n;i++)
    if (pe_locais[i].ano==pe_ano_regra(ano) && pe_locais[i].origem==PE_PAC_LIGA &&
        pe_locais[i].destino==PE_PAC_DESTINO) return 1;
  return 0;
}

static void pe_local_tick(int ano,int dia)
{
#ifdef PE_AREQUIPA_PROVINCIAL
  pe_areq_tick(ano,dia);
#endif
#ifdef PE_GRUPOS_SEQUENCIAIS
  pe_group_tick(ano,dia);
#endif

  const unsigned libertad_posicoes[]={12,14,4,3,2,5,7,6,0,8,9,11,10,1,13,15};
  int ruta_pac=pe_pac_rota(ano),regra=pe_ano_regra(ano);
  for (unsigned i=0;i<pe_local_n;i++) {
    const pe_local_t* p=pe_locais+i;
    if (ruta_pac && p->origem==PE_PAC_DESTINO && p->ano==regra &&
        br_reg_matches(p->origem,ano,NULL)) {
      unsigned char* rec=get_rec(p->origem);
      if (rec && rec_count(rec)==16)
        pe_local_grade_posicoes(p->origem,libertad_posicoes,16,rec_clubs(rec),ano);
      continue;
    }
#ifdef PE_AREQUIPA_PROVINCIAL
    if (p->origem==PE_AREQ_HEX) continue;
#endif
#ifdef BRREG_FINAL_FEED
    if (p->ano==regra && pe_local_liga_final(p->modo)) {
      pe_local_abrir_liga_final(p,ano,dia);
      if (p->modo==PE_LIGA_FINAL && !p->terceiro_slot) continue;
    }
#endif
#ifdef PE_GRUPOS_SEQUENCIAIS
    if (pe_group_entrada(p->origem,ano)) continue;
#endif
#ifdef PE_BAGUA_POSICOES
    if (p->origem==63055 && p->ano==regra && br_reg_matches(p->origem,ano,NULL)) {
      unsigned char* rec=get_rec(p->origem);
      if (rec && rec_count(rec)==6) pe_local_grade_bagua(rec_clubs(rec),ano);
      continue;
    }
#endif
#ifdef PE_AMAZONAS_POSICOES
    if (p->origem==63023 && p->ano==regra && br_reg_matches(p->origem,ano,NULL)) {
      unsigned char* rec=get_rec(p->origem);
      if (rec && rec_count(rec)==12) pe_local_grade_posicoes(63023,pe_amazonas_posicoes,12,rec_clubs(rec),ano);
      continue;
    }
#endif
    if (p->ano!=regra || dia<p->abertura-3 || dia>p->abertura || br_reg_matches(p->origem,ano,NULL)) continue;
    unsigned char* r=get_rec(p->origem);
    if (!r || rec_count(r)!=p->largura || !brreg_grid(p->origem,p->largura)) continue;
    uint32_t times[32],ids[32];
    for (unsigned j=0;j<p->largura;j++) ids[j]=rec_clubs(r)[j]>>14;
    if (pe_local_compor(ano,p->origem,ids,p->largura)<0) continue;
    unsigned j=0;
    for (;j<p->largura;j++) {
      times[j]=br_registered_team(ids[j]);
      if (!ids[j] || times[j]>>14!=ids[j]) break;
    }
    const brgrid_t* g=brreg_grid(p->origem,p->largura);
    unsigned slots[32];
    if (ruta_pac && p->origem==PE_PAC_DESTINO) {
      if (j==16 && pe_local_grade_posicoes(p->origem,libertad_posicoes,16,times,ano))
        cperu_listar(p->origem,times,16);
      continue;
    }
#ifdef PE_AMAZONAS_POSICOES
    if (p->origem==63023) {
      if (j==12 && pe_local_grade_posicoes(63023,pe_amazonas_posicoes,12,times,ano))
        cperu_listar(p->origem,times,12);
      continue;
    }
#endif
#ifdef PE_BAGUA_POSICOES
    if (p->origem==63055) {
      if (j==p->largura && pe_local_grade_bagua(times,ano)) cperu_listar(p->origem,times,p->largura);
      continue;
    }
#endif
    if (j==p->largura && brgrid_slots(g,times,slots)) cperu_listar(p->origem,times,p->largura);
  }
}

static const final_t* pe_local_reler(unsigned r,int ano)
{
  const final_t* f=final_of(r);
  return f && f->n==26 && f->club[0]==(uint32_t)ano?f:NULL;
}

#ifdef PE_PROVINCIAL_DIRETA
static void pe_local_lista_direta(uint16_t r,const uint32_t* campo,unsigned n)
{
  orc_list(r,campo,n);
}

static int pe_local_direta(brreg_t* c,int ano)
{
  if (c->league==63273) {
    const pe_grupo_t* p=pe_group_entrada(63279,ano);
    if (!p) return 1;
    unsigned char* rec=get_rec(c->league);
    if (!rec || *(uint32_t*)(rec+0x80)!=106 || c->ngroups!=1 || c->group_sizes[0]!=4) return 0;
    if (br_reg_matches(c->cup,ano,NULL)) {
      if (rec_count(rec)!=4) return 0;
      for (unsigned i=0;i<4;i++) c->ids[0][i]=rec_clubs(rec)[i]>>14;
      return 1;
    }
    if (!br_reg_matches(p->origem,ano,NULL) && today()>c->first) return 1;
    const brreg_t* g=pe_group_config(p->destino,ano);
    int jogados;
    if (!g || br_reg_matches(p->destino,ano,&jogados)!=p->jogos || jogados!=p->jogos) return 0;
    br_row_t grupos[BRREG_GROUPS][BRREG_GROUP_SIZE],ordem[BRREG_GROUP_SIZE];
    if (brreg_tables(g,ano,grupos,ordem)!=8) return 0;
    const unsigned refs[]={1,258,257,2};
    uint32_t campo[4];
    int iguais=rec_count(rec)==4;
    for (unsigned i=0;i<4;i++) {
      campo[i]=brreg_seed(refs[i],g,grupos,ordem,NULL,NULL,NULL);
      if (!(campo[i]>>14) || campo[i]==UINT32_MAX) return 0;
      iguais&=has_club(rec_clubs(rec),4,campo[i]);
      for (unsigned j=0;j<i;j++) if(same_club(campo[i],campo[j])) return 0;
    }
    if (!iguais) pe_local_lista_direta(c->league,campo,4);
    if (rec_count(rec)!=4) return 0;
    for (unsigned i=0;i<4;i++) if (!has_club(rec_clubs(rec),4,campo[i])) return 0;
    for (unsigned i=0;i<4;i++) c->ids[0][i]=campo[i]>>14;
    return 1;
  }
  unsigned n;
  switch(c->league) {
    case 63042:n=5;break;
    case 63056:n=2;break;
    case 63076:n=11;break;
    case 63024:n=12;break;
    case 63072:n=2;break;
    case 63236:n=10;break;
#ifdef PE_HUANUCO_PROVINCIAL
    case 63041:n=24;break;
#endif
#ifdef PE_AREQUIPA_PROVINCIAL
    case 63029:if (!pe_areq_ativo()) return 1;n=14;break;
#endif
    default:return 1;
  }
  if (c->ngroups!=1 || c->group_sizes[0]!=n) return 0;
  uint32_t ids[24],campo[24];
  unsigned char* rec=get_rec(c->league);
  if (!rec || rec_count(rec)!=n) return 0;
  for (unsigned i=0;i<n;i++) ids[i]=rec_clubs(rec)[i]>>14;
  if (pe_local_compor(ano,c->league,ids,n)<0) return 0;
  unsigned confere=0;
  for (unsigned i=0;i<n;i++) {
    campo[i]=br_registered_team(ids[i]);
    if (!campo[i] || campo[i]>>14!=ids[i]) return 0;
    confere+=same_club(rec_clubs(rec)[i],campo[i]);
  }
  if (confere!=n) {
    if (br_reg_matches(c->cup,ano,NULL)) return 0;
    pe_local_lista_direta(c->league,campo,n);
  }
  for (unsigned i=0;i<n;i++) if (!same_club(rec_clubs(rec)[i],campo[i])) return 0;
  memcpy(c->ids[0],ids,n*sizeof *ids);
  return 1;
}
#endif

static int pe_local_abrir_nacional(int ano)
{
  if (pe_local_reler(PE_LOCAL_NACIONAL,ano) && pe_local_reler(PE_LOCAL_NACIONAL+1,ano)) return 1;
  for (unsigned i=0;i<6;i++) if (br_reg_matches(cperu_regs[i],ano,NULL)) return 1;
  uint32_t campo[50];
  for (unsigned i=0;i<50;i++) campo[i]=pe_inf_copa_time(ano,i);
  int st=pe_local_compor(ano,PE_LOCAL_NACIONAL,campo,50);
  if (st<1) return st==0;
  for (unsigned i=0;i<2;i++) {
    uint32_t v[26]={(uint32_t)ano};
    memcpy(v+1,campo+25*i,25*sizeof *campo);
    chsc_reter(PE_LOCAL_NACIONAL+i,v,26);
  }
  return pe_local_reler(PE_LOCAL_NACIONAL,ano) && pe_local_reler(PE_LOCAL_NACIONAL+1,ano);
}

static uint32_t pe_local_time(int ano,unsigned pos)
{
  if (!pe_local_reler(PE_LOCAL_NACIONAL,ano) || !pe_local_reler(PE_LOCAL_NACIONAL+1,ano))
    return pe_inf_copa_time(ano,pos);
  return pe_local_reler(PE_LOCAL_NACIONAL+pos/25,ano)->club[1+pos%25];
}
