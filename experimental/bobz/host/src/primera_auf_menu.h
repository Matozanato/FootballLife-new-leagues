static const brreg_t ur1_menu={.league=UR1_GROUP,.cup=UR1_FINAL,.ngroups=2,.group_sizes={8,8}};

static const brreg_t ur2_menu={.league=UR2_GROUP,.cup=UR2_PLAY,.ngroups=2,.group_sizes={7,7}};

static int ur_auf_menu_tabelas(unsigned rid,unsigned n)
{
  unsigned char* reg=get_rec(rid);
  if (!reg || rec_count(reg)!=2*n) return 0;
  const uint32_t* inscritos=rec_clubs(reg);
  const uint16_t fase=rid;
  int ano=orc_cal_year();
  for (unsigned g=0;g<2;g++) {
    br_row_t linhas[8];
    for (unsigned i=0;i<n;i++) linhas[i]=(br_row_t){.club=inscritos[n*g+i],.pos=(int)i};
    br_count(linhas,n,&fase,1,ano,0,NULL,0,1);
    int desconto[8]={0};
    for (unsigned i=0;i<n;i++) if (rid==UR1_GROUP && ano==2026 && today()>=160 && linhas[i].club>>14==141233) {
      --linhas[i].pts;
      desconto[i]=1;
    }
    for (unsigned i=1;i<n;i++) {
      br_row_t r=linhas[i];unsigned j=i;
      for (;j;j--) {
        br_row_t a=linhas[j-1];
        if (r.pts<a.pts || (r.pts==a.pts && (r.gd<a.gd || (r.gd==a.gd && r.gf<=a.gf)))) break;
        linhas[j]=a;
      }
      linhas[j]=r;
    }
    for (unsigned i=0;i<n;i++) {
      br_row_t r=linhas[i];int dr=r.pts+desconto[r.pos]-3*r.w;
      br_group_rows[g][i]=(br_screen_row){r.club,i+1,r.played,r.pts,r.w,dr,r.played-r.w-dr,r.gf,r.gf-r.gd,r.gd};
    }
    br_group_view[g][0]=(unsigned char*)br_group_rows[g];
    br_group_view[g][1]=br_group_view[g][2]=(unsigned char*)(br_group_rows[g]+n);
  }
  return 1;
}

static int ur1_menu_tabelas(void){return ur_auf_menu_tabelas(UR1_GROUP,8);}
