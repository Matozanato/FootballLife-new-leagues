static const brreg_t cperu_menu={.league=CPERU_REG,.ngroups=2};

static int cperu_classificacao(void)
{
  cperu_linha tabela[50];
  if (!cperu_tabela(orc_cal_year(),tabela,0)) return 0;
  for (unsigned g=0;g<2;g++) {
    br_screen_row* pagina=br_group_rows[g];
    for (unsigned i=0;i<25;i++) {
      unsigned p=25*g+i;
      const br_row_t* r=&tabela[p].row;
      int empates=r->pts-3*r->w;
      pagina[i]=(br_screen_row){r->club,p+1,r->played,r->pts,r->w,empates,r->played-r->w-empates,
                               r->gf,r->gf-r->gd,r->gd};
    }
    br_group_view[g][0]=(unsigned char*)pagina;
    br_group_view[g][1]=br_group_view[g][2]=(unsigned char*)(pagina+25);
  }
  return 1;
}
