static const brreg_t anfa_menu={.league=ANFA_B,.cup=ANFA_B_TITULO,.ngroups=2,.group_sizes={14,14}};

static int anfa_ve_tabelas(void)
{
  uint32_t times[2][14];uint16_t reg=ANFA_B;
  if (!anfa_b_campos(times)) return 0;
  for (unsigned g=0;g<2;g++) {
    br_row_t t[14];
    for (unsigned i=0;i<14;i++) t[i]=(br_row_t){.club=canon_club(times[g][i]<<14),.pos=(int)i};
    br_count(t,14,&reg,1,orc_cal_year(),0,NULL,0,1);
    for (unsigned i=1;i<14;i++) for (unsigned j=i;j;j--) {
      const br_row_t *a=t+j,*b=t+j-1;
      ch_row x={.pts=a->pts,.w=a->w,.gd=a->gd,.gf=a->gf},y={.pts=b->pts,.w=b->w,.gd=b->gd,.gf=b->gf};
      if (anfa_cmp_b(&x,&y)>=0) break;
      br_row_t tmp=*a;t[j]=*b;t[j-1]=tmp;
    }
    for (unsigned i=0;i<14;i++) {
      br_row_t r=t[i];int dr=r.pts-3*r.w;
      br_group_rows[g][i]=(br_screen_row){r.club,i+1,r.played,r.pts,r.w,dr,r.played-r.w-dr,r.gf,r.gf-r.gd,r.gd};
    }
    br_group_view[g][0]=(unsigned char*)br_group_rows[g];
    br_group_view[g][1]=br_group_view[g][2]=(unsigned char*)(br_group_rows[g]+14);
  }
  return 1;
}
