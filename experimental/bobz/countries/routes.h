/* Powered by FL ModStudio. Derived from Matozanato and FL Mod Studio contributors
   with BobZ96 competition extensions. See repository LICENSE and LICENSE-MIT.
   Extracted from fl26swiss, abertura_continental, liga1_runtime and three join headers.
   Host callbacks are supplied by the including translation unit. */
#ifndef BOBZ_ROUTES_H
#define BOBZ_ROUTES_H
#ifndef FE_LIBGROUP
#error Define FE_LIBGROUP to the host group regulation ID
#endif
#define FE_MAX 8
#define FE_N   48

typedef struct { uint16_t year, reg, n, named; uint32_t team[FE_N]; uint32_t club[FE_N]; uint8_t said[FE_N]; } fe_t;
static fe_t g_fe[FE_MAX]; static int g_nfe = 0;

__declspec(dllexport) int fl26_swiss_first_entry(const uint32_t* v, int n)
{
  if (!v || n < 3 || n - 2 > FE_N || v[0] < 2000 || v[0] > 2999 || !v[1] || v[1] > 0xffff) return -1;
  int named = 0;
  for (int i = 2; i < n; i++) {
    if (v[i] >= 0x40000) return -1;
    for (int j = 2; j < i; j++) if (v[i] && v[i] == v[j]) return -1;
    named += v[i] != 0;
  }
  if (!named) return -1;
  int k = 0;
  while (k < g_nfe && !(g_fe[k].reg == v[1] && g_fe[k].year == v[0])) k++;
  if (k == FE_MAX) return -1;
  if (k == g_nfe) g_nfe++;
  memset(&g_fe[k], 0, sizeof g_fe[k]);
  g_fe[k].year = (uint16_t)v[0]; g_fe[k].reg = (uint16_t)v[1]; g_fe[k].n = (uint16_t)(n - 2); g_fe[k].named = (uint16_t)named;
  for (int i = 2; i < n; i++) g_fe[k].team[i - 2] = v[i];
  logf("fl26swiss: opening list -- %u reg %u: %d of %d entries named", (unsigned)v[0], (unsigned)v[1], named, n - 2);
  return named;
}
/* the line for reg in this calendar year, 0 when none */
static fe_t* fe_on(uint16_t reg)
{
  if (!g_nfe) return 0;
  int y = orc_cal_year();
  for (int k = 0; k < g_nfe; k++)
    if (g_fe[k].reg == reg && g_fe[k].year == y) return &g_fe[k];
  return 0;
}
/* entry i's club as the leagues hold it (team id << 14 | its row), 0 when not named or not found.
   The value is kept, and checked against the team array each time (a row can move in a season, B312). */
static uint32_t fe_value(fe_t* f, unsigned i)
{
  uint32_t t = f->team[i], c = f->club[i], na = 0;
  if (!t) return 0;
  unsigned char* a = team_array(&na);
  int ok = c && (!a || ((c & 0x3fff) < na && team_at(a, c & 0x3fff) == c));
  if (!ok) {
    c = full_club(t);
    uint32_t v = canon_club(c ? c : t << 14);
    ok = (v >> 14) == t && (a ? (v & 0x3fff) < na && team_at(a, v & 0x3fff) == v : c != 0);
    c = ok ? v : 0;
    f->club[i] = c;
  }
  if (!c && !f->said[i]++)
    logf("fl26swiss: opening list -- reg %u entry %u: team %u is in no league of this career; left to its source",
         (unsigned)f->reg, i + 1, (unsigned)t);
  return c;
}
static uint32_t fe_club(uint16_t reg, unsigned i)
{
  fe_t* f = fe_on(reg);
  return f && i < f->n ? fe_value(f, i) : 0;
}
/* cont_build: the Libertadores direct places this year, in place of the access list's. Returns
   how many went into out (0: no line, the access list stands). */
