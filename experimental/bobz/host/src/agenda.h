static void co_agendar_desempate(const co_ato_t* a,int hoje,uint32_t x,uint32_t y)
{
  if (!a || !co_opened() || hoje<1) return;
  int dia=MONTH0[a->mes-1]+a->dia-1;
  if (hoje<dia-3 || hoje>=dia ||
      !((a->casa==x>>14 && a->fora==y>>14) || (a->casa==y>>14 && a->fora==x>>14))) return;
  const unsigned char* rec=get_rec(a->rid);
  if (!rec || *(const uint16_t*)rec!=a->rid || *(const uint32_t*)(rec+0x80)!=122 ||
      br_reg_matches(a->rid,a->ano,NULL)) return;
  uint32_t campo[]={a->casa==x>>14?x:y,a->casa==x>>14?y:x};
  const uint8_t fase=a->fase;
  br_new_edition(a->rid,&fase,1,a->ano,"Desempate DIMAYOR");

  if (brreg_schedule_dates(a->rid,fase,campo,1,a->ano,dia,dia,0,dia,"Desempate DIMAYOR",NULL))
    orc_list(a->rid,campo,2);
}

#define CO_RECLASIF 119u
typedef struct {unsigned pts,games,w,d,l,aw,gf,ga,agf,aga;} co_tot_t;
static void co_tot_add(co_tot_t* t,int gf,int ga,int away)
{
  t->games++;t->gf+=gf;t->ga+=ga;
  if (gf>ga) {t->w++;t->pts+=3;t->aw+=away;} else if (gf==ga) {t->d++;t->pts++;} else t->l++;
  if (away) {t->agf+=gf;t->aga+=ga;}
}

static int co_anual_totais(const uint32_t* clubs,unsigned n,int ano,const unsigned char* ms,uint32_t cap,co_tot_t* tot)
{
  memset(tot,0,n*sizeof *tot);
  int fora=0;
  for (uint32_t k=0;ms && k<cap;k++) {
    const unsigned char* m=ms+(size_t)k*MATCH_STRIDE;
    uint16_t reg=*(const uint16_t*)(m+4);
    if (*(const uint16_t*)m==0xffff || (reg!=COL_I && reg!=COL_II) || *(const uint16_t*)(m+8)!=ano ||
        !(m[7]&0x40) || m[6]>=46) continue;
    unsigned h=0,a=0;
    while (h<n && !same_club(clubs[h],*(const uint32_t*)(m+0x14))) h++;
    while (a<n && !same_club(clubs[a],*(const uint32_t*)(m+0x18))) a++;
    if (h==n || a==n) {fora++;continue;}
    int gh=m[0x1c]+m[0x1d],gv=m[0x1f]+m[0x20];
    co_tot_add(tot+h,gh,gv,0);co_tot_add(tot+a,gv,gh,1);
  }
  return fora;
}
static int co_tot_cabe(const co_tot_t* t)
{
  return t->pts<256 && t->games<256 && t->w<64 && t->d<64 && t->l<64 && t->aw<64 && t->gf<4096 && t->ga<4096;
}

static int co_entrada_difere(const unsigned char* e,const co_tot_t* t)
{
  return e[2]!=t->pts || e[3]!=t->games || e[4]!=t->w || e[5]!=t->d || e[6]!=t->l ||
         *(const uint32_t*)(e+8)!=t->gf || *(const uint32_t*)(e+0xc)!=t->ga;
}
static void co_entrada_grava(unsigned char* e,const co_tot_t* t)
{
  e[2]=(uint8_t)t->pts;e[3]=(uint8_t)t->games;e[4]=(uint8_t)t->w;e[5]=(uint8_t)t->d;e[6]=(uint8_t)t->l;e[7]=(uint8_t)t->aw;
  *(uint32_t*)(e+8)=t->gf;*(uint32_t*)(e+0xc)=t->ga;*(uint32_t*)(e+0x10)=t->agf;
}

static int co_linha_difere(const unsigned char* r,const co_tot_t* t)
{
  uint64_t b=0;memcpy(&b,r+9,6);
  return r[8]!=t->pts || r[15]!=t->games || (b&63)!=t->w || ((b>>6)&63)!=t->l || ((b>>12)&63)!=t->d ||
         ((b>>24)&4095)!=t->gf || ((b>>36)&4095)!=t->ga;
}
static void co_linha_grava(unsigned char* r,const co_tot_t* t,uint32_t lugar)
{
  uint64_t b=0;memcpy(&b,r+9,6);
  b=(b&~0xffffffffffffull)|t->w|((uint64_t)t->l<<6)|((uint64_t)t->d<<12)|((uint64_t)t->aw<<18)|
    ((uint64_t)t->gf<<24)|((uint64_t)t->ga<<36);
  memcpy(r+9,&b,6);r[8]=(uint8_t)t->pts;r[15]=(uint8_t)t->games;r[16]=(uint8_t)t->agf;
  memcpy(r+4,&lugar,4);
}
static unsigned char* co_entrada(unsigned char* t,uint16_t reg)
{
  for (int k=0;k<15;k++) {unsigned char* e=t+0x2ec+0x14*k;if (*(const uint16_t*)e==reg) return e;}
  return NULL;
}

