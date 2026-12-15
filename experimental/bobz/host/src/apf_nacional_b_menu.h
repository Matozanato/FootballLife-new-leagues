static brreg_t apf_nb_menu={.league=APF_NB_BASE,.ngroups=4};

static int apf_nb_paginas(int ano)
{
  for (unsigned g=0;g<apf_nb_menu.ngroups;g++) {
    uint32_t campo[8];br_row_t t[8];unsigned n=apf_nb_larguras[g];uint16_t r=APF_NB_BASE+g;
    if (!(g<4?apf_nb_grupo(g,ano,campo):apf_nb_oito(ano,campo))) return 0;
    for (unsigned i=0;i<n;i++) t[i]=(br_row_t){.club=campo[i],.pos=(int)i};
    br_count(t,n,&r,1,ano,0,NULL,0,1);br_sort(t,n);
    for (unsigned i=0;i<n;i++) {
      int e=t[i].pts-3*t[i].w;
      br_group_rows[g][i]=(br_screen_row){t[i].club,i+1,t[i].played,t[i].pts,t[i].w,e,
                                        t[i].played-t[i].w-e,t[i].gf,t[i].gf-t[i].gd,t[i].gd};
    }
    br_group_view[g][0]=(unsigned char*)br_group_rows[g];
    br_group_view[g][1]=br_group_view[g][2]=(unsigned char*)(br_group_rows[g]+n);
  }
  return 1;
}
