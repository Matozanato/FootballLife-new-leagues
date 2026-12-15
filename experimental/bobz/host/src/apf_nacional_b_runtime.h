#include "apf_nacional_b_dados.h"

#define APF_NB_CID 841u
#define APF_NB_BASE 62995u
#define APF_NB_OITO 62999u
#define APF_NB_CHAVE 64019u
#define APF_NB_PROMO 64020u
static uint16_t apf_nb_registrando;

static int apf_nb_ativa(void)
{
  const unsigned char* r=get_rec(APF_NB_CHAVE);
  return r && *(const uint32_t*)(r+0x80)==APF_NB_CID;
}

static int apf_nb_propria(uint16_t r)
{
  return ((r>=APF_NB_BASE && r<=APF_NB_OITO) || r==APF_NB_CHAVE || r==APF_NB_PROMO) && apf_nb_ativa();
}

static void apf_nb_listar(uint16_t r,const uint32_t* campo,unsigned n)
{
  apf_nb_registrando=r;
  orc_list(r,campo,n);
  br_rodadas_nova_edicao(r,orc_cal_year(),"apf_nacional_b_runtime");
  start_stage(0,r);
  struct {uint16_t *b,*e,*c;} args={&r,&r+1,&r+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();
  apf_nb_registrando=0;
}

static int apf_ufi_campo(int ano,unsigned grupo,uint32_t* campo);

static int apf_nb_acima(uint32_t t)
{
  static const uint16_t divisoes[]={225,342,343};
  for (unsigned i=0;i<3;i++) {
    unsigned char* r=get_rec(divisoes[i]);
    if (r && has_club(rec_clubs(r),rec_count(r),t)) return 1;
  }
  return 0;
}

static uint32_t apf_nb_livre(const uint32_t* campo,unsigned n)
{
  static const uint32_t extra[]={187724,188745,190360};
  for (unsigned i=0;i<16;i++) {
    uint32_t t=(i<13?189600+i:extra[i-13])<<14;
    int usado=has_club(campo,n,t) || apf_nb_acima(t);
    for (unsigned g=0;g<4 && !usado;g++) {
      unsigned char* o=get_rec(APF_NB_BASE+g);
      usado=o && has_club(rec_clubs(o),rec_count(o),t);
    }
    if (!usado) return canon_club(t);
  }
  return 0;
}

static int apf_nb_campo_anterior(unsigned grupo,int ano,uint32_t* campo,uint32_t subiu)
{
  unsigned n=apf_nb_larguras[grupo],trocas=0;
  unsigned char* r=get_rec(APF_NB_BASE+grupo);
  int ok=r && rec_count(r)==n;
  for (unsigned i=0;ok && i<n;i++) campo[i]=canon_club(rec_clubs(r)[i]);
  for (unsigned i=0;ok && i<n;i++) {
    if (!apf_nb_acima(campo[i])) continue;
    ok=(campo[i]=apf_nb_livre(campo,n))!=0;
    trocas++;
  }
  static int dito[4];
  if (dito[grupo]!=ano) {
    dito[grupo]=ano;
    logf("fl26swiss: Nacional B %d, grupo %c -- %u joga uma divisao da APF e a UFI nao publicou a inscricao: %s%s (G-35)",
         ano,'A'+grupo,subiu>>14,ok?"fica o campo da ultima edicao":"sem campo",
         ok && trocas?", a vaga de quem subiu vai a outro clube da UFI (HI-VIRADA-2032)":"");
  }
  return ok;
}
static int apf_nb_campo(unsigned grupo,int ano,uint32_t* campo)
{
  if (ano>2026 && apf_ufi_campo(ano,grupo,campo)) return 1;
  unsigned n=apf_nb_larguras[grupo];

  uint32_t pub[15];unsigned p0=1;
  int tem=ano>2027 && fl26_swiss_kept_table(65516u,730,pub,15)==15 && pub[0]==(uint32_t)(ano-1);
  for (unsigned g=0;g<grupo;g++) p0+=apf_nb_larguras[g];
  for (unsigned i=0;i<n;i++) {
    uint32_t t=(tem?pub[p0+i]:apf_nb_inscritos[grupo][i])<<14;

    int outro=0;
    for (unsigned g=0;g<4 && t>>14==187724;g++) {
      unsigned char* o=g==grupo?NULL:get_rec(APF_NB_BASE+g);
      outro|=o && has_club(rec_clubs(o),rec_count(o),t);
    }
    if (apf_nb_acima(t) || outro) {

      if (t>>14!=187724 || apf_nb_acima(188745u<<14)) return apf_nb_campo_anterior(grupo,ano,campo,t);
      t=188745u<<14;
    }
    campo[i]=canon_club(t);
  }
  return 1;
}

static int apf_nb_grupo(unsigned g,int ano,uint32_t* campo)
{
  unsigned char* r=get_rec(APF_NB_BASE+g);
  unsigned n=apf_nb_larguras[g];
  if (!r || rec_count(r)!=n || !br_reg_matches(APF_NB_BASE+g,ano,NULL)) return apf_nb_campo(g,ano,campo);
  for (unsigned i=0;i<n;i++) campo[i]=canon_club(rec_clubs(r)[i]);
  return 1;
}

static int apf_nb_oito(int ano,uint32_t* campo)
{
  uint32_t selecao[8];unsigned k=0;
  for(unsigned g=0;g<4;g++) {
    uint32_t grupo[4];ch_row t[4];unsigned n=apf_nb_larguras[g];
    if (!apf_nb_grupo(g,ano,grupo)) return 0;
    for(unsigned i=0;i<n;i++) grupo[i]>>=14;
    if (!ch_table(APF_NB_BASE+g,ano,grupo,n,t,2)) return 0;

    for(unsigned i=0,m=0;i<n && m<2;i++) {
      if (brcup_has(selecao,k,t[i].club<<14)) {
        static int dito;
        if (dito!=ano) {dito=ano;logf("fl26swiss: Nacional B %d -- %u inscrito em dois grupos: classifica uma vez, segue o proximo do grupo %c (HI-BRASIL-FIM)",ano,t[i].club,'A'+g);}
        continue;
      }
      selecao[k++]=t[i].club<<14;m++;
    }
    if (k!=2*(g+1)) return 0;
  }
  for(unsigned i=0;i<8;i++) campo[i]=canon_club(selecao[apf_nb_sementes[i]]);
  return 1;
}

static int apf_nb_grade(unsigned f,const uint32_t* t)
{
  unsigned n=apf_nb_larguras[f],j=n*(n-1);
  uint32_t v[4+3*56]={APF_NB_BASE+f,n|BRGRID_RETURN|((n&1)?BRGRID_TRAILING_BYE:0),f<4?6:14,j};
  const uint8_t (*m)[3]=apf_nb_grades[f];
  for(unsigned i=0;i<j;i++) {
    v[4+3*i]=m[i][0];v[5+3*i]=t[m[i][1]]>>14;v[6+3*i]=t[m[i][2]]>>14;
  }
  return fl26_swiss_brgrid(v,4+3*j)==(int)j;
}

static int apf_nb_semis(int ano,uint32_t* duelos)
{
  uint32_t campo[8];ch_row t[8];
  if (!apf_nb_oito(ano,campo)) return 0;
  for(unsigned i=0;i<8;i++) campo[i]>>=14;
  if (!ch_table(APF_NB_OITO,ano,campo,8,t,4)) return 0;
  static const unsigned chave[]={2,1,3,0};
  for(unsigned i=0;i<4;i++) duelos[i]=canon_club(t[chave[i]].club<<14);
  return 1;
}

static uint32_t apf_nb_vencedor(uint16_t r,int ano)
{
  uint32_t w;return chcup_edicao(r,54,ano,1,1,&w,NULL)?w:0;
}

static uint32_t apf_nb_vice_metropolitana(int ano)
{
  unsigned char* r=get_rec(343);int jogados;
  if (!r) return 0;
  unsigned n=rec_count(r);
  if (n<16 || n>21 || br_reg_matches(343,ano,&jogados)!=(int)(n*(n-1)) || jogados!=(int)(n*(n-1))) return 0;
  br_row_t m[21];uint16_t rid=343;
  for(unsigned i=0;i<n;i++) m[i]=(br_row_t){.club=rec_clubs(r)[i],.pos=(int)i};
  br_count(m,n,&rid,1,ano,0,NULL,0,1);

  return pe2_ordem(m,n,&rid,1,ano)?m[1].club:0;
}

static void apf_nb_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<apf_nb_primeiro[0]-3 || !apf_nb_ativa()) return;
  for(unsigned f=0;f<5;f++) {
    uint16_t rid=APF_NB_BASE+f;
    if (hoje<apf_nb_primeiro[f]-3 || hoje>apf_nb_primeiro[f] || br_reg_matches(rid,ano,NULL)) continue;
    uint32_t t[8];
    if ((f<4?apf_nb_campo(f,ano,t):apf_nb_oito(ano,t)) && apf_nb_grade(f,t) && get_rec(rid))
      apf_nb_listar(rid,t,apf_nb_larguras[f]);
  }
  if (hoje<apf_nb_semis_datas[0][0]-3) return;
  uint32_t pares[4],w[2],vice;
  if (!apf_nb_semis(ano,pares)) return;
  const uint32_t oito[]={pares[3],pares[1],pares[0],pares[2]};
  if (!ce_fase(APF_NB_CHAVE,53,ano,hoje,pares,2,apf_nb_semis_datas,w,NULL)) return;
  pares[0]=w[1];pares[1]=w[0];
  if (!ce_fase(APF_NB_CHAVE,54,ano,hoje,pares,1,apf_nb_final_datas,w,&vice)) return;

  uint32_t final[]={w[0]>>14,vice>>14,0};
  for(unsigned i=0;i<4 && !final[2];i++) if(!same_club(oito[i],w[0]) && !same_club(oito[i],vice)) final[2]=oito[i]>>14;
  chsc_reter(APF_NB_CHAVE,final,final[2]?3:2);
  if (!(ano&1)) return;
  pares[0]=w[0];pares[1]=apf_nb_vice_metropolitana(ano);
  if (!pares[1] || same_club(pares[0],pares[1])) return;
  if (ce_fase(APF_NB_PROMO,54,ano,hoje,pares,1,apf_nb_promocao_datas,w,&vice)) {
    uint32_t acesso[]={w[0]>>14,vice>>14};chsc_reter(APF_NB_PROMO,acesso,2);
  }
}

__declspec(dllexport) int fl26_swiss_apf_nacional_b_acesso(int ano,uint32_t* out,int cap)
{
  if (!apf_nb_ativa() || !out || cap<1 || orc_cal_year()!=ano+1) return 0;
  return fl26_swiss_kept_table(ano&1?APF_NB_PROMO:APF_NB_CHAVE,90,out,1);
}