static unsigned char* co_entrada_nova(unsigned char* t,uint16_t reg,uint32_t club)
{
  for (int k=0;k<15;k++) {
    unsigned char* e=t+0x2ec+0x14*k;
    if (*(const uint16_t*)e==0xffff) {memset(e,0,0x14);*(uint16_t*)e=reg;return e;}
  }
  for (int k=0;k<15;k++) {
    unsigned char* e=t+0x2ec+0x14*k;
    uint16_t r=*(const uint16_t*)e;
    if (r==CO_RECLASIF || r==COL_I || r==COL_II) continue;
    unsigned char* rec=get_rec(r);
    if (rec && *(const uint16_t*)rec==r) {
      unsigned n=rec_count(rec),i=0;
      while (i<n && i<64 && !same_club(rec_clubs(rec)[i],club)) i++;
      if (i<n && i<64) continue;
    }
    unsigned char* tb=((table_fn)(uintptr_t)(g_base+TABLE_RVA))(r);
    unsigned rows=tb?*(const uint32_t*)(tb+0x3c0):0,i=0;
    while (i<rows && i<48 && !same_club(*(const uint32_t*)(tb+i*20),club)) i++;
    if (i<rows && i<48) continue;
    logf("fl26swiss: CAMP-REG-02 -- club %08x: no free running total; reg %u's (not listed, not in its table) freed for reg %u",
         club,(unsigned)r,(unsigned)reg);
    memset(e,0,0x14);*(uint16_t*)e=reg;
    return e;
  }
  return NULL;
}
static int co_anual_dia=-1;
static void co_anual_tick(int ano,int hoje)
{
  if (ano*400+hoje==co_anual_dia || !co_opened()) return;
  unsigned char* rec=get_rec(CO_RECLASIF);
  unsigned char* blk=(unsigned char*)br_blk();
  uint32_t cap=0;
  const unsigned char* ms=br_matches(&cap);
  if (!rec || !blk || !ms || rec_count(rec)!=20 || *(const uint16_t*)(rec+0x2fc)!=ano) return;
  co_anual_dia=ano*400+hoje;
  const uint32_t* clubs=rec_clubs(rec);
  co_tot_t tot[20];
  int fora=co_anual_totais(clubs,20,ano,ms,cap,tot);
  static int dito=-1;
  if (fora) {
    if (dito!=ano) {dito=ano;logf("fl26swiss: CAMP-REG-02 -- reg 119 (%d): %d match(es) of 168/169 with a club not listed; left to the game",ano,fora);}
    return;
  }
  for (unsigned i=0;i<20;i++) if (!co_tot_cabe(tot+i)) return;
  int ent=0,sem=0;uint32_t ex=0;unsigned exa=0,exn=0;
  for (unsigned i=0;i<20;i++) {
    unsigned char* t=((unsigned char* (*)(unsigned char*,uint64_t))(uintptr_t)(g_base+BR_CLUBREC_RVA))(blk,clubs[i]);
    if (!t || (*(const uint32_t*)t>>14)!=(clubs[i]>>14)) {sem++;continue;}
    unsigned char* e=co_entrada(t,CO_RECLASIF);
    unsigned antes=e?e[3]:0;
    if (!e && !tot[i].games) continue;
    if (!e && !(e=co_entrada_nova(t,CO_RECLASIF,clubs[i]))) {
      sem++;
      logf("fl26swiss: CAMP-REG-02 -- reg 119 (%d): club %08x has no running total of 119 and no entry to give it (%u %u %u %u %u ...)",
           ano,clubs[i],*(const uint16_t*)(t+0x2ec),*(const uint16_t*)(t+0x300),*(const uint16_t*)(t+0x314),
           *(const uint16_t*)(t+0x328),*(const uint16_t*)(t+0x33c));
      continue;
    }
    if (!co_entrada_difere(e,tot+i)) continue;
    if (!ent++) {ex=clubs[i];exa=antes;exn=tot[i].games;}
    co_entrada_grava(e,tot+i);
  }

  unsigned char* tb=((table_fn)(uintptr_t)(g_base+TABLE_RVA))(CO_RECLASIF);
  int lin=0;
  if (tb && *(const uint32_t*)(tb+0x3c0)==20) {
    unsigned char orig[20][20];int de[20];unsigned visto=0;
    for (unsigned r=0;r<20;r++) {
      memcpy(orig[r],tb+r*20,20);
      unsigned i=0;while (i<20 && !same_club(*(const uint32_t*)orig[r],clubs[i])) i++;
      if (i==20 || (visto>>i)&1) {de[0]=-1;break;}
      visto|=1u<<i;de[r]=(int)i;
      lin+=co_linha_difere(orig[r],tot+i);
    }
    if (de[0]>=0 && lin) {
      co_row_t ord[20];
      for (unsigned r=0;r<20;r++) {
        const co_tot_t* t=tot+de[r];
        ord[r]=(co_row_t){.club=r,.points=(int)t->pts,.gf=(int)t->gf,.ga=(int)t->ga,.away_gf=(int)t->agf,
                          .away_ga=(int)t->aga,.games=(int)t->games,.wins=(int)t->w,.last=20-r};
      }
      qsort(ord,20,sizeof *ord,co_cmp);
      for (unsigned j=0;j<20;j++) {
        unsigned r=ord[j].club;
        memcpy(tb+j*20,orig[r],20);
        co_linha_grava(tb+j*20,tot+de[r],j+1);
      }
    } else lin=0;
  }
  if (ent || lin || sem)
    logf("fl26swiss: CAMP-REG-02 -- reg 119 (%d, day %d): %d running total(s) and %d table row(s) set from the 168+169 matches, %d club(s) without a record/entry (first %08x: %u -> %u games)",
         ano,hoje,ent,lin,sem,ex,exa,exn);
}

