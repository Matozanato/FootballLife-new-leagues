typedef struct { uint16_t reg; uint8_t region, count, index[4]; const char* name; } trfa_zone_t;
#include "trfa_edicao.h"
#include "trfa_2027_edicao.h"
static int trfa27_campos(void);
static int trfa27_carregar_grade(void);
static brreg_t trfa_menu={.league=TRFA_FIRST_REG,.ngroups=70};

typedef struct { int p, gd, gf, away; } trfa_metric_t;
typedef struct { br_row_t rows[4]; int gols[4][4]; } trfa_table_t;
typedef struct { uint32_t club; trfa_metric_t m; } trfa_place_t;
static trfa_place_t trfa_placement[70][4];
static uint8_t trfa_sorteio[70];

static trfa_metric_t trfa_metric(const trfa_table_t* table, unsigned team, unsigned mask)
{
  trfa_metric_t m={0};
  for (unsigned i=0;i<4;i++) {
    if (i==team || !(mask&(1u<<i))) continue;
    int hf=table->gols[team][i], ha=table->gols[i][team];

    if (hf>=0) {
      int a=hf>>8,b=hf&255;
      m.p+=a>b?3:a==b; m.gd+=a-b; m.gf+=a;
    }
    if (ha>=0) {
      int a=ha&255,b=ha>>8;
      m.p+=a>b?3:a==b; m.gd+=a-b; m.gf+=a; m.away+=a;
    }
  }
  return m;
}

static unsigned trfa_best(unsigned mask, const int vals[4])
{
  unsigned best=0;
  for (unsigned i=0;i<4;i++) if (mask&(1u<<i)) {
    unsigned j=0;
    if (best) while (!(best&(1u<<j))) j++;
    if (!best || vals[i]>vals[j]) best=1u<<i;
    else if (vals[i]==vals[j]) best|=1u<<i;
  }
  return best;
}

static void trfa_order(const trfa_table_t* table,unsigned teams,unsigned mask,int geral,
                       unsigned ordem[4],unsigned* pos,uint8_t* sorteio)
{
  if (!(mask&(mask-1))) {
    unsigned i=0;while (!(mask&(1u<<i))) i++;
    ordem[(*pos)++]=i;
    return;
  }
  trfa_metric_t metrics[4];
  for (unsigned i=0;i<4;i++) metrics[i]=trfa_metric(table,i,geral?teams:mask);
  for (unsigned k=geral?1:0;k<4;k++) {
    int values[4]={0};
    for (unsigned i=0;i<4;i++) {
      trfa_metric_t m=metrics[i];
      values[i]=(int[]){m.p,m.gd,m.gf,m.away}[k];
    }
    unsigned best=trfa_best(mask,values);
    if (best==mask) continue;
    for (unsigned remaining=mask;remaining;remaining&=~best) {
      best=trfa_best(remaining,values);
      trfa_order(table,teams,best,geral,ordem,pos,sorteio);
    }
    return;
  }
  if (!geral) trfa_order(table,teams,mask,1,ordem,pos,sorteio);
  else {

    *sorteio=1;
    unsigned primeiro=*pos;
    int ano=orc_cal_year();
    for (unsigned i=0;i<4;i++) if (mask&(1u<<i)) {
      unsigned k=(*pos)++;
      for (;k>primeiro && pe2_sorteio(table->rows[i].club,ano)<pe2_sorteio(table->rows[ordem[k-1]].club,ano);k--) ordem[k]=ordem[k-1];
      ordem[k]=i;
    }
  }
}

static void trfa_rank(trfa_table_t* table,unsigned z,unsigned size,br_screen_row* out)
{
  unsigned teams=(1u<<size)-1u, left=teams;
  int points[4]={0};
  for (unsigned i=0;i<size;i++) points[i]=trfa_metric(table,i,teams).p;
  unsigned pos=0, ordem[4];
  trfa_sorteio[z]=0;
  while (left) {
    unsigned tied=trfa_best(left,points);
    left &= ~tied;
    trfa_order(table,teams,tied,0,ordem,&pos,trfa_sorteio+z);
  }
  for (pos=0;pos<size;pos++) {
    unsigned i=ordem[pos];
    br_row_t r=table->rows[i];
    trfa_metric_t m=trfa_metric(table,i,teams);
    trfa_placement[z][pos]=(trfa_place_t){r.club>>14,m};
    int draws=m.p-3*r.w;
    out[pos]=(br_screen_row){r.club,pos+1,r.played,m.p,r.w,draws,
      r.played-r.w-draws,m.gf,m.gf-m.gd,m.gd};
  }
}

