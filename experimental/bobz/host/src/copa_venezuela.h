#define VEN_TOP 228u
#define VEN_LOW 346u
#define VEN_GROUP 546u
#define VEN_CUP 20480u

static int ven_config(const brreg_t* c) { return c->league==VEN_GROUP && c->cup==VEN_CUP; }
static int ven_cmp(const void* x,const void* y)
{
  const br_row_t *a=x,*b=y;
  if (a->pts!=b->pts) return b->pts-a->pts;
  if (a->gd!=b->gd) return b->gd-a->gd;
  return b->gf-a->gf;
}

typedef struct {
  int gf[20][20], ga[20][20], away_wins[20];
} ven_scores_t;

typedef struct { br_row_t row; int tie[6]; } ven_rank_t;

static int ven_ties(const void* x,const void* y)
{
  const ven_rank_t *a=x,*b=y;
  for (int j=0;j<6;j++) if (a->tie[j]!=b->tie[j]) return b->tie[j]-a->tie[j];
  return 0;
}

static int ven_order(br_row_t* rows,unsigned n,unsigned required,const ven_scores_t* scores,int twice)
{
  qsort(rows,n,sizeof(*rows),ven_cmp);
  for (unsigned first=0;first<required;) {
    unsigned end=first+1;
    while (end<n && !ven_cmp(rows+first,rows+end)) end++;
    if (end>first+1) {
      ven_rank_t ranks[20]={0};
      for (unsigned i=first;i<end;i++) {
        ven_rank_t* rank=&ranks[i-first];
        rank->row=rows[i];unsigned a=rows[i].pos;
        rank->tie[4]=rows[i].w;rank->tie[5]=scores->away_wins[a];
        for (unsigned j=first;j<end;j++) {
          unsigned b=rows[j].pos;
          for (int away=0;away<2;away++) {
            int gf=away?scores->ga[b][a]:scores->gf[a][b];
            int ga=away?scores->gf[b][a]:scores->ga[a][b];
            if (gf<0) continue;
            rank->tie[0]+=gf>ga?3:gf==ga;
            if (twice) { rank->tie[1]+=gf-ga;rank->tie[2]+=gf;rank->tie[3]+=away?gf:0; }
          }
        }
      }
      qsort(ranks,end-first,sizeof(*ranks),ven_ties);
      desempate_sorteio(ranks,end-first,sizeof *ranks,ven_ties,orc_cal_year());
      for (unsigned i=first;i<end;i++) {
        rows[i]=ranks[i-first].row;
      }
    }
    first=end;
  }
  return 1;
}

static int ven_table(unsigned reg,int year,int turno,br_row_t* rows,unsigned n,ven_scores_t* scores)
{
  unsigned char* rec=get_rec((uint16_t)reg);
  if (!rec || rec_count(rec)!=n) return 0;
  const brgrid_t* grid=NULL;
  for (int i=0;i<brgrid_count;i++) if (brgrid[i].reg==reg && brgrid[i].clubs==n) grid=&brgrid[i];
  unsigned slots[32];
  if (!grid || !brgrid_slots(grid,rec_clubs(rec),slots)) return 0;
  unsigned char needed[32][32]={{0}};
  unsigned remaining=0;
  for (unsigned i=0;i<grid->count;i++) {
    const brgrid_pair_t* p=&grid->pairs[i];
    if ((turno==1 && p->leg) || (turno==2 && !p->leg)) continue;
    needed[slots[p->home]][slots[p->away]]=1;
    remaining++;
  }
  unsigned esperado=reg==226 ? (turno==3 ? 306u : 153u) :
    (!turno && n==7 && (reg==1363 || reg==2387 || reg==3411 || reg==4435)) ? 42u :
    (turno==3 ? 182u : turno ? 91u : n==17 ? 21u : n==8 ? 24u : n==19 ? 54u : 60u);
  if (remaining!=esperado) return 0;
  memset(scores->gf,0xff,sizeof scores->gf);
  memset(scores->ga,0xff,sizeof scores->ga);
  memset(scores->away_wins,0,sizeof scores->away_wins);
  for (unsigned i=0;i<n;i++) rows[i]=(br_row_t){.club=rec_clubs(rec)[i],.pos=(int)i};
  uint32_t cap=0; const unsigned char* mt=br_matches(&cap);
  for (uint32_t k=0;mt && k<cap;k++) {
    const unsigned char* m=mt+(size_t)k*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=reg || *(const uint16_t*)(m+8)!=year) continue;
    unsigned h=0,a=0;
    while (h<n && !same_club(rows[h].club,*(const uint32_t*)(m+0x14))) h++;
    while (a<n && !same_club(rows[a].club,*(const uint32_t*)(m+0x18))) a++;
    if (h==n || a==n || a==h) return 0;
    if (!needed[h][a]) { if (turno==1 || turno==2) continue; return 0; }
    if (needed[h][a]!=1 || !(m[7]&0x40)) return 0;
    needed[h][a]=2;
    remaining--;
    int x=m[0x1c],y=m[0x1f];
    scores->gf[h][a]=x;scores->ga[h][a]=y;
    rows[h].w+=x>y;rows[a].w+=y>x;scores->away_wins[a]+=y>x;
    rows[h].pts+=x>y?3:x==y; rows[a].pts+=y>x?3:x==y;
    rows[h].gd+=x-y; rows[a].gd+=y-x; rows[h].gf+=x; rows[a].gf+=y;
  }
  return !remaining;
}

