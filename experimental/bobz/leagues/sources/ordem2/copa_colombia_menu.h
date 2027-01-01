static const brreg_t betcup_menu={.league=BETCUP_G,.cup=BETCUP,.ngroups=4,.group_sizes={5,5,5,5}};

static int betcup_tabelas(void)
{
  int ano=orc_cal_year();
  co_row_t a[20],b[16],grupos[4][5];uint32_t campo[20];
  if (!betcup_ligas(ano,a,b)) return 0;
  betcup_campo(a,b,campo);
  if (!betcup_grupos(ano,campo,grupos,0)) return 0;
  for (unsigned g=0;g<4;g++) {
    uint16_t reg=BETCUP_G;
    br_row_t t[5];
    for (unsigned i=0;i<5;i++) t[i]=(br_row_t){.club=canon_club(grupos[g][i].club),.pos=(int)i};
    br_count(t,5,&reg,1,ano,0,NULL,0,1);
    for (unsigned i=0;i<5;i++) {
      br_row_t r=t[i];int dr=r.pts-3*r.w;
      br_group_rows[g][i]=(br_screen_row){r.club,i+1,r.played,r.pts,r.w,dr,r.played-r.w-dr,r.gf,r.gf-r.gd,r.gd};
    }
    br_group_view[g][0]=(unsigned char*)br_group_rows[g];
    br_group_view[g][1]=br_group_view[g][2]=(unsigned char*)(br_group_rows[g]+5);
  }
  return 1;
}