static unsigned fe_lib_places(uint32_t* out, unsigned cap)
{
  fe_t* f = fe_on(FE_LIBGROUP);
  unsigned m = 0;
  for (unsigned i = 0; f && i < f->n && m < cap; i++) {
    uint32_t c = fe_value(f, i);
    if (c && !has_club(out, m, c)) out[m++] = c;
  }
  return m;
}

static void cont_build(void)
{
  uint32_t used[3 * CONT_MAX]; unsigned nused = 0;

  /* Libertadores/Sudamericana titleholders are reserved before domestic access,
     so the domestic place cascades down its own source instead of duplicating them. */
  uint32_t holder[2] = { 0, 0 };
  lib9_titleholders(holder);
  for (int h = 0; h < 2 && nused < sizeof used / sizeof used[0]; h++)
    if (holder[h] && !has_club(used, nused, holder[h]))
      used[nused++] = holder[h];

  g_ncont[0] = g_ncont[1] = g_ncont[2] = 0;
  /* a first-season opening list names the Libertadores places outright (abertura_continental.h) */
  unsigned fe = fe_lib_places(g_cont[0], CONT_MAX);
  for (unsigned j = 0; j < fe && nused < sizeof used / sizeof used[0]; j++) {
    g_chow[0][j].reg = FE_LIBGROUP; g_chow[0][j].rank = (uint8_t)(j + 1);
    if (!has_club(used, nused, g_cont[0][j])) used[nused++] = g_cont[0][j];
  }
  g_ncont[0] = fe;
  for (size_t i = 0; i < g_naccess; i++) {
    const access_t* a = &g_access[i];
    if (a->comp < LIB || a->comp > AFCL) continue;
    if (fe && a->comp == LIB) continue;
    int k = a->comp - LIB, ft = 0; uint32_t c = 0;
    uint16_t reg = a->reg; int first = a->rank, picked = 0;
    if (!first) {                                   /* cup winner, or the alt league's next place */
      c = cup_winner(reg);
      if (c && has_club(used, nused, c)) c = 0;
      if (!c) { reg = a->alt; first = a->alt ? 1 : FINAL_MAX + 1; }
    }
    for (int rank = first; !c && rank <= FINAL_MAX; rank++) {
      c = access_club_kept(reg, rank, &ft, CONT_KEEP);
      if (!c) break;
      if (!(c >> 14) || has_club(used, nused, c)) { c = 0; continue; }
      picked = rank;
    }
    if (!c || g_ncont[k] >= CONT_MAX || nused >= sizeof used / sizeof used[0]) continue;
    if (a->rank && picked > a->rank)
      logf("fl26swiss: %s access -- source reg %u requested position %u -> position %u (%08x), earlier candidate already taken",
           CONT_NAME[k], (unsigned)a->reg, (unsigned)a->rank, (unsigned)picked, c);
    g_chow[k][g_ncont[k]].reg = a->reg; g_chow[k][g_ncont[k]].rank = a->rank;
    g_cont[k][g_ncont[k]++] = c; used[nused++] = c;
  }
}

typedef struct {uint32_t direto,certificado,semis[4];unsigned n;} pe1_chave;
static int pe1_plano(const br_row_t* anual,uint32_t apertura,uint32_t clausura,pe1_chave* chave)
{
  *chave=(pe1_chave){0};
  if (same_club(apertura,clausura)) {
    if (!same_club(apertura,anual[0].club)) return 0;
    *chave=(pe1_chave){.direto=anual[1].club,.certificado=apertura,
                      .semis={anual[3].club,anual[2].club},.n=1};
    return 1;
  }
  uint32_t fila[4]={anual[0].club,anual[1].club};unsigned n=2;
  for (unsigned i=2;i<8;i++) {
    uint32_t t=anual[i].club;
    if (same_club(t,apertura) || same_club(t,clausura)) fila[n++]=t;
  }
  if (n==2) {
    chave->direto=fila[0];
    chave->semis[0]=fila[1];
  } else if (n==3) {
    unsigned pos=same_club(fila[1],apertura) || same_club(fila[1],clausura);
    chave->direto=fila[pos];chave->semis[0]=fila[2];chave->semis[1]=fila[1-pos];chave->n=1;
  } else {
    chave->semis[0]=fila[3];chave->semis[1]=fila[0];
    chave->semis[2]=fila[2];chave->semis[3]=fila[1];chave->n=2;
  }
  return 1;
}


