#define APF_METRO_FECHO 65515u
#define APF_UFI_INSCR 65516u

static void apf_intermedia_tick(int ano,int dia)
{
  if (ano<2026 || dia<285 || !apf_nb_ativa()) return;
  unsigned char* r=get_rec(343);
  unsigned n=r?rec_count(r):0;
  if (n<16 || n>21) return;
  uint32_t guardado[3];
  if (fl26_swiss_kept_table(APF_METRO_FECHO,100,guardado,3)==3 && guardado[0]==(uint32_t)ano) return;
  int jogados;
  if (br_reg_matches(343,ano,&jogados)!=(int)(n*(n-1)) || jogados!=(int)(n*(n-1))) return;
  br_row_t m[21];uint16_t rid=343;
  for (unsigned i=0;i<n;i++)m[i]=(br_row_t){.club=rec_clubs(r)[i],.pos=(int)i};
  br_count(m,n,&rid,1,ano,0,NULL,0,1);br_sort(m,n);
  for (unsigned i=0;i<n;i++)if(m[i].played!=(int)(2*(n-1)))return;

  static int dito;
  if ((m[0].pts==m[1].pts || m[1].pts==m[2].pts) && dito!=ano) {
    dito=ano;
    logf("fl26swiss: APF Metropolitana %d -- empate em pontos no 1o-3o: ordem do HOM-01-62, jogo extra nao modelado (G-35)",ano);
  }
  if (!pe2_ordem(m,n,&rid,1,ano)) return;
  const uint32_t v[]={(uint32_t)ano,m[0].club>>14,m[1].club>>14};
  chsc_reter(APF_METRO_FECHO,v,3);
}

__declspec(dllexport) int fl26_swiss_apf_intermedia_fechamento(int ano,uint32_t* out,int cap)
{
  if (!apf_nb_ativa()) return -1;
  if ((ano&1) || !out || cap<6 || orc_cal_year()!=ano+1) return 0;
  uint32_t metro[3],prof[7];
  if (fl26_swiss_kept_table(APF_METRO_FECHO,100,metro,3)!=3 || metro[0]!=(uint32_t)ano ||
      fl26_swiss_apf_prof_fechamento(ano,prof,7)!=7 || fl26_swiss_apf_nacional_b_acesso(ano,out+5,1)!=1) return 0;
  memcpy(out,metro+1,2*sizeof *out);memcpy(out+2,prof+4,3*sizeof *out);

  if (cap<8) return 6;
  uint32_t nb[3]={0};fl26_swiss_kept_table(APF_NB_CHAVE,90,nb,3);
  out[6]=nb[1];out[7]=nb[2];
  return 8;
}

__declspec(dllexport) int fl26_swiss_apf_intermedia_impar(int ano,uint32_t* out,int cap)
{
  if (!apf_nb_ativa() || !(ano&1) || !out || cap<7 || orc_cal_year()!=ano+1) return 0;
  uint32_t metro[3],prof[7],ufi[2],rep[2];
  if (fl26_swiss_kept_table(APF_METRO_FECHO,100,metro,3)!=3 || metro[0]!=(uint32_t)ano ||
      fl26_swiss_apf_prof_fechamento(ano,prof,7)!=7 ||
      fl26_swiss_kept_table(APF_NB_CHAVE,90,ufi,2)!=2 ||
      fl26_swiss_kept_table(APF_NB_PROMO,90,rep,2)!=2) return 0;
  if (!((rep[0]==metro[2] && rep[1]==ufi[0]) || (rep[1]==metro[2] && rep[0]==ufi[0]))) return 0;
  const uint32_t v[]={metro[1],metro[2],ufi[0],rep[0],prof[4],prof[5],prof[6]};
  memcpy(out,v,sizeof v);
  return 7;
}

__declspec(dllexport) int fl26_swiss_apf_ufi_inscrever(int ano,const uint32_t* campo,int cap)
{
  if (!apf_nb_ativa() || !campo || cap!=14 || orc_cal_year()!=ano) return 0;
  uint32_t v[15]={(uint32_t)ano};
  for (unsigned i=0;i<14;i++) {
    if (!campo[i] || campo[i]>=0x3ffffu || brcup_has(campo,i,campo[i])) return 0;
    v[i+1]=campo[i];
  }
  chsc_reter(APF_UFI_INSCR,v,15);
  const final_t* f=final_of(APF_UFI_INSCR);
  return f && f->n==15 && !memcmp(f->club,v,sizeof v)?14:0;
}

static int apf_ufi_campo(int ano,unsigned grupo,uint32_t* campo)
{
  uint32_t v[15];
  if (fl26_swiss_kept_table(APF_UFI_INSCR,365,v,15)!=15 || v[0]!=(uint32_t)ano) return 0;
  unsigned p=1;
  for (unsigned i=0;i<grupo;i++)p+=apf_nb_larguras[i];
  for (unsigned i=0;i<apf_nb_larguras[grupo];i++)campo[i]=canon_club(v[p+i]<<14);
  return 1;
}