static int ven_direct(int year,br_row_t* top)
{
  ven_scores_t scores;
  return ven_table(VEN_TOP,year,1,top,14,&scores) && ven_order(top,14,8,&scores,0);
}

static const struct {unsigned id;int lat,lon;} ven_venues[]={
  {156554,14,50},{156555,18,50},{141146,22,50},{156556,26,50},
  {156557,10,53},{156558,14,53},{141135,18,53},{156559,22,53},
  {156560,26,53},{156561,10,56},{156562,14,56},{156563,18,56},
  {140710,22,56},{156564,26,56},{156565,10,59},{156566,14,59},
  {156567,18,59},{156568,22,59},{156569,26,59},{156570,10,62},
  {156571,14,62},{156572,18,62},{156573,22,62},{140809,26,62},
  {156574,10,65},{156575,14,65},{156576,18,65},{156577,22,65}
};

static int ven_field(brreg_t* cfg,int year,int games)
{
  unsigned n=cfg->group_sizes[0];
  uint32_t next[BRREG_GROUPS][BRREG_GROUP_SIZE]={{0}};
  br_row_t top[14];
  unsigned char* low=get_rec(VEN_LOW);
  if (!low || !ven_direct(year,top)) return 0;
  uint32_t available[20]; unsigned count=0;
  for (unsigned i=8;i<14;i++) available[count++]=top[i].club>>14;
  for (unsigned i=0;i<rec_count(low);i++) {
    unsigned id=rec_clubs(low)[i]>>14;
    if (id==141051 || id==140662 || id==141285 || (year==2026 && id==140809)) continue;
    if (!id || id>=0x3ffffu || count==20 || brcup_has(available,count,id)) return 0;
    for (int t=0;t<8;t++) if (top[t].club>>14==id) return 0;
    available[count++]=id;
  }
  if (count!=n) return 0;
  unsigned used=0;
  for (unsigned i=0;i<n;i++) for (unsigned j=0;j<n;j++)
    if (cfg->init_ids[0][i]==available[j]) {next[0][i]=available[j];used|=1u<<j;break;}
  for (unsigned i=0;i<n;i++) if (!next[0][i]) {
    unsigned place=cfg->init_ids[0][i],best=n;
    int min=999999;
    for (unsigned v=0;v<sizeof(ven_venues)/sizeof(ven_venues[0]);v++) if (ven_venues[v].id==place) {
      for (unsigned j=0;j<n;j++) if (!(used&(1u<<j)))
        for (unsigned k=0;k<sizeof(ven_venues)/sizeof(ven_venues[0]);k++) if (available[j]==ven_venues[k].id) {
          int dx=ven_venues[k].lon-ven_venues[v].lon,dy=ven_venues[k].lat-ven_venues[v].lat;
          int distance=dx*dx+dy*dy;
          if (distance<min || (distance==min && best<n && available[j]<available[best])) {min=distance;best=j;}
        }
    }
    if (best==n) return 0;
    used|=1u<<best;next[0][i]=available[best];
  }
  if (games) {
    unsigned char* rec=get_rec(VEN_GROUP);
    if (!rec || rec_count(rec)!=n) return 0;
    for (unsigned i=0;i<n;i++) if (!brcup_has(available,n,rec_clubs(rec)[i]>>14)) return 0;
  }
  return brreg_apply_field(cfg,next);
}

static int ven_seeds(const brreg_t* cfg,int year,br_row_t* seeds)
{
  br_row_t rows[20],top[14],runners[5],winners[5];
  unsigned n=cfg->group_sizes[0];
  ven_scores_t scores;
  if (!ven_table(VEN_GROUP,year,0,rows,n,&scores) || !ven_direct(year,top)) return 0;
  unsigned start=0;
  for (unsigned g=0;g<5;g++) {
    unsigned len=n==19 && !g ? 3u : 4u;
    br_row_t group[4];
    for (unsigned j=0;j<len;j++) {
      unsigned k=0;
      while (k<n && rows[k].club>>14!=cfg->ids[0][start+j]) k++;
      if (k==n) return 0;
      group[j]=rows[k];
    }
    if (!ven_order(group,len,2,&scores,1)) return 0;
    winners[g]=group[0];runners[g]=group[1];start+=len;
  }
  if (!ven_order(runners,5,3,&scores,1)) return 0;
  for (unsigned i=0;i<8;i++) seeds[i]=top[i];
  for (unsigned i=0;i<5;i++) seeds[8+i]=winners[i];
  for (unsigned i=0;i<3;i++) seeds[13+i]=runners[i];
  return 1;
}