static int trfa_field(uint32_t comp)
{
  if (comp!=TRFA_CID) return 0;
  if (orc_cal_year()==2027 && trfa27_campos()) { trfa_menu.ngroups=TRFA27_ZONAS;return 1; }
  trfa_menu.ngroups=70;
  for (unsigned i=0; i<8; i++) {
    unsigned char* r=get_rec(trfa_regs[i]);
    if (!r || *(const uint32_t*)(r+0x80)!=comp || rec_count(r)!=trfa_sizes[i]) return 0;
  }
  return 1;
}

static int trfa_read(trfa_table_t* tabelas,const trfa_zone_t* zonas,unsigned n,int ano)
{
  uint16_t handles[1u<<14]={0};
  for (unsigned z=0;z<n;z++) {
    const trfa_zone_t* group=zonas+z;
    unsigned char* rec=get_rec(group->reg);
    if (!rec) return 0;
    const uint32_t* field=rec_clubs(rec);
    const brgrid_t* grade=NULL;
    for (int k=0;k<brgrid_count;k++) if (brgrid[k].reg==group->reg && brgrid[k].clubs==rec_count(rec)) {
      grade=&brgrid[k]; break;
    }
    unsigned slots[BRGRID_CLUBS];
    if (!grade || !brgrid_slots(grade,field,slots)) return 0;
    trfa_table_t* tabela=tabelas+z;
    for (unsigned i=0;i<group->count;i++) {
      if (group->index[i]>=grade->clubs) return 0;
      uint32_t handle=field[slots[group->index[i]]],id=handle>>14;
      if (!id || handles[id&16383]) return 0;
      handles[id&16383]=1u+4u*z+i;
      tabela->rows[i].club=handle;
      for (unsigned j=0;j<4;j++) tabela->gols[i][j]=-1;
    }
  }
  unsigned cap=0;
  unsigned char* partidas=br_matches(&cap);
  for (unsigned j=0;partidas && j<cap;j++) {
    const unsigned char* m=partidas+(size_t)j*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || !(m[7]&0x40) || *(const uint16_t*)(m+8)!=ano) continue;
    uint32_t home=*(const uint32_t*)(m+0x14),away=*(const uint32_t*)(m+0x18);
    unsigned a=handles[(home>>14)&16383],b=handles[(away>>14)&16383];
    if (!a || !b || (a-1)/4!=(b-1)/4) continue;
    unsigned z=(a-1)/4, h=(a-1)%4, v=(b-1)%4;
    if (*(const uint16_t*)(m+4)!=zonas[z].reg || h==v) continue;
    trfa_table_t* t=tabelas+z;
    if (!same_club(t->rows[h].club,home) || !same_club(t->rows[v].club,away)) continue;
    if (t->gols[h][v]>=0) continue;
    unsigned x=m[0x1c],y=m[0x1f];
    t->gols[h][v]=(x<<8)|y;
    t->rows[h].w+=x>y;
    t->rows[v].w+=y>x;
    t->rows[h].played++;
    t->rows[v].played++;
  }
  return 1;
}

static int trfa_tables(void)
{
  trfa_table_t tabelas[70]={0};
  int ano=orc_cal_year();
  int proj=ano==2027 && trfa27_campos();
  unsigned n_zonas=proj?TRFA27_ZONAS:70;
  const trfa_zone_t* zonas=proj?trfa27_zonas:trfa_zones;
  if (proj && !trfa27_carregar_grade()) return 0;
  if (!trfa_read(tabelas,zonas,n_zonas,ano)) return 0;
  for (unsigned z=0;z<n_zonas;z++) {
    unsigned n=zonas[z].count;
    trfa_rank(tabelas+z,z,n,br_group_rows[z]);
    br_group_view[z][0]=(unsigned char*)br_group_rows[z];
    br_group_view[z][1]=br_group_view[z][2]=(unsigned char*)(br_group_rows[z]+n);
  }
  return 1;
}

