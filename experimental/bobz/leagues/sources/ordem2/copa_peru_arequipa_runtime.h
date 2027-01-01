#include "copa_peru_sorteio.h"
#include "copa_peru_arequipa_campo.h"

enum { PE_AREQ_A=63078, PE_AREQ_B=63079, PE_AREQ_HEX=63080, PE_AREQ_CHAVE=64102,
       PE_AREQ_CID=888, PE_AREQ_IDA=50, PE_AREQ_UNICO=51 };

static int pe_areq_ativo(void)
{
  unsigned char* r=get_rec(PE_AREQ_CHAVE);
  return r && *(const uint32_t*)(r+0x80)==PE_AREQ_CID;
}

static int pe_areq_rid(unsigned r,int ano)
{
  return (r==PE_AREQ_A || r==PE_AREQ_B || r==PE_AREQ_HEX) &&
         (!ano || ano==2026 || (ano==2027 && pe_group_config(PE_AREQ_A,ano) &&
                                           pe_group_config(PE_AREQ_B,ano))) && pe_areq_ativo();
}

static int pe_areq_em_curso(unsigned r,int ano)
{
  return r==PE_AREQ_HEX && pe_areq_rid(r,ano) &&
         (br_reg_matches(PE_AREQ_A,ano,NULL) || br_reg_matches(PE_AREQ_B,ano,NULL) ||
          br_reg_matches(PE_AREQ_CHAVE,ano,NULL));
}

static int pe_areq_mesmo_campo(const uint32_t* a,const uint32_t* b,unsigned n)
{
  for (unsigned i=0;i<n;i++) {
    unsigned j=0;
    while (j<n && !same_club(a[i],b[j])) j++;
    if (j==n) return 0;
  }
  return 1;
}

static void pe_areq_referencia(const uint32_t* ids,uint32_t* campo,unsigned n)
{
  for (unsigned i=0;i<n;i++) campo[i]=br_registered_team(ids[i]);
}

static int pe_areq_classificados(int ano,uint32_t* apurados)
{
  for (unsigned bloco=0;bloco<2;bloco++) {
    unsigned r=PE_AREQ_A+bloco;
    const brreg_t* c=pe_group_config(r,ano);
    if (!c || c->ngroups!=5 || c->games!=30) return 0;
    const pe_grupo_t p={.ano=ano,.origem=r,.n_origem=20,.n_destino=10,
      .refs={1,2,257,258,513,514,769,770,1025,1026}};
    uint32_t campo[BRREG_GROUP_SIZE];
    if (!pe_group_escolher(&p,c,campo)) return 0;
    memcpy(apurados+10*bloco,campo,10*sizeof *campo);
  }
  return 1;
}

static void pe_areq_agendar(unsigned fase,int ano,int hoje,uint32_t* campo)
{
  const uint8_t kind=fase?PE_AREQ_UNICO:PE_AREQ_IDA;
  const unsigned n=fase?5:10;
  const uint16_t (*datas)[2]=fase?pe_areq_d3:pe_areq_d2;
  int primeiro=datas[0][0],volta=datas[0][1],ultimo=volta?volta:primeiro;
  for (unsigned i=1;i<n;i++) {
    if (primeiro>datas[i][0]) primeiro=datas[i][0];
    if (datas[i][volta!=0]>ultimo) ultimo=datas[i][volta!=0];
  }
  if (hoje<primeiro-3 || hoje>ultimo) return;
  for (unsigned i=0;i<2*n;i++) {
    if (!(campo[i]>>14)) return;
    for (unsigned j=0;j<i;j++) if (same_club(campo[i],campo[j])) return;
  }
  br_new_edition(PE_AREQ_CHAVE,&kind,1,ano,"Copa Perú · Arequipa");
  uint32_t flags[2];
  if (!br_round_legs(PE_AREQ_CHAVE,kind,ano,n,flags) || br_all_legs(flags,n,volta!=0)) return;
  orc_list(PE_AREQ_CHAVE,campo,2*n);
  brreg_schedule_dates(PE_AREQ_CHAVE,kind,campo,n,ano,hoje,primeiro,volta,ultimo,
                       "Copa Perú · Arequipa",datas);
}

