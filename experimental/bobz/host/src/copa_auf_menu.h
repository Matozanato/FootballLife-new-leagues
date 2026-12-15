static const brreg_t aucup_menu={.league=AUCUP_G,.cup=AUCUP,.ngroups=6,.group_sizes={4,4,4,4,4,4}};

static int aucup_menu_tabelas(void)
{
  int ano=orc_cal_year();uint32_t t[24];co_row_t g[6][4];
  if (!aucup_campo(ano,t) || !aucup_tabelas(ano,t,g,0)) return 0;
  for (unsigned k=0;k<6;k++) {
    uint16_t reg=AUCUP_G;
    br_row_t z[4];
    for (unsigned i=0;i<4;i++) z[i]=(br_row_t){.club=g[k][i].club,.pos=(int)i};
    br_count(z,4,&reg,1,ano,0,NULL,0,1);
    for (unsigned i=0;i<4;i++) {
      br_row_t r=z[i];int dr=r.pts-3*r.w;
      br_group_rows[k][i]=(br_screen_row){r.club,i+1,r.played,g[k][i].points,r.w,dr,r.played-r.w-dr,r.gf,r.gf-r.gd,r.gd};
    }
    br_group_view[k][0]=(unsigned char*)br_group_rows[k];
    br_group_view[k][1]=br_group_view[k][2]=(unsigned char*)(br_group_rows[k]+4);
  }
  return 1;
}
