static brreg_t asc_ec_menu={.league=ASC_EC_A,.ngroups=8};

static int asc_ec_paginas(int ano)
{
  uint32_t campos[4][24];
  if (!asc_ec_campo(0,ano,campos[0]) || !asc_ec_campo(1,ano,campos[1])) return 0;
  if (asc_ec_menu.ngroups>=12 && !asc_ec_quad(ano,campos[2])) return 0;
  if (asc_ec_menu.ngroups==13 && !asc_ec_final(ano,campos[3])) return 0;
  for (unsigned p=0;p<asc_ec_menu.ngroups;p++) {
    unsigned f=p<12?p/4:3,n=f<2?6:4,g=p%4;
    br_row_t t[6];
    if (!asc_ec_tabela(ASC_EC_A+f,ano,campos[f]+g*n,n,0,t)) return 0;
    for (unsigned i=0;i<n;i++) {
      int empates=t[i].pts-3*t[i].w;
      br_group_rows[p][i]=(br_screen_row){t[i].club,i+1,t[i].played,t[i].pts,t[i].w,empates,
                                        t[i].played-t[i].w-empates,t[i].gf,t[i].gf-t[i].gd,t[i].gd};
    }
    br_group_view[p][0]=(unsigned char*)br_group_rows[p];
    br_group_view[p][1]=br_group_view[p][2]=(unsigned char*)(br_group_rows[p]+n);
  }
  return 1;
}
