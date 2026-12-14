static int co_plan(uint16_t reg, tcup_t* out)
{
  int copa=reg==126, half=reg==531 || reg==533 || reg==535;
  if (reg==530) {
    const tcup_t* liga=tc_of(reg);
    if (!liga || liga->nt!=7 || liga->nr!=3) return 0;
    *out=*liga;
    for(int i=0;i<3;i++) {
      out->day[i][0]=62+10*i; out->day[i][1]=67+10*i; out->made[i]=-1;
    }
    return 8;
  }
  if (!copa && !half && reg!=539) return 0;
  const tcup_t* first=tc_of(copa?539:reg);
  const tcup_t* last=tc_of(copa?126:reg+1);
  if (!first || first->nr!=(half?6:5) || first->nt!=(half?24:40)) return 0;
  *out=*first;
  out->reg=reg;
  out->fill=0;
  if (reg!=539) {
    if (!last || last->nr!=(half?1:5) || last->nt!=(half?1:23)) return 0;
    for(int i=0;i<last->nt;i++) {
      tc_tie_t t=last->t[i];
      t.round+=first->nr;
      if ((t.a>>28)==2) t.a+=first->nt;
      if ((t.b>>28)==2) t.b+=first->nt;
      out->t[out->nt++]=t;
    }
    out->nr+=last->nr;
  }
  static const uint8_t kinds[]={0x35,0x34,0x33,0x2e,0x30,0x2d,0x2c,0x2b,0x2a,0x29};
  for(int i=0,day=62;i<out->nr;i++) {
    out->kind[i][0]=kinds[out->nr-1-i];
    out->nch[i]=1;
    out->legs[i]=1+(i>=first->nr);
    out->day[i][0]=day;
    out->day[i][1]=day+5;
    day+=5*out->legs[i];
    out->made[i]=-1;
  }
  return copa?36:half?8:20;
}

__declspec(dllexport) int fl26_swiss_co_dates(uint16_t reg, date_t* out, int cap)
{
  tcup_t c;
  if (!out || !co_plan(reg,&c)) return 0;
  int n=0;
  for(int i=0;i<c.nr;i++) for(int j=0;j<c.legs[i];j++) {
    if(n>=cap) return 0;
    out[n++]=(date_t){c.day[i][j],c.kind[i][0],c.legs[i]==1?2:j};
  }
  return n;
}

__declspec(dllexport) int fl26_swiss_co_tick(uint16_t reg,const uint32_t* clubs,int n,int reset)
{
  if (!g_base || co_reading || !kc_cup_mode()) return 0;
  if (reset) {
    g_gd[6].cyear=0;
    co_frozen=0;
    memset(&co_cup,0,sizeof co_cup);
    if (!clubs || n!=co_plan(reg,&co_cup) || !n) return 0;
    memset(co_field,0,sizeof co_field);
    for(int i=0;i<n;i++) {
      if (!(clubs[i]>>14) || clubs[i]>>14==0x3ffff || has_club(clubs,i,clubs[i])) return 0;
      int at=reg==539?(i<12?8+i:28+i-12):i;
      co_field[at]=clubs[i];
    }
    if (reg==126 || reg==539) {
      memcpy(co_draw,clubs,n*sizeof *clubs);
      co_frozen=cup_draw_order(reg,co_draw,n);
    }
    return 1;
  }
  if (!reg || co_cup.reg!=reg || !get_rec(reg)) return 0;
  int d=today(), y=rc_cal_year();
  if (d<0 || y<1) return 0;
  co_reading=1;
  for(int r=0;r<co_cup.nr;r++) {
    if (co_cup.made[r]==y) continue;
    if (r && d<=co_cup.day[r-1][co_cup.legs[r-1]-1]) break;
    if (tc_fresh(&co_cup,r,y)) { co_cup.made[r]=y; continue; }
    if (d<=co_cup.day[r][0]) tc_make(&co_cup,r,y);
    break;
  }
  co_reading=0;
  return 1;
}

static const char* co_name(uint32_t club)
{
  uint32_t n=0, row=club&0x3fff;
  unsigned char* a=team_array(&n);
  return a && row<n && team_at(a,row)==club ? (const char*)(a+(size_t)row*TEAM_STRIDE+4) : "?";
}

__declspec(dllexport) int fl26_swiss_co_page(int page,char* out,int cap)
{
  if (!g_base || !out || cap<256 || page<0 || page>=10 || co_reading || g_ntg<82) return 0;
  const tg_t* g=&g_tg[72+page];
  int standalone=kc_cup_mode();
  if (standalone && !(co_cup.reg==g->reg || (co_cup.reg==126 && g->reg==539))) return 0;
  if (!get_rec(standalone?co_cup.reg:g->reg)) return 0;
  tgrow_t rows[5];
  co_reading=standalone;
  int n=tg_rows(72+page,rc_cal_year(),rows,5);
  co_reading=0;
  int len=0;
  for(int i=0;i<n;i++) {
    tgrow_t* r=&rows[i];
    int k=snprintf(out+len,cap-len,"%d. %.44s  PJ %d  DG %+d  Pts %d\n",i+1,co_name(r->club),r->pl,r->gf-r->ga,r->pts);
    if (k<0 || k>=cap-len) break;
    len+=k;
  }
  return len;
}

