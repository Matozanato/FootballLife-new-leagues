static const brreg_t chcup_menu={.league=CHCUP_MAIN,.cup=CHCUP_MAIN,.ngroups=8,.group_sizes={4,4,4,4,4,4,4,4}};

static int chcup_ve_tabelas(void)
{
  int ano=orc_cal_year();uint32_t cap=0;
  const unsigned char* pool=br_matches(&cap);
  uint32_t clubes[32];
  if (!chcup_abertura(clubes)) return 0;
  for (unsigned h=0;h<2;h++) {
    uint16_t rid=chcup_grupos[h];
    unsigned char* reg=get_rec(rid);
    if (!reg || rec_count(reg)!=16) return 0;
    for (unsigned k=0;k<4;k++) {
      unsigned g=4*h+k;br_row_t t[4];int fora[4]={0};
      for (unsigned i=0;i<4;i++) {
        uint32_t c=clubes[g*4+i];
        if (!has_club(rec_clubs(reg),16,c)) return 0;
        t[i]=(br_row_t){.club=c,.pos=(int)i};
      }
      br_count(t,4,&rid,1,ano,0,NULL,0,1);
      for (uint32_t m=0;pool && m<cap;m++) {
        const unsigned char* p=pool+(size_t)m*MATCH_STRIDE;
        if (*(const uint16_t*)p==0xffff || *(const uint16_t*)(p+4)!=rid ||
            *(const uint16_t*)(p+8)!=ano || !(p[7]&0x40)) continue;
        for (unsigned i=0;i<4;i++) if (same_club(t[i].club,*(const uint32_t*)(p+0x18))) fora[i]+=p[0x1f];
      }
      for (unsigned i=1;i<4;i++) for (unsigned j=i;j && ch3_compara(t+j,t+j-1,fora)<0;j--) {
        br_row_t tmp=t[j];t[j]=t[j-1];t[j-1]=tmp;
      }
      for (unsigned i=0;i<4;i++) {
        br_row_t r=t[i];int empates=r.pts-3*r.w;
        br_group_rows[g][i]=(br_screen_row){r.club,i+1,r.played,r.pts,r.w,empates,
                                            r.played-r.w-empates,r.gf,r.gf-r.gd,r.gd};
      }
      br_group_view[g][0]=(unsigned char*)br_group_rows[g];
      br_group_view[g][1]=br_group_view[g][2]=(unsigned char*)(br_group_rows[g]+4);
    }
  }
  return 1;
}
