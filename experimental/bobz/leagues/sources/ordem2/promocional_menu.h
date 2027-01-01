static brreg_t pa_menu={.league=PA_A,.ngroups=2};

static int pa_paginas(int ano)
{
  for (unsigned z=0;z<2;z++) {
    uint16_t rid=z?PA_B:PA_A;
    unsigned char* r=get_rec(rid);
    unsigned n=r?rec_count(r):0;
    if (n<7 || n>9) return 0;
    fa_row t[10];
    if (pa_tabela(rid,ano,t)) {
      for (unsigned i=0;i<n;i++) {
        co_row_t a=t[i].placar;int draws=a.points-3*a.wins;
        br_group_rows[z][i]=(br_screen_row){a.club,i+1,a.games,a.points,a.wins,draws,
                                          a.games-a.wins-draws,a.gf,a.ga,a.gf-a.ga};
      }
    } else {
      br_row_t a[9];
      for (unsigned i=0;i<n;i++) a[i]=(br_row_t){.club=rec_clubs(r)[i],.pos=i};
      br_count(a,n,&rid,1,ano,0,NULL,0,1);br_sort(a,n);
      for (unsigned i=0;i<n;i++) {
        int draws=a[i].pts-3*a[i].w;
        br_group_rows[z][i]=(br_screen_row){a[i].club,i+1,a[i].played,a[i].pts,a[i].w,draws,
                                          a[i].played-a[i].w-draws,a[i].gf,a[i].gf-a[i].gd,a[i].gd};
      }
    }
    br_group_view[z][0]=(unsigned char*)br_group_rows[z];
    br_group_view[z][1]=br_group_view[z][2]=(unsigned char*)(br_group_rows[z]+n);
  }
  return 1;
}