#define TV_GATE_RVA 0x15484b0
typedef unsigned char (*tv_gate_fn)(uint64_t reg);
static uint8_t tv_gate_c[65536];
static uint16_t tv_pai_c[65536];
static int tv_cache_ano=-1;
static int tv_tem_tabela(uint16_t reg)
{
  if (!tv_gate_c[reg]) tv_gate_c[reg]=((tv_gate_fn)(uintptr_t)(g_base+TV_GATE_RVA))(reg)?2:1;
  return tv_gate_c[reg]==2;
}
static uint16_t tv_pai(uint16_t reg)
{
  if (!tv_pai_c[reg]) {
    const unsigned char* r=get_rec(reg);
    uint16_t p=r?*(const uint16_t*)(r+0x76):0xffff;
    tv_pai_c[reg]=p && p!=reg?p:0xffff;
  }
  return tv_pai_c[reg];
}

static uint64_t tv_fut[1<<19];
static uint8_t tv_and[8192];
static int tv_nfut=-1,tv_vivas=0,tv_futuras=0;
static uint64_t tv_fut_chave(uint32_t club,uint16_t reg)
{
  return (uint64_t)((club>>14)?(club>>14):0x40000u|(club&0x3fff))<<16|reg;
}
static int tv_fut_cmp(const void* a,const void* b)
{
  uint64_t x=*(const uint64_t*)a,y=*(const uint64_t*)b;
  return (x>y)-(x<y);
}
static void tv_fut_monta(const unsigned char* ms,uint32_t cap,int ano)
{
  int n=0;
  memset(tv_and,0,sizeof tv_and);
  for (uint32_t k=0;k<cap;k++) {
    const unsigned char* m=ms+(size_t)k*MATCH_STRIDE;
    uint16_t r=*(const uint16_t*)(m+4),y=*(const uint16_t*)(m+8);
    if (*(const uint16_t*)m==0xffff || r==0xffff || (y!=0xffff && y<ano)) continue;
    uint16_t p=tv_pai(r);
    if (y==ano) {tv_and[r>>3]|=(uint8_t)(1u<<(r&7));if (p!=0xffff) tv_and[p>>3]|=(uint8_t)(1u<<(p&7));}
    if (m[7]&0x40) continue;
    for (int s=0;s<2;s++) {
      uint32_t c=*(const uint32_t*)(m+0x14+4*s);
      if (n+2>(int)(sizeof tv_fut/sizeof *tv_fut)) {tv_nfut=-2;return;}
      tv_fut[n++]=tv_fut_chave(c,r);
      if (p!=0xffff) tv_fut[n++]=tv_fut_chave(c,p);
    }
  }
  qsort(tv_fut,(size_t)n,sizeof *tv_fut,tv_fut_cmp);
  tv_nfut=n;
}
static int tv_lista(uint16_t r,uint32_t club)
{
  unsigned char* rec=get_rec(r);
  unsigned n=rec?rec_count(rec):0;
  for (unsigned i=0;i<n && i<64;i++) if (same_club(rec_clubs(rec)[i],club)) return 1;
  return 0;
}

