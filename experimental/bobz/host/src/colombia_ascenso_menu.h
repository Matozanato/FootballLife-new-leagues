static const brreg_t cotorneo_menu[2]={
  {.league=COTORNEO_I,.cup=COTORNEO_KO,.ngroups=2,.group_sizes={4,4}},
  {.league=COTORNEO_II,.cup=COTORNEO_KO,.ngroups=2,.group_sizes={4,4}}
};

static int cotorneo_tabelas(unsigned fase)
{
  co_row_t rank[16],linhas[8];uint32_t times[8];
  int ano=orc_cal_year();uint16_t reg=cotorneo_grupos[fase];
  if (!cotorneo_regular(ano,fase,rank) || !cotorneo_campos(ano,fase,rank,times) ||
      !cotorneo_ler(ano,fase,times,rank,linhas,0)) return 0;
  for (unsigned g=0;g<2;g++) {
    br_row_t t[4];
    for (unsigned i=0;i<4;i++) t[i]=(br_row_t){.club=canon_club(linhas[g*4+i].club),.pos=(int)i};
    br_count(t,4,&reg,1,ano,0,NULL,0,1);
    for (unsigned i=0;i<4;i++) {
      br_row_t r=t[i];int dr=r.pts-3*r.w;
      br_group_rows[g][i]=(br_screen_row){r.club,i+1,r.played,r.pts,r.w,dr,r.played-r.w-dr,r.gf,r.gf-r.gd,r.gd};
    }
    br_group_view[g][0]=(unsigned char*)br_group_rows[g];
    br_group_view[g][1]=br_group_view[g][2]=(unsigned char*)(br_group_rows[g]+4);
  }
  return 1;
}