typedef struct { uint8_t menor,maior,pos,direto,previa; } trfa_rule_t;
#define TRFA_ALL 255
static const trfa_rule_t trfa_regras[8][4]={
  {{2,4,0,0,TRFA_ALL},{2,4,1,0,TRFA_ALL}},
  {{2,4,0,0,TRFA_ALL},{3,4,1,0,TRFA_ALL},{4,4,2,0,1}},
  {{2,4,0,0,TRFA_ALL},{2,4,1,0,TRFA_ALL},{4,4,2,0,2}},
  {{2,4,0,TRFA_ALL,0},{4,4,1,1,TRFA_ALL},{3,3,1,0,5}},
  {{4,4,0,TRFA_ALL,0},{3,3,0,0,TRFA_ALL},{3,4,1,0,TRFA_ALL}},
  {{2,4,0,TRFA_ALL,0},{4,4,1,1,TRFA_ALL},{3,3,1,0,2}},
  {{4,4,0,TRFA_ALL,0},{4,4,1,0,TRFA_ALL},{3,3,0,2,TRFA_ALL},{3,3,1,0,3}},
  {{4,4,0,TRFA_ALL,0},{4,4,1,TRFA_ALL,0},{3,3,0,0,TRFA_ALL},{3,3,1,0,5}}
};
#undef TRFA_ALL

static int trfa_compare(const trfa_place_t* a,const trfa_place_t* b)
{
  if (a->m.p!=b->m.p) return a->m.p-b->m.p;
  if (a->m.gd!=b->m.gd) return a->m.gd-b->m.gd;
  if (a->m.gf!=b->m.gf) return a->m.gf-b->m.gf;
  return a->m.away-b->m.away;
}

static int trfa_compare_sorteio(const trfa_place_t* a,const trfa_place_t* b,int ano)
{
  int c=trfa_compare(a,b);
  if (c) return c;
  unsigned x=pe2_sorteio(a->club<<14,ano),y=pe2_sorteio(b->club<<14,ano);
  return x<y?1:x>y?-1:0;
}
static void trfa_log_sorteio(int ano,unsigned i,const char* onde)
{
  static int dito[80];
  if (i>=80 || dito[i]==ano) return;
  dito[i]=ano;
  logf("fl26swiss: TRFA %d, %s -- igualdade total: ordem por sorteio, o último critério (G-35)",ano,onde);
}

__declspec(dllexport) int fl26_swiss_trfa_classify(int year,unsigned region,unsigned round,
                                                 uint32_t* out,int cap)
{
  static const uint8_t expected[8][2]={{16,0},{16,0},{16,0},{8,12},{8,4},{8,12},{8,4},{12,10}};
  if (year!=orc_cal_year() || region>=8 || round<2 || round>3 || !out ||
      cap<expected[region][round-2] || !trfa_field(TRFA_CID) || !trfa_tables()) return -1;
  uint32_t tentativos[16];
  unsigned filled=0;
  for (unsigned k=0;k<4 && trfa_regras[region][k].menor;k++) {
    trfa_rule_t r=trfa_regras[region][k];
    trfa_place_t lista[70];
    unsigned n=0;
    for (unsigned z=0;z<70;z++) {
      const trfa_zone_t* zona=trfa_zones+z;
      if (zona->region!=region) continue;
      if (br_group_rows[z][0].played!=2*(zona->count-1)) return -1;
      if (trfa_sorteio[z]) trfa_log_sorteio(year,z,zona->name);
      if (zona->count<r.menor || zona->count>r.maior) continue;
      lista[n++]=trfa_placement[z][r.pos];
    }
    unsigned direto=r.direto<n?r.direto:n, previa=r.previa<n-direto?r.previa:n-direto;
    for (unsigned i=1;i<n;i++) for (unsigned j=i;j>0 && trfa_compare_sorteio(lista+j,lista+j-1,year)>0;j--) {
      trfa_place_t tmp=lista[j]; lista[j]=lista[j-1]; lista[j-1]=tmp;
    }
    unsigned total=direto+previa;

    if ((direto && direto<total && !trfa_compare(lista+direto-1,lista+direto)) ||
        (total && total<n && !trfa_compare(lista+total-1,lista+total))) trfa_log_sorteio(year,70+region,"corte entre zonas");
    unsigned inicio=round==2?direto:0, fim=round==2?total:direto;
    for (unsigned i=inicio;i<fim;i++) {
      if (filled>=16) return -1;
      tentativos[filled++]=lista[i].club;
    }
  }
  if (filled!=expected[region][round-2]) return -1;
  memcpy(out,tentativos,filled*sizeof *out);
  return (int)filled;
}