static unsigned char* tv_vaga(unsigned char* t,uint32_t club,const unsigned char* ms,uint32_t cap,int ano,uint16_t* de)
{
  unsigned char* melhor=0;int mr=0;
  for (int k=0;k<15;k++) {unsigned char* e=t+0x2ec+0x14*k;if (*(const uint16_t*)e==0xffff) {*de=0xffff;return e;}}
  if (tv_nfut==-1) tv_fut_monta(ms,cap,ano);
  if (tv_nfut<0) return NULL;
  for (int k=0;k<15;k++) {
    unsigned char* e=t+0x2ec+0x14*k;
    uint16_t r=*(const uint16_t*)e;
    if (tv_tem_tabela(r)) continue;
    uint64_t ch=tv_fut_chave(club,r);
    int fut=bsearch(&ch,tv_fut,(size_t)tv_nfut,sizeof ch,tv_fut_cmp)!=NULL;
    if (fut && (tv_and[r>>3]>>(r&7)&1)) {tv_vivas++;continue;}
    int rk=1+tv_lista(r,club)+2*fut;
    if (!melhor || rk<mr || (rk==mr && e[3]<melhor[3])) {melhor=e;mr=rk;}
  }
  if (melhor) {*de=*(const uint16_t*)melhor;tv_futuras+=mr>2;}
  return melhor;
}
typedef struct {uint32_t club;uint16_t reg;unsigned char* e;co_tot_t t;} tv_vazio_t;
#define TV_MAXV 256
static int tv_dia=-1;
static void tv_vagas_tick(int ano,int hoje)
{
  if (ano*400+hoje==tv_dia) return;
  uint32_t cap=0;
  const unsigned char* ms=br_matches(&cap);
  unsigned char* blk=(unsigned char*)br_blk();
  if (!ms || !blk) return;
  tv_dia=ano*400+hoje;
  tv_nfut=-1;tv_vivas=0;tv_futuras=0;
  if (ano!=tv_cache_ano) {tv_cache_ano=ano;memset(tv_gate_c,0,sizeof tv_gate_c);memset(tv_pai_c,0,sizeof tv_pai_c);}
  static uint8_t visto[8192];
  static uint16_t regs[4096];
  int nr=0;
  memset(visto,0,sizeof visto);
  for (uint32_t k=0;k<cap;k++) {
    const unsigned char* m=ms+(size_t)k*MATCH_STRIDE;
    uint16_t r=*(const uint16_t*)(m+4);
    if (*(const uint16_t*)m==0xffff || (m[7]&0x40) || *(const uint16_t*)(m+8)!=ano || r==0xffff || (visto[r>>3]>>(r&7)&1)) continue;
    visto[r>>3]|=(uint8_t)(1u<<(r&7));
    if (nr<4096) regs[nr++]=r;
  }
  for (int i=0,n=nr;i<n;i++) {
    uint16_t p=tv_pai(regs[i]);
    if (p!=0xffff && !(visto[p>>3]>>(p&7)&1) && nr<4096) {visto[p>>3]|=(uint8_t)(1u<<(p&7));regs[nr++]=p;}
  }
  static tv_vazio_t v[TV_MAXV];
  int nv=0,livres=0,tomadas=0,sem=0;uint16_t sem_reg=0;uint32_t sem_club=0;
  for (int i=0;i<nr && nv<TV_MAXV;i++) {
    uint16_t R=regs[i];
    if (R==CO_RECLASIF || !tv_tem_tabela(R)) continue;
    unsigned char* tb=((table_fn)(uintptr_t)(g_base+TABLE_RVA))(R);
    unsigned rows=tb?*(const uint32_t*)(tb+0x3c0):0;
    if (rows>48) rows=48;
    for (unsigned j=0;j<rows && nv<TV_MAXV;j++) {
      uint32_t h=*(const uint32_t*)(tb+j*20);
      unsigned char* t=((unsigned char* (*)(unsigned char*,uint64_t))(uintptr_t)(g_base+BR_CLUBREC_RVA))(blk,h);
      if (!t || (*(const uint32_t*)t>>14)!=(h>>14) || co_entrada(t,R)) continue;
      uint16_t de=0xffff;
      unsigned char* e=tv_vaga(t,h,ms,cap,ano,&de);
      if (!e) {if (!sem++) {sem_reg=R;sem_club=h;} continue;}
      if (de==0xffff) livres++; else tomadas++;
      memset(e,0,0x14);*(uint16_t*)e=R;
      v[nv++]=(tv_vazio_t){.club=h,.reg=R,.e=e};

      uint16_t p=tv_pai(R);
      unsigned char* pe=p!=0xffff && p!=CO_RECLASIF?co_entrada(t,p):0;
      int ja=0;
      for (int q=0;q<nv && pe;q++) ja|=v[q].e==pe;
      if (pe && !ja && nv<TV_MAXV) v[nv++]=(tv_vazio_t){.club=h,.reg=p,.e=pe};
    }
  }
  if (sem) {
    static int dito=-1;
    if (dito!=ano) {dito=ano;
      logf("fl26swiss: V1L-01 -- %d club(s) in a table with no running total and no entry to give it (first %08x, reg %u; %d kept: a competition under way with the club's matches to play%s): that table is left unsynced",
           sem,sem_club,(unsigned)sem_reg,tv_vivas,tv_nfut==-2?", match map overflowed":"");}
  }
  if (!nv) return;
  memset(visto,0,sizeof visto);
  for (int q=0;q<nv;q++) visto[v[q].reg>>3]|=(uint8_t)(1u<<(v[q].reg&7));
  for (uint32_t k=0;k<cap;k++) {
    const unsigned char* m=ms+(size_t)k*MATCH_STRIDE;
    uint16_t r=*(const uint16_t*)(m+4);
    if (*(const uint16_t*)m==0xffff || !(m[7]&0x40) || *(const uint16_t*)(m+8)!=ano || r==0xffff) continue;
    uint16_t p=tv_pai(r);
    if (!(visto[r>>3]>>(r&7)&1) && (p==0xffff || !(visto[p>>3]>>(p&7)&1))) continue;
    uint32_t hc=*(const uint32_t*)(m+0x14),fc=*(const uint32_t*)(m+0x18);
    int gh=m[0x1c]+m[0x1d],gv=m[0x1f]+m[0x20];
    for (int q=0;q<nv;q++) {
      if (v[q].reg!=r && v[q].reg!=p) continue;
      if (same_club(v[q].club,hc)) co_tot_add(&v[q].t,gh,gv,0);
      else if (same_club(v[q].club,fc)) co_tot_add(&v[q].t,gv,gh,1);
    }
  }
  int gravadas=0;
  for (int q=0;q<nv;q++) if (co_tot_cabe(&v[q].t)) {co_entrada_grava(v[q].e,&v[q].t);gravadas++;}
  logf("fl26swiss: V1L-01 -- %d running total(s) given or redone (%d from a free entry, %d from a reg without a table, %d of them not started with the club's matches to play; %d kept: a competition under way with the club's matches to play), %d set from the year's matches (first %08x reg %u: %u games)",
       nv,livres,tomadas,tv_futuras,tv_vivas,gravadas,v[0].club,(unsigned)v[0].reg,v[0].t.games);
}