static int lpf_trocar(uint32_t elite[30],uint32_t nacional[2][18],
                      const uint32_t cai[2],const uint32_t sobe[2],uint32_t saida[4],unsigned zona[2])
{
  if (cai[0]==cai[1] || sobe[0]==sobe[1]) return 0;
  int e[2],b[2];
  for (unsigned i=0;i<2;i++) {
    if (!cai[i] || !sobe[i] || cai[i]==sobe[1-i]) return 0;
    e[i]=club_find(elite,30,cai[i]<<14);
    if (e[i]<0 || club_find(elite,30,sobe[i]<<14)>=0) return 0;
    int a=club_find(nacional[0],18,sobe[i]<<14),z=club_find(nacional[1],18,sobe[i]<<14);
    if ((a<0)==(z<0) || club_find(nacional[0],18,cai[i]<<14)>=0 ||
        club_find(nacional[1],18,cai[i]<<14)>=0) return 0;
    zona[i]=a<0;b[i]=a<0?z:a;
  }
  for (unsigned i=0;i<2;i++) {
    saida[i]=elite[e[i]];saida[2+i]=nacional[zona[i]][b[i]];
    elite[e[i]]=saida[2+i];nacional[zona[i]][b[i]]=saida[i];
  }
  return 2;
}
static int asc_ec_trocar(uint32_t b[12],uint32_t asc[2][24],const uint32_t ids[4],uint32_t mov[4])
{
  for (unsigned i=0;i<4;i++) {
    if (!ids[i] || ids[i]>=0x3ffffu) return 0;
    for (unsigned j=0;j<i;j++) if (ids[i]==ids[j]) return 0;
  }
  int altos[2],baixos[2],grupo[2];
  for (unsigned i=0;i<2;i++) {
    uint32_t sobe=ids[i]<<14,cai=ids[i+2]<<14;
    if (club_find(b,12,sobe)>=0 || club_find(asc[0],24,cai)>=0 || club_find(asc[1],24,cai)>=0) return 0;
    altos[i]=club_find(b,12,cai);
    int a=club_find(asc[0],24,sobe),z=club_find(asc[1],24,sobe);
    if (altos[i]<0 || (a<0)==(z<0)) return 0;
    grupo[i]=a<0;baixos[i]=a<0?z:a;
  }
  for (unsigned i=0;i<2;i++) {
    uint32_t* a=asc[grupo[i]]+baixos[i];
    mov[i]=*a;mov[i+2]=b[altos[i]];
    *a=mov[i+2];b[altos[i]]=mov[i];
  }
  return 2;
}
static int apf_bc_trocar(uint32_t* b,unsigned nb,uint32_t* c,unsigned nc,const uint32_t ids[4],uint32_t mov[4])
{
  if (nb<16 || nb>21 || nc<8 || nc>12) return 0;
  for(unsigned i=0;i<4;i++) {
    if (!ids[i] || ids[i]>=0x3ffffu) return 0;
    for(unsigned j=0;j<i;j++) if(ids[i]==ids[j])return 0;
  }
  int bi[2],ci[2];
  for(unsigned i=0;i<2;i++) {
    uint32_t sobe=ids[i]<<14,cai=ids[i+2]<<14;
    if ((bi[i]=club_find(b,nb,cai))<0 || (ci[i]=club_find(c,nc,sobe))<0 ||
        club_find(b,nb,sobe)>=0 || club_find(c,nc,cai)>=0) return 0;
  }
  for(unsigned i=0;i<2;i++) {
    mov[i]=c[ci[i]];mov[i+2]=b[bi[i]];
    c[ci[i]]=mov[i+2];b[bi[i]]=mov[i];
  }
  return 2;
}
#endif