static int tc_cal_year_co_enabled(void) { return tc_of(537)!=0; }
typedef struct { uint32_t team[20]; int pts[20], games, year; } co_year_t;

static void co_average(const co_year_t* season, const co_year_t* history, uint32_t* down)
{
  int pts[20], games[20], order[20];
  for(int i=0;i<20;i++) {
    pts[i]=season->pts[i]; games[i]=season->games;
    for(int h=0;h<2;h++) {
      const co_year_t* prev=history+h;
      if(prev->year!=season->year-1-h || prev->games<38 || prev->games>40) continue;
      for(int j=0;j<20;j++) if(same_club(prev->team[j],season->team[i])) {
        pts[i]+=prev->pts[j]; games[i]+=prev->games; break;
      }
    }
    int j=i;
    while(j && pts[i]*games[order[j-1]]>pts[order[j-1]]*games[i]) {
      order[j]=order[j-1]; j--;
    }
    order[j]=i;
  }
  down[0]=season->team[order[18]];
  down[1]=season->team[order[19]];
}

static co_year_t co_year;
static int co_needs_table(void) { return co_year.year!=rc_cal_year(); }
static void co_reset(void)
{
  g_gd[6].cyear=0;
  memset(&co_year,0,sizeof co_year);
  for(int k=0;k<g_ntc;k++) {
    tcup_t* c=&g_tc[k];
    c->reg_year=c->champ_year=0;
    for(int r=0;r<c->nr;r++) c->made[r]=-1;
  }
}

__declspec(dllexport) int fl26_swiss_co_table(int id,uint32_t* out)
{
  if(!g_base || !out || !tc_of(537) || kc_cup_mode() || (id!=2011 && id!=428) || !get_rec(id)) return 0;
  unsigned char* t=((table_fn)(uintptr_t)(g_base+TABLE_RVA))(id);
  int n=id==2011?16:30;
  if(!t || *(uint32_t*)(t+0x3c0)!=n) return 0;
  ssum_tab_t order={0};
  if(ssum_rows(t,n,&order)!=(id==2011?30:29) || order.n!=n) return 0;
  ssum_order(&order);
  memcpy(out,order.club,n*sizeof(uint32_t));
  return n;
}
static void co_store(const ssum_tab_t* sum,int games)
{
  co_year.year=rc_cal_year();
  co_year.games=games;
  memcpy(co_year.team,sum->club,sizeof co_year.team);
  memcpy(co_year.pts,sum->pts,sizeof co_year.pts);
}

__declspec(dllexport) int fl26_swiss_co_moves(int year,uint32_t* moves)
{
  if(!g_base || !moves || kc_cup_mode() || !tc_of(537) || !tc_of(538) || !ssum_of(119)) return 0;
  uint32_t runner;
  if(!fl26_swiss_tcup_result_y(537,0,year,moves+2,&runner)) return 0;
  if(!runner) {
    if(!fl26_swiss_tcup_result_y(536,0,year,&runner,moves+3)) return 0;
  } else if(!fl26_swiss_tcup_result_y(538,0,year,moves+3,&runner)) return 0;
  if(!moves[2] || !moves[3] || same_club(moves[2],moves[3])) return 0;
  co_year_t history[2]={0};
  char dir[1024], path[1200];
  wchar_t wide[1200];
  int start=concacaf_career_start(game_date());
  unsigned user=state_user()>>14;
  if(!user || user==0x3ffff || !fl26_save_dir(dir,sizeof dir)) {
    if(co_year.year!=year) return 0;
    co_average(&co_year,history,moves); return 1;
  }
  for(int i=0;i<=2;i++) {
    snprintf(path,sizeof path,"%s\\fl27-betplay-%d-%u-%d.bin",dir,start,user,year-i);
    if(!fl26_u2w(path,wide,1200)) return 0;
    co_year_t row;
    FILE* f=_wfopen(wide,L"rb");
    if(f) {
      int ok=fread(&row,sizeof row,1,f)==1 && row.year==year-i && row.games>=38 && row.games<=40;
      fclose(f);
      for(int k=0;ok && k<20;k++) if(row.pts[k]<0 || row.pts[k]>3*row.games) ok=0;
      if(ok && i) history[i-1]=row;
      if(ok && !i && co_year.year!=year) co_year=row;
    }
    if(!i && co_year.year==year) {
      f=_wfopen(wide,L"wb");
      if(f) { fwrite(&co_year,sizeof co_year,1,f); fclose(f); }
    }
  }
  if(co_year.year!=year) return 0;
  co_average(&co_year,history,moves);
  return 1;
}
