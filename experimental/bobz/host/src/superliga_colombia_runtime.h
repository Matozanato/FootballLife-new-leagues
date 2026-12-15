#define COL_SUPER 131u
#define COL_ANUAL 65529u

static int col_super_ativa(void)
{
  const unsigned char* r=get_rec(COL_SUPER);
  return r && *(const uint32_t*)(r+0x80)==124 && cotorneo_ativo();
}

static unsigned col_somar_fase(co_row_t a[20],int ano,uint16_t rid)
{
  const unsigned esperado=rid==COL_QF?14:rid==COL_GROUPS?24:2;
  const uint16_t season=(uint16_t)ano;
  unsigned jogos=0;uint32_t cap;
  const unsigned char* ms=br_matches(&cap);
  for (uint32_t i=0;ms && i<cap;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=rid || *(const uint16_t*)(m+8)!=season) continue;
    if (!(m[7]&0x40) || jogos>=esperado) return 0;
    unsigned h=0,v=0;
    while (h<20 && (a[h].club>>14)!=(*(const uint32_t*)(m+0x14)>>14)) h++;
    while (v<20 && (a[v].club>>14)!=(*(const uint32_t*)(m+0x18)>>14)) v++;
    if (h==20 || v==20 || h==v) return 0;
    co_add(a+h,m[0x1c],m[0x1f],0);co_add(a+v,m[0x1f],m[0x1c],1);jogos++;
  }
  return jogos==esperado;
}

static int col_liga_anual(int ano,uint32_t* out)
{
  uint32_t champ[2];
  if (!chcup_edicao(COL_QF,53,ano,1,1,champ,NULL) || !chcup_edicao(COL_FINAL,53,ano,1,1,champ+1,NULL)) return 0;
  co_row_t a[20],b[20];
  if (!co_table(COL_I,ano,a) || !co_table(COL_II,ano,b)) return 0;
  for (unsigned i=0;i<20;i++) {
    unsigned j=0;while (j<20 && a[i].club>>14!=b[j].club>>14) j++;
    if (j==20) return 0;
    a[i].points+=b[j].points;a[i].gf+=b[j].gf;a[i].ga+=b[j].ga;
    a[i].away_gf+=b[j].away_gf;a[i].away_ga+=b[j].away_ga;
    unsigned seed=(a[i].club>>14)^((unsigned)ano*65537u+COL_I);
    a[i].last=br_verde_sorteio(&seed);
  }
  if (!col_somar_fase(a,ano,COL_QF) || !col_somar_fase(a,ano,COL_GROUPS) || !col_somar_fase(a,ano,COL_FINAL)) return 0;
  qsort(a,20,sizeof *a,co_cmp);
  out[0]=champ[0]>>14;out[1]=champ[1]>>14;
  for (unsigned i=0;i<20;i++) out[i+2]=a[i].club>>14;
  return 1;
}

static int col_super_campo(const uint32_t* fechamento,uint32_t* times)
{
  uint32_t a=fechamento[0],b=fechamento[1];
  if (!a || !b) return 0;
  if (a==b) b=fechamento[2+(fechamento[2]==a)];
  unsigned pa=0,pb=0;
  for (unsigned i=0;i<20;i++) {
    if (fechamento[i+2]==a) pa=i+1;
    if (fechamento[i+2]==b) pb=i+1;
  }
  if (!pa || !pb || pa==pb) return 0;
  times[pa<pb]=canon_club(a<<14);times[pb<pa]=canon_club(b<<14);
  return 1;
}

static void col_super_tick(int ano,int hoje)
{
  if (!col_super_ativa() || ano<2026) return;
  uint32_t res[22],times[2];
  if (hoje>=340 && col_liga_anual(ano,res)) chsc_reter(COL_ANUAL,res,22);
  if (hoje<10 || hoje>32) return;
  if (ano==2026) {
    times[0]=canon_club(141209u<<14);times[1]=canon_club(141387u<<14);
  } else if (fl26_swiss_kept_table(COL_ANUAL,100,res,22)!=22 || !col_super_campo(res,times)) return;
  static const uint16_t datas[][2]={{13,20}};
  chcup_agendar(COL_SUPER,54,ano,hoje,times,1,datas,13,32);
}

static uint32_t col_super_campeao(int ano)
{
  uint32_t campeao;
  return chcup_edicao(COL_SUPER,54,ano,1,1,&campeao,NULL)?campeao:0;
}

__declspec(dllexport) int fl26_swiss_col_liga_fechamento(int ano,uint32_t* out,int cap)
{
  if (!col_super_ativa() || !out || cap<22) return 0;
  if (orc_cal_year()==ano+1) return fl26_swiss_kept_table(COL_ANUAL,100,out,22);
  return orc_cal_year()==ano && col_liga_anual(ano,out)?22:0;
}
