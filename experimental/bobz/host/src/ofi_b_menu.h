static const brreg_t ofib_menu={.league=OFIB_GR1,.ngroups=10};

static int ofib_tabelas(void)
{
  int ano=orc_cal_year();
  uint32_t selecao[66],abertura[52];
  if (!ofi_b_abertura(ano,abertura) || !ofib_selecao(ano,abertura,selecao)) return 0;
  for (unsigned i=0;i<10;i++) {
    uint16_t rid=i<5?OFIB_GR1:OFIB_GR2;
    unsigned char* rec=get_rec(rid);
    if (!rec || rec_count(rec)!=20) return 0;
    br_row_t g[4]={0};
    for (unsigned j=0;j<4;j++) {
      uint32_t c=selecao[ofib_series[i*4+j]];
      if (!has_club(rec_clubs(rec),20,c)) return 0;
      g[j].club=c;
    }
    br_count(g,4,&rid,1,ano,0,NULL,0,1);
    ofib_ordenar(g,4,ano);
    for (unsigned j=0;j<4;j++) {
      const br_row_t* r=g+j;
      int e=r->pts-3*r->w;
      br_group_rows[i][j]=(br_screen_row){r->club,j+1,r->played,r->pts,r->w,e,r->played-r->w-e,r->gf,r->gf-r->gd,r->gd};
    }
    br_group_view[i][0]=(unsigned char*)br_group_rows[i];
    br_group_view[i][1]=br_group_view[i][2]=(unsigned char*)(br_group_rows[i]+4);
  }
  return 1;
}
