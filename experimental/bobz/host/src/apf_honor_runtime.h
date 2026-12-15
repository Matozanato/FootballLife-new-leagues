#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif
#define APF_HONOR 225u
#define APF_SUPER 542u

static int apf_honor_ativa(void)
{
  unsigned char* r=get_rec(APF_SUPER);
  if (!r || *(const uint32_t*)(r+0x80)!=440) return 0;
  for (int i=0;i<brgrid_count;i++) if (brgrid[i].reg==APF_HONOR && brgrid[i].count==264) return 1;
  return 0;
}

static int apf_honor_tabelas(int ano,co_row_t tab[2][12])
{
  unsigned char* r=get_rec(APF_HONOR);
  if (!r || rec_count(r)!=12) return 0;
  uint32_t cap;
  const unsigned char* m=br_matches(&cap);
  unsigned visitas[2][12]={0};
  for (unsigned f=0;f<2;f++)
    for (unsigned i=0;i<12;i++) tab[f][i]=(co_row_t){.club=rec_clubs(r)[i]};
  for (unsigned i=0;m && i<cap;i++,m+=MATCH_STRIDE) {
    uint16_t id=*(const uint16_t*)m;
    if (id==0xffff || *(const uint16_t*)(m+4)!=APF_HONOR || *(const uint16_t*)(m+8)!=ano || m[6]>=BR_KIND_KO) continue;
    int dia=row_day(m);
    if (dia<0) return 0;
    unsigned f=dia>=181,h=0,a=0;
    while (h<12 && tab[f][h].club>>14!=*(const uint32_t*)(m+0x14)>>14) h++;
    while (a<12 && tab[f][a].club>>14!=*(const uint32_t*)(m+0x18)>>14) a++;
    if (h==12 || a==12 || h==a || !(m[7]&0x40) || (visitas[f][h]&(1u<<a))) return 0;
    visitas[f][h]|=1u<<a;
    co_add(tab[f]+h,m[0x1c],m[0x1f],0);co_add(tab[f]+a,m[0x1f],m[0x1c],1);
  }
  for (unsigned f=0;f<2;f++)
    for (unsigned i=0;i<12;i++) if (tab[f][i].games!=22 || visitas[f][i]!=(4095u^(1u<<i))) return 0;
  return 1;
}

static int apf_super_campo(const co_row_t tab[2][12],uint32_t copa,uint32_t t[2])
{
  if (!(copa>>14)) return 0;
  unsigned c[2]={0,0};

  for (unsigned f=0;f<2;f++)
    for (unsigned i=1;i<12;i++) {
      int d=ur1_cmp(tab[f]+i,tab[f]+c[f]);
      if (d<0 || (!d && pe2_sorteio(tab[f][i].club,0)<pe2_sorteio(tab[f][c[f]].club,0))) c[f]=i;
    }
  t[0]=copa;
  if (c[0]==c[1]) {
    if (copa>>14==tab[0][c[0]].club>>14) return 1;
    t[1]=tab[0][c[0]].club;return 2;
  }
  int a=tab[0][c[0]].points+tab[1][c[0]].points;
  int b=tab[0][c[1]].points+tab[1][c[1]].points;
  if (a==b) b=a+(pe2_sorteio(tab[0][c[1]].club,0)<pe2_sorteio(tab[0][c[0]].club,0)?1:-1);
  unsigned escolhido=c[b>a];
  if (copa>>14==tab[0][escolhido].club>>14) escolhido=c[b<a];
  t[1]=tab[0][escolhido].club;
  return 2;
}

static uint32_t apf_super_campeao(int ano)
{
  uint32_t w,t[2];
  if (chcup_edicao(APF_SUPER,54,ano,1,0,&w,NULL)) return w;
  co_row_t tab[2][12];
  return apf_honor_tabelas(ano,tab) && apf_super_campo(tab,apf_copa_vencedor(ano),t)==1?t[0]:0;
}

static void apf_super_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<343 || !apf_honor_ativa()) return;
  co_row_t tab[2][12];uint32_t t[2],w,l;
  int n=apf_honor_tabelas(ano,tab)?apf_super_campo(tab,apf_copa_vencedor(ano),t):0;
  if (n==1) {
    uint32_t vencedor=t[0]>>14;
    chsc_reter(APF_SUPER,&vencedor,1);
  } else if (n==2) {
    const uint16_t datas[][2]={{346,0}};
    chcup_agendar(APF_SUPER,54,ano,hoje,t,1,datas,346,355);
    if (chcup_edicao(APF_SUPER,54,ano,1,0,&w,&l)) {
      const uint32_t final[]={w>>14,l>>14};
      chsc_reter(APF_SUPER,final,2);
    }
  }
}
