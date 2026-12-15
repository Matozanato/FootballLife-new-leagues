static const brreg_t tc_menu={.league=TC_REG,.ngroups=4};

static int tc_tabelas(void)
{
  int ano=orc_cal_year(),jan=today()<300;
  if (jan) ano--;
  if (ano<2026) return 0;
  for (unsigned g=0;g<4;g++) {
    br_row_t t[6];
    if (!tc_tabela(g,ano,jan,t)) return 0;
    tc_ordenar(t,tc_larguras[g],0);
    for (unsigned i=0;i<tc_larguras[g];i++) {
      const br_row_t* r=t+i;
      int e=r->pts-3*r->w;
      br_group_rows[g][i]=(br_screen_row){r->club,i+1,r->played,r->pts,r->w,e,r->played-r->w-e,r->gf,r->gf-r->gd,r->gd};
    }
    br_group_view[g][0]=(unsigned char*)br_group_rows[g];
    br_group_view[g][1]=br_group_view[g][2]=(unsigned char*)(br_group_rows[g]+tc_larguras[g]);
  }
  return 1;
}
