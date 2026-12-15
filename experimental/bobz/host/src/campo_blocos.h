#include "tipo_230.h"
#define CAMPO_MAX 256
#define CAMPO_IDS 32
typedef struct { uint16_t cid, ano, rid, n; uint32_t ids[CAMPO_IDS]; } campo_bloco_t;
static campo_bloco_t g_campo[CAMPO_MAX];
static unsigned g_ncampo;

#define CAMPO_TELA_MAX 8
#define CAMPO_TELA_IDS 64
static struct { uint32_t cid, n; int ano; uint32_t ids[CAMPO_TELA_IDS]; } g_campo_tela[CAMPO_TELA_MAX];
static int g_campo_relista;
static const uint32_t* campo_tela_de(uint32_t cid, uint32_t* n)
{
  for (unsigned k = 0; k < CAMPO_TELA_MAX; k++)
    if (g_campo_tela[k].cid == cid && g_campo_tela[k].n) { *n = g_campo_tela[k].n; return g_campo_tela[k].ids; }
  return 0;
}
#define BR_VIVO_CAMPO_DE campo_tela_de
static void campo_tela(uint32_t cid, int ano, int dia, const uint32_t* ids, unsigned n)
{
  typedef int (*field_fn)(unsigned, unsigned, const uint32_t*, int);
  static field_fn field;
  static int sem_export;
  if (!cid || n > CAMPO_TELA_IDS) return;
  for (unsigned k = 0; k < g_ncampo && dia >= 334; k++) if (g_campo[k].cid == cid && g_campo[k].ano == ano + 1) n = 0;
  unsigned e = CAMPO_TELA_MAX;
  for (unsigned k = 0; k < CAMPO_TELA_MAX && e == CAMPO_TELA_MAX; k++) if (g_campo_tela[k].cid == cid) e = k;
  for (unsigned k = 0; k < CAMPO_TELA_MAX && e == CAMPO_TELA_MAX; k++) if (!g_campo_tela[k].cid) e = k;
  if (e == CAMPO_TELA_MAX) return;
  if (g_campo_tela[e].cid == cid && g_campo_tela[e].ano == ano && g_campo_tela[e].n == n &&
      !memcmp(g_campo_tela[e].ids, ids, n * sizeof *ids)) return;
  if (!field && !sem_export) {
    HMODULE m = GetModuleHandleA("fl26clubs.dll");
    if (m) field = (field_fn)(void*)GetProcAddress(m, "fl26_clubs_field");
    sem_export = !field;
  }
  if (field && field(cid, (unsigned)ano, n ? ids : NULL, (int)n) != (int)n) return;
  g_campo_tela[e].cid = cid; g_campo_tela[e].ano = ano; g_campo_tela[e].n = n;
  if (n) memcpy(g_campo_tela[e].ids, ids, n * sizeof *ids);
  g_campo_relista = 1;
  logf("fl26swiss: HI-CAMPO-COMPLETO -- competition %u: field of %u club(s) for %d on day %d (Team Info and the club's slot)%s",
       cid, n, ano, dia, field ? "" : "; fl26clubs without fl26_clubs_field: Team Info only");
}

__declspec(dllexport) int fl26_swiss_campo_bloco(const uint32_t* v, int n)
{
  if (!v || n < 8 || g_ncampo >= CAMPO_MAX || !v[0] || v[0] > 4095 || v[1] < 2026 || v[1] > 2999 ||
      !v[2] || v[2] > 65534 || !v[3] || v[4] < 2 || v[4] > CAMPO_IDS || v[3] + v[4] - 1 > v[5] ||
      n != (int)v[4] + 6) {

    logf("fl26swiss: ERROR -- campo block refused (cid %u year %u reg %u, %u of %u; %u blocks of %u, %u ids each at most) (C-07)",
         n > 0 ? v[0] : 0u, n > 1 ? v[1] : 0u, n > 2 ? v[2] : 0u, n > 4 ? v[4] : 0u, n > 5 ? v[5] : 0u, g_ncampo, CAMPO_MAX, CAMPO_IDS);
    return 0;
  }
  campo_bloco_t* b = &g_campo[g_ncampo];
  for (unsigned i = 0; i < v[4]; i++) {
    if (!v[6 + i] || v[6 + i] > 0x3ffffu) return 0;
    for (unsigned j = 0; j < i; j++) if (v[6 + j] == v[6 + i]) return 0;
    b->ids[i] = v[6 + i];
  }
  b->cid = (uint16_t)v[0]; b->ano = (uint16_t)v[1]; b->rid = (uint16_t)v[2]; b->n = (uint16_t)v[4];
  g_ncampo++;
  return n;
}

static unsigned campo_inscritos(unsigned char* rec)
{
  const uint32_t* l = rec_clubs(rec);
  unsigned n = 0;
  for (unsigned i = 0; i < 48; i++) n += l[i] && l[i] != 0xffffffffu;
  return n;
}

static void campo_tick(int ano)
{
  reg230_repair();
  int dia = today();
  for (unsigned k = 0; k < g_ncampo; k++) {
    campo_bloco_t* b = &g_campo[k];

    if (b->ano != ano && !(b->ano == ano + 1 && dia >= 334)) continue;
    unsigned char* rec = get_rec(b->rid);
    if (!rec || *(const uint32_t*)(rec + 0x80) != b->cid ||
        (rec_count(rec) < 48 && campo_inscritos(rec) < 48)) continue;
    if (br_reg_matches(b->rid, ano, NULL)) continue;
    uint32_t h[CAMPO_IDS];
    unsigned i = 0;
    for (; i < b->n && (h[i] = br_registered_team(b->ids[i])) >> 14; i++) ;
    if (i < b->n) {
      static int avisado[CAMPO_MAX];
      if (!avisado[k]++) logf("fl26swiss: campo -- reg %u (%u/%u): club %u has no team record; block left to fl26join",
                              (unsigned)b->rid, (unsigned)b->cid, (unsigned)b->ano, (unsigned)b->ids[i]);
      continue;
    }
    orc_list(b->rid, h, b->n);
    g_campo_relista = 1;
    logf("fl26swiss: campo -- reg %u (%u/%u): list of %u (field cut at 48) set to its block of %u on day %d of %d",
         (unsigned)b->rid, (unsigned)b->cid, (unsigned)b->ano, 48u, (unsigned)b->n, dia, ano);
  }
}