static void co_desempates_liga_tick(int ano,int hoje)
{
  co_anual_tick(ano,hoje);
  tv_vagas_tick(ano,hoje);
  for (unsigned reg=COL_I;reg<=COL_II;reg++) {
    const co_ato_t* a=co_ato_para(reg,ano);
    co_row_t rows[20];
    if (!a || hoje<MONTH0[a->mes-1]+a->dia-4 || hoje>=MONTH0[a->mes-1]+a->dia-1 ||
        !co_table(reg,ano,rows)) continue;
    qsort(rows,20,sizeof(*rows),co_cmp);
    if (!co_cmp(rows+7,rows+8) && co_cmp(rows+6,rows+7) && co_cmp(rows+8,rows+9))
      co_agendar_desempate(a,hoje,rows[7].club,rows[8].club);
  }
}

static int co_desempate_opcoes(uint16_t id,const unsigned char* m,int ano)
{
  if (!id || id==UINT16_MAX || !m || *(const uint16_t*)m!=id ||
      *(const uint16_t*)(m+8)!=ano || (m[7]&0x3f)!=0x20) return -1;
  for (unsigned i=0;i<co_atos_n;i++) {
    const co_ato_t* a=co_atos+i;
    if (a->ano==(unsigned)ano && a->rid==*(const uint16_t*)(m+4) && a->fase==m[6] &&
        m[10]==a->mes && m[11]==a->dia && (*(const uint32_t*)(m+0x14)>>14)==a->casa &&
        (*(const uint32_t*)(m+0x18)>>14)==a->fora) return a->prorroga_penaltis;
  }
  return -1;
}