static int pe_areq_resultados(unsigned fase,int ano,uint32_t* vence,uint32_t* perde)
{
  brreg_t c={.cup=PE_AREQ_CHAVE,.year=ano};
  brreg_phase_t p={.count=fase?5:10,.second=!fase};
  return brreg_kind_results(&c,fase?PE_AREQ_UNICO:PE_AREQ_IDA,&p,vence,perde);
}

static int pe_areq_repescado(int ano,uint32_t campo[6])
{
  uint32_t perdedores[5];
  if (!pe_areq_resultados(1,ano,campo,perdedores)) return 0;
  br_row_t linhas[5];
  const uint16_t r=PE_AREQ_CHAVE;
  const uint8_t kind=PE_AREQ_UNICO;
  for (unsigned i=0;i<5;i++) linhas[i]=(br_row_t){.club=perdedores[i]};
  br_count(linhas,5,&r,1,ano,r,&kind,1,1);
  int saldo=-256;
  uint32_t melhor=0;
  for (unsigned i=0;i<5;i++) {
    if (linhas[i].played!=1) return 0;
    if (linhas[i].gd==saldo) melhor=0;
    if (linhas[i].gd>saldo) {saldo=linhas[i].gd;melhor=linhas[i].club;}
  }
  campo[5]=melhor;
  return melhor!=0;
}

static void pe_areq_liguilla(int ano,int hoje,uint32_t* apurados)
{
  unsigned char* r=get_rec(PE_AREQ_HEX);
  const brgrid_t* g=brreg_grid(PE_AREQ_HEX,6);
  unsigned abertura=pe_local_data_liga(PE_AREQ_HEX,5);
  if (!r || !g || g->count!=15 || g->rounds!=5 || !abertura || hoje<(int)abertura-3 ||
      rec_count(r)!=6) return;
  int possui=br_reg_matches(PE_AREQ_HEX,ano,NULL);
  if (possui && !pe_areq_mesmo_campo(apurados,rec_clubs(r),6)) return;
  if (!possui && hoje>(int)abertura) return;
  uint32_t campo[6];
  if (possui) memcpy(campo,rec_clubs(r),sizeof campo);
  else {
    pe_areq_referencia(pe_areq_hex,campo,6);
    if (!pe_areq_mesmo_campo(apurados,campo,6)) memcpy(campo,apurados,sizeof campo);
  }
  uint32_t grade[49]={PE_AREQ_HEX,256|6,5,15};
  for (unsigned i=0;i<15;i++) {
    grade[4+3*i]=1+i/3;
    grade[5+3*i]=campo[pe_areq_hex_mandos[i][0]]>>14;
    grade[6+3*i]=campo[pe_areq_hex_mandos[i][1]]>>14;
  }
  if (fl26_swiss_brgrid(grade,49)==15 && !possui) cperu_listar(PE_AREQ_HEX,campo,6);
}

static void pe_areq_tick(int ano,int hoje)
{
  if (hoje<118 || hoje>176 || !pe_areq_rid(PE_AREQ_HEX,ano) || !pe_lamb_motor_ativo) return;
  for (unsigned r=PE_AREQ_A;r<=PE_AREQ_B;r++) {
    const brreg_t* c=pe_group_config(r,ano);
    unsigned char* reg=get_rec(r);
    if (c && hoje>=c->first-3 && hoje<=c->first && reg && rec_count(reg)==20 &&
        brreg_grid(r,20) && !br_reg_matches(r,ano,NULL))
      cperu_listar(r,rec_clubs(reg),20);
  }
  uint32_t apurados[20],campo[20];
  if (hoje>=132 && hoje<=143 && pe_areq_classificados(ano,apurados)) {
    pe_areq_referencia(pe_areq_chave2,campo,20);
    if (pe_areq_mesmo_campo(apurados,campo,20) ||
        pe_sortear_pares(apurados,20,pe_areq_inscritos,pe_areq_distritos,40,4,ano,campo))
      pe_areq_agendar(0,ano,hoje,campo);
  }
  if (hoje>=146 && hoje<=151 && pe_areq_resultados(0,ano,apurados,NULL)) {
    pe_areq_referencia(pe_areq_chave3,campo,10);
    if (!pe_areq_mesmo_campo(apurados,campo,10)) memcpy(campo,apurados,10*sizeof *campo);
    pe_areq_agendar(1,ano,hoje,campo);
  }
  if (pe_areq_repescado(ano,apurados)) pe_areq_liguilla(ano,hoje,apurados);
}
