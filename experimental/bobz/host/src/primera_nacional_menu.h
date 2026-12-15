static const brreg_t na_menu={.league=NA_A,.cup=NA_KO,.ngroups=2,.group_sizes={18,18}};

static int na_menu_tabelas(void)
{
  na_row tab[2][18];
  if (!na_tabela(orc_cal_year(),tab,0)) return 0;
  for (unsigned g=0;g<2;g++) {
    for (unsigned i=0;i<18;i++) {
      co_row_t t=tab[g][i].linha;
      int d=t.points-3*t.wins;
      br_group_rows[g][i]=(br_screen_row){t.club,i+1,t.games,t.points,t.wins,d,t.games-t.wins-d,t.gf,t.ga,t.gf-t.ga};
    }
    br_group_view[g][0]=(unsigned char*)br_group_rows[g];
    br_group_view[g][1]=br_group_view[g][2]=(unsigned char*)(br_group_rows[g]+18);
  }
  return 1;
}
