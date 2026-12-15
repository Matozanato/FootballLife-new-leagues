#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif
#define PB_TURNO_RID 3407u

typedef struct {
  unsigned ano,inicio,passo,estadio,n,ordem[METRO_MAX];
  int simulado;
} pb_turno_contexto_t;

static pb_turno_contexto_t pb_turno_bancada;

static unsigned pb_turno_pos(const br_row_t* grupo,unsigned n,unsigned clube)
{
  unsigned i=0;
  while(i<n && grupo[i].club>>14!=clube) i++;
  return i;
}

static void pb_turno_total(metro_rank_t* r,metro_score_t ida,metro_score_t volta)
{
  r->points+=(ida.home>ida.away?3:ida.home==ida.away)+(volta.away>volta.home?3:volta.away==volta.home);
  r->difference+=(int)ida.home-(int)ida.away+(int)volta.away-(int)volta.home;
  r->scored+=(int)ida.home+(int)volta.away;
}

static int pb_turno_confrontos(metro_rank_t* ordem,unsigned n,unsigned corte,
                              const metro_score_t originais[METRO_MAX][METRO_MAX])
{
  for(unsigned i=0;i<n;i++){
    unsigned clube=ordem[i].index;
    ordem[i]=(metro_rank_t){.index=clube};
    for(unsigned j=0;j<n;j++){
      unsigned adversario=ordem[j].index;
      if(i==j) continue;
      metro_score_t ida=originais[clube][adversario],volta=originais[adversario][clube];
      if(!ida.played || !volta.played) return 0;
      pb_turno_total(ordem+i,ida,volta);
    }
  }
  qsort(ordem,n,sizeof *ordem,metro_cmp);
  if(metro_cmp(ordem+corte-1,ordem+corte)) return 1;
  unsigned a=corte-1,b=corte+1;
  while(a && !metro_cmp(ordem+a-1,ordem+corte)) a--;
  while(b<n && !metro_cmp(ordem+b,ordem+corte)) b++;
  return b-a<n && pb_turno_confrontos(ordem+a,b-a,corte-a,originais);
}

static int pb_turno_classificar(int ano,const unsigned char* ms,uint32_t cap,const br_row_t* grupo,
                               unsigned n,unsigned corte,int ultima,uint32_t* descem)
{
  const pb_turno_contexto_t a=pb_turno_bancada;
  const unsigned char* rec=get_rec(PB_TURNO_RID);
  if(a.simulado!=1 || !a.estadio || a.ano!=(unsigned)ano || !rec ||
      *(const uint32_t*)(rec+0x80)!=220 || !a.passo || a.passo>=365 ||
      ultima<0 || a.inicio<=(unsigned)ultima || a.inicio>=365) return 0;
  const brgrid_t* grade=NULL;
  for(int i=0;i<brgrid_count;i++) if(brgrid[i].reg==PB_TURNO_RID && brgrid[i].clubs==n) grade=brgrid+i;
  if(!grade || grade->count!=n*(n-1)/2 || grade->rounds!=n-1+n%2 ||
      a.inicio+a.passo*(grade->rounds-1)>=365) return 0;

  uint16_t datas[METRO_MAX][METRO_MAX]={0};
  for(unsigned i=0;i<grade->count;i++){
    const brgrid_pair_t p=grade->pairs[i];
    unsigned h=pb_turno_pos(grupo,n,grade->ids[p.home]),v=pb_turno_pos(grupo,n,grade->ids[p.away]);
    if(h==n || v==n || p.leg || datas[h][v] || datas[v][h]) return 0;
    datas[h][v]=(uint16_t)(1+a.inicio+a.passo*p.md);
  }
  metro_rank_t ordem[METRO_MAX]={0};
  metro_score_t originais[METRO_MAX][METRO_MAX]={0};
  for(unsigned i=0;i<n;i++) ordem[i].index=i;
  unsigned prontos=0;
  for(uint32_t i=0;i<cap;i++){
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    const unsigned rid=*(const uint16_t*)(m+4);
    if(*(const uint16_t*)m==UINT16_MAX || *(const uint16_t*)(m+8)!=ano ||
        (rid!=METRO_LIGA && rid!=PB_TURNO_RID)) continue;
    unsigned h=pb_turno_pos(grupo,n,*(const uint32_t*)(m+0x14)>>14);
    unsigned v=pb_turno_pos(grupo,n,*(const uint32_t*)(m+0x18)>>14);
    if(rid==METRO_LIGA){
      if(h<n && v<n) originais[h][v]=(metro_score_t){1,m[0x1c],m[0x1f]};
      continue;
    }
    if(h==n || v==n || !datas[h][v] || datas[h][v]!=1+pb_descenso_dia(m) ||
        !(m[7]&0x40) || m[6]>=BR_KIND_KO || m[0x1d] || m[0x1e] || m[0x20] || m[0x21]) return 0;
    datas[h][v]=0;prontos++;
    ordem[h].points+=m[0x1c]>m[0x1f]?3:m[0x1c]==m[0x1f];
    ordem[v].points+=m[0x1f]>m[0x1c]?3:m[0x1f]==m[0x1c];
  }
  if(prontos!=grade->count) return 0;
  qsort(ordem,n,sizeof *ordem,metro_cmp);
  if(ordem[corte-1].points==ordem[corte].points){
    unsigned ini=corte-1,fim=corte+1;
    while(ini && ordem[ini-1].points==ordem[corte].points) ini--;
    while(fim<n && ordem[fim].points==ordem[corte].points) fim++;
    if(!pb_turno_confrontos(ordem+ini,fim-ini,corte-ini,originais)) return 0;
  }
  for(unsigned i=corte;i<n;i++) descem[i-corte]=grupo[ordem[i].index].club>>14;
  return 1;
}
