#define METRO_LIGA 335
#define METRO_REDUCIDO 1359
#define METRO_CLUBES 22
#define METRO_MAX 24
#define METRO_JOGOS (METRO_CLUBES * (METRO_CLUBES - 1))

typedef struct { unsigned played, home, away; } metro_score_t;
typedef struct { unsigned index; int points, difference, scored; } metro_rank_t;

static int metro_cmp(const void* left, const void* right)
{
  const metro_rank_t *a=left, *b=right;
  if (a->points != b->points) return b->points - a->points;
  if (a->difference != b->difference) return b->difference - a->difference;
  return b->scored - a->scored;
}

static void metro_sorteio(metro_rank_t* rows, unsigned count, unsigned base, const uint32_t* teams, unsigned year)
{
  for (unsigned i=1; i<count; i++)
    for (unsigned j=i; j && pe2_sorteio(teams[rows[j].index],(int)year)<pe2_sorteio(teams[rows[j-1].index],(int)year); j--) {
      metro_rank_t t=rows[j]; rows[j]=rows[j-1]; rows[j-1]=t;
    }
  static unsigned dito;
  if (dito!=year) {
    dito=year;
    logf("fl26swiss: Primera B Metro %u -- %u club(s) level after head-to-head from position %u: order by draw (G-35)",
         year, count, base+1);
  }
}
static int metro_topo_empatado;
static int metro_group(metro_rank_t* rows, unsigned count, unsigned base, int first,
                       const metro_score_t scores[METRO_MAX][METRO_MAX], const uint32_t* teams, unsigned year)
{
  for (unsigned i=0; i<count; i++) {
    unsigned club=rows[i].index;
    rows[i]=(metro_rank_t){.index=club};
    for (unsigned j=0; j<count; j++) {
      unsigned other=rows[j].index;
      if (other==club) continue;
      metro_score_t h=scores[club][other], a=scores[other][club];
      if (h.played!=1 || a.played!=1) return 0;
      rows[i].points+=(h.home>h.away ? 3 : h.home==h.away)+(a.away>a.home ? 3 : a.away==a.home);
      rows[i].scored+=(int)h.home+(int)a.away;
      rows[i].difference+=(int)h.home+(int)a.away-(int)h.away-(int)a.home;
    }
  }
  qsort(rows,count,sizeof(*rows),metro_cmp);

  if (first) metro_topo_empatado = rows[0].points==rows[1].points;
  for (unsigned i=0; i<count && base+i<9; ) {
    unsigned j=i+1;
    while (j<count && !metro_cmp(rows+i,rows+j)) j++;
    if (j>i+1) {
      if (j-i==count) metro_sorteio(rows+i,j-i,base+i,teams,year);
      else if (!metro_group(rows+i,j-i,base+i,0,scores,teams,year)) return 0;
    }
    i=j;
  }
  return 1;
}

static int metro_order(const unsigned char* matches, uint32_t capacity, unsigned year,
                       const uint32_t* teams, unsigned n, br_row_t* order)
{
  if (n<20 || n>METRO_MAX) return 0;
  metro_score_t scores[METRO_MAX][METRO_MAX]={0};
  metro_rank_t rows[METRO_MAX];
  for (unsigned i=0; i<n; i++) {
    if (!(teams[i]>>14) || (teams[i]>>14)==0x3ffffu) return 0;
    for (unsigned j=0; j<i; j++) if (same_club(teams[i],teams[j])) return 0;
    rows[i]=(metro_rank_t){.index=i};
  }
  for (uint32_t i=0; matches && i<capacity; i++) {
    const unsigned char* m=matches+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=METRO_LIGA ||
        *(const uint16_t*)(m+8)!=year) continue;
    if (!(m[7]&0x40)) return 0;
    uint32_t a=*(const uint32_t*)(m+0x14), b=*(const uint32_t*)(m+0x18);
    unsigned x=0,y=0;
    while (x<n && !same_club(a,teams[x])) x++;
    while (y<n && !same_club(b,teams[y])) y++;
    if (x==n || y==n || x==y || scores[x][y].played) return 0;
    scores[x][y]=(metro_score_t){1,m[0x1c],m[0x1f]};
  }
  if (!metro_group(rows,n,0,1,scores,teams,year)) return 0;
  static unsigned dito;
  if (metro_topo_empatado && dito!=year) {
    dito=year;
    logf("fl26swiss: Primera B Metro %u -- 1st and 2nd level on points: the Art. 111 deciding match is not staged; "
         "champion %08x by the Art. 112 order and the draw, %08x to the Reducido (G-35)", year,
         teams[rows[0].index], teams[rows[1].index]);
  }
  for (unsigned i=0; i<n; i++) order[i]=(br_row_t){.club=teams[rows[i].index],.pos=(int)i,.pts=rows[i].points};
  return 1;
}

static int metro_reseed(const br_row_t* ranks, uint32_t* survivors, unsigned count)
{
  uint32_t sorted[BRREG_TIES];
  unsigned n=0;
  for (unsigned r=1; r<=8; r++)
    for (unsigned i=0; i<count; i++)
      if (same_club(ranks[r].club,survivors[i])) {
        if (n && same_club(sorted[n-1],survivors[i])) return 0;
        sorted[n++]=survivors[i];
      }
  if (n!=count) return 0;
  memcpy(survivors,sorted,n*sizeof(*sorted));
  return 1;
}
