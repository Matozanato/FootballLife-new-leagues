#define TARIJA_A 63276u
#define TARIJA_B 63277u
#define TARIJA_FECHO 64300u
#define TARIJA_FILIAL 140384u
#define TARIJA_PRINCIPAL 141234u

enum {
  TARIJA_ANO=0, TARIJA_TITULOS, TARIJA_ENTRAM_A=TARIJA_TITULOS+2, TARIJA_ENTRAM_B=TARIJA_ENTRAM_A+2,
  TARIJA_SAEM_B=TARIJA_ENTRAM_B+2, TARIJA_CAMPO_A=TARIJA_SAEM_B+2,
  TARIJA_CAMPO_B=TARIJA_CAMPO_A+16, TARIJA_ITENS=TARIJA_CAMPO_B+10
};
_Static_assert(TARIJA_ITENS<=FINAL_MAX,"O fecho precisa caber no estado existente");

static int tarija_cmp(const void* l,const void* r)
{
  const ch_row *a=l,*b=r;
  if (a->pts!=b->pts) return b->pts-a->pts;
  if (a->gd!=b->gd) return b->gd-a->gd;
  return b->gf-a->gf;
}

static int tarija_tabela(uint16_t rid,int ano,unsigned n,ch_row* linhas)
{
  unsigned char* reg=get_rec(rid);
  if (!reg || rec_count(reg)!=n || br_reg_matches(rid,ano,NULL)!=n*(n-1)) return 0;
  uint32_t ids[16];
  for (unsigned i=0;i<n;i++) {
    ids[i]=rec_clubs(reg)[i]>>14;
    if (!ids[i] || ids[i]==0x3ffffu || ids[i]==TARIJA_PRINCIPAL ||
        (rid==TARIJA_A && ids[i]==TARIJA_FILIAL)) return 0;
    for (unsigned j=0;j<i;j++) if (ids[j]==ids[i]) return 0;
  }
  if (!ch_table(rid,ano,ids,n,linhas,0)) return 0;
  qsort(linhas,n,sizeof *linhas,tarija_cmp);
  return 1;
}

static int tarija_fechar(int ano)
{
  ch_row a[16],b[12];
  if (ano<2026 || !tarija_tabela(TARIJA_A,ano,16,a) || !tarija_tabela(TARIJA_B,ano,12,b)) return 0;
  for (unsigned i=0;i<16;i++) for (unsigned j=0;j<12;j++)
    if (a[i].club==b[j].club) return 0;

  desempate_sorteio(a,16,sizeof *a,tarija_cmp,ano);desempate_sorteio(b,12,sizeof *b,tarija_cmp,ano);

  unsigned aptos[12],n=0;
  for (unsigned i=0;i<10;i++) if (b[i].club!=TARIJA_FILIAL) aptos[n++]=i;
  if (n<3) return 0;
  uint32_t r[TARIJA_ITENS]={(uint32_t)ano,a[0].club,b[0].club};
  for (unsigned i=0;i<14;i++) r[TARIJA_CAMPO_A+i]=a[i].club;
  for (unsigned i=0;i<2;i++) {
    r[TARIJA_CAMPO_A+14+i]=r[TARIJA_ENTRAM_A+i]=b[aptos[i]].club;
    r[TARIJA_CAMPO_B+8+i]=r[TARIJA_ENTRAM_B+i]=a[14+i].club;
    r[TARIJA_SAEM_B+i]=b[10+i].club;
  }
  unsigned j=0;
  for (unsigned i=0;i<10;i++) if (i!=aptos[0] && i!=aptos[1]) r[TARIJA_CAMPO_B+j++]=b[i].club;
  chsc_reter(TARIJA_FECHO,r,TARIJA_ITENS);
  return 1;
}

static int tarija_campos(int ano,const uint32_t admissoes[2],uint32_t a[16],uint32_t b[12],uint32_t simon[8])
{
  uint32_t r[TARIJA_ITENS];
  if (orc_cal_year()!=ano || fl26_swiss_kept_table(TARIJA_FECHO,400,r,TARIJA_ITENS)!=TARIJA_ITENS ||
      r[TARIJA_ANO]!=(uint32_t)(ano-1) || !admissoes[0] || !admissoes[1] || admissoes[0]==admissoes[1]) return 0;
  for (unsigned i=0;i<2;i++) {
    if (admissoes[i]>=0x3ffffu || admissoes[i]==TARIJA_PRINCIPAL || admissoes[i]==TARIJA_FILIAL ||
        admissoes[i]==r[TARIJA_SAEM_B] || admissoes[i]==r[TARIJA_SAEM_B+1]) return 0;
    for (unsigned j=TARIJA_CAMPO_A;j<TARIJA_ITENS;j++) if (admissoes[i]==r[j]) return 0;
  }
  for (unsigned i=0;i<6;i++) if (r[TARIJA_CAMPO_A+i]==141175 || r[TARIJA_CAMPO_A+i]==140953) return 0;
  memcpy(a,r+TARIJA_CAMPO_A,16*sizeof *a);
  memcpy(b,r+TARIJA_CAMPO_B,10*sizeof *b);
  memcpy(b+10,admissoes,2*sizeof *b);
  memcpy(simon,r+TARIJA_CAMPO_A,6*sizeof *simon);

  simon[6]=141175; simon[7]=140953;
  return 1;
}
