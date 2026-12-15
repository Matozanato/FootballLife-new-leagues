#define BRCUP_REGRAS 32
#define BRCUP_FONTES 8
#define BRCUP_EXCL 8
#define BRCUP_EXATA 1u
#define BRCUP_ORDEM 2u
typedef struct { uint16_t reg; uint8_t temp, de, cota, flags; } brcup_fonte_t;
typedef struct {
  uint16_t copa, ano;
  uint8_t n, potes, nexcl, nfontes;
  uint16_t excl[BRCUP_EXCL];
  brcup_fonte_t fonte[BRCUP_FONTES];
  int chave, chave_tl, ok;
  unsigned completadas;
  uint32_t campo[BRREG_GROUP_SIZE];
  char rel[256];
  int dito_ano, dito_tl;
} brcup_regra_t;
static brcup_regra_t brcup_regras[BRCUP_REGRAS];
static unsigned brcup_nregras;
static uint16_t brcup_registrando;

__declspec(dllexport) int fl26_swiss_brcup_campo(const uint32_t* v, int n)
{
  if (!v || n < 7 || v[4] > BRCUP_EXCL || n < 7 + (int)v[4]) return 0;
  unsigned nexcl = v[4], nf = v[5 + nexcl], p = 6 + nexcl, soma = 0;
  if (!nf || nf > BRCUP_FONTES || n != (int)(p + 5 * nf) || !v[0] || v[0] > 0xffffu || v[1] < 2026 || v[1] > 2999 ||
      v[2] < 2 || v[2] > BRREG_GROUP_SIZE || v[3] > 1) return 0;
  brcup_regra_t r = {.copa = (uint16_t)v[0], .ano = (uint16_t)v[1], .n = (uint8_t)v[2], .potes = (uint8_t)v[3],
                     .nexcl = (uint8_t)nexcl, .nfontes = (uint8_t)nf, .chave = -1, .dito_ano = -1};
  for (unsigned i = 0; i < nexcl; i++) {
    if (!v[5 + i] || v[5 + i] > 0xffffu) return 0;
    r.excl[i] = (uint16_t)v[5 + i];
  }
  for (unsigned f = 0; f < nf; f++, p += 5) {
    if (!v[p] || v[p] > 0xffffu || v[p + 1] > 1 || !v[p + 2] || v[p + 2] > BRREG_STATE_MAX || v[p + 3] > BRREG_GROUP_SIZE ||
        v[p + 4] > 3 || ((v[p + 4] & BRCUP_EXATA) && v[p + 3] > 1)) return 0;
    r.fonte[f] = (brcup_fonte_t){(uint16_t)v[p], (uint8_t)v[p + 1], (uint8_t)v[p + 2], (uint8_t)v[p + 3], (uint8_t)v[p + 4]};
    soma += v[p + 3];
  }
  if (soma != r.n) return 0;
  unsigned k = 0;
  while (k < brcup_nregras && brcup_regras[k].copa != r.copa) k++;
  if (k == BRCUP_REGRAS) return 0;
  brcup_regras[k] = r;
  if (k == brcup_nregras) brcup_nregras++;
  return (int)nf;
}

static brcup_regra_t* brcup_regra(uint16_t copa)
{
  for (unsigned k = 0; k < brcup_nregras; k++) if (brcup_regras[k].copa == copa) return &brcup_regras[k];
  return 0;
}

static int brcup_final_partidas(const brreg_t* c, uint32_t* w, uint32_t* l)
{
  const brreg_phase_t* st = &c->phases[c->nphases - 1];
  const uint8_t kind = brreg_phase_kind(c, c->nphases - 1);
  const unsigned pernas = st->second ? 2u : 1u;
  unsigned char* m[2] = {0, 0};
  unsigned n = 0;
  uint32_t cap = 0;
  unsigned char* mt = br_matches(&cap);
  for (uint32_t i = 0; mt && i < cap; i++) {
    unsigned char* x = mt + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)x == 0xffff || *(const uint16_t*)(x + 4) != c->cup || x[6] != kind ||
        *(const uint16_t*)(x + 8) != c->year) continue;
    if (n == pernas) return 0;
    m[n++] = x;
  }
  if (n != pernas) return 0;
  if (n == 2 && m[1][10] * 32 + m[1][11] < m[0][10] * 32 + m[0][11]) { unsigned char* t = m[0]; m[0] = m[1]; m[1] = t; }
  uint32_t sl[8] = {*(const uint32_t*)(m[0] + 0x14), *(const uint32_t*)(m[0] + 0x18)};
  uint16_t* ids = (uint16_t*)(sl + 2);
  ids[0] = *(const uint16_t*)m[0];
  ids[1] = n == 2 ? *(const uint16_t*)m[1] : 0xffff;
  if (n == 2 && ids[1] == 0xffff) return 0;
  uint32_t v = 0;
  ko_sl_fora = sl; ko_sl_fora_m[0] = m[0]; ko_sl_fora_m[1] = n == 2 ? m[1] : 0;
  int ok = (st->flags & (BRREG_POINTS | BRREG_AGGREGATE)) ? (v = brreg_advantage(sl, st->flags)) != 0 : brreg_score_winner(sl, &v);
  ko_sl_fora = 0;
  if (!ok || !(v >> 14)) return 0;
  *w = v;
  *l = same_club(v, sl[0]) ? sl[1] : sl[0];
  return 1;
}

static int brcup_ordem(uint16_t reg, int temporada, int year, uint32_t out[BRREG_STATE_MAX], const char** como)
{
  int n = fl26_swiss_brstate_order(reg, (uint32_t)temporada, out, BRREG_STATE_MAX);
  if (n > 0) { *como = "ordem final"; return n; }
  if (temporada == year - 1) {
    uint64_t pyr = brcup_pyramid();
    if (brreg_states_earned.year != (uint32_t)year || (pyr && brreg_states_earned.pyramid != pyr))
      brreg_states_restore((uint16_t)year);
    if (brreg_states_earned.year == (uint32_t)year && (!pyr || brreg_states_earned.pyramid == pyr))
      for (int s = 0; s < BRREG_STATES; s++)
        if (brreg_states_earned.regs[s] == reg && brreg_states_earned.counts[s] >= 2) {
          n = brreg_states_earned.counts[s];
          memcpy(out, brreg_states_earned.ids[s], (size_t)n * sizeof *out);
          *como = "estadual guardado na virada";
          return n;
        }
  }
  for (int i = 0; i < brreg_count; i++) {
    brreg_t c = brreg[i];
    if (!(c.cup == reg || (c.active == BRREG_STATE && c.league == reg && !(c.league == PA_LIGA && c.cup == PA_GRAO))) ||
        !c.nphases || c.phases[c.nphases - 1].count != 1 || !brreg_in_year(&c, temporada)) continue;
    c.year = (uint16_t)temporada;
    uint32_t w, l;
    const char* de = "final do mata-mata";
    if (!brreg_results(&c, c.nphases - 1, &w, &l)) {
      if (temporada >= year || !brcup_final_partidas(&c, &w, &l)) return 0;
      de = "final do mata-mata (partidas)";
    }
    out[0] = w >> 14; out[1] = l >> 14;
    *como = de;
    return 2;
  }
  return 0;
}

static int brcup_elegivel(const brcup_regra_t* r, uint32_t id, const uint32_t* vistos, unsigned nv)
{
  if (!brcup_team(id) || brcup_has(vistos, nv, id) || (br_registered_team(id) >> 14) != id) return 0;
  for (unsigned k = 0; k < r->nexcl; k++) {
    unsigned char* rec = get_rec(r->excl[k]);
    for (unsigned j = 0, m = rec ? rec_count(rec) : 0; j < m; j++) if ((rec_clubs(rec)[j] >> 14) == id) return 0;
  }
  return 1;
}

static int brcup_montar(brcup_regra_t* r, int year)
{
  unsigned k = 0, falta = 0;
  int pos = 0;
  r->completadas = 0;
  r->rel[0] = 0;
  for (unsigned f = 0; f < r->nfontes; f++) {
    const brcup_fonte_t* ft = &r->fonte[f];
    unsigned want = ft->cota + falta, got = 0;
    uint32_t ord[BRREG_STATE_MAX];
    const char* como = "sem ordem";
    int n = want ? brcup_ordem(ft->reg, year - ft->temp, year, ord, &como) : 0;
    unsigned char* rec = want && n <= 0 && !(ft->flags & BRCUP_ORDEM) ? get_rec(ft->reg) : 0;
    if (rec) {
      n = (int)rec_count(rec);
      if (n > BRREG_STATE_MAX) n = BRREG_STATE_MAX;
      for (int i = 0; i < n; i++) ord[i] = rec_clubs(rec)[i] >> 14;
      como = "inscricao";
    }
    int fim = (ft->flags & BRCUP_EXATA) ? ft->de : n;
    for (int i = ft->de - 1; i < n && i < fim && got < want; i++)
      if (brcup_elegivel(r, ord[i], r->campo, k)) { r->campo[k++] = ord[i]; got++; }
    if (got > ft->cota) r->completadas += got - ft->cota;
    falta = want - got;
    if (want && pos < (int)sizeof r->rel - 48)
      pos += snprintf(r->rel + pos, sizeof r->rel - pos, "%s%u/%d %s %u de %u", pos ? "; " : "", ft->reg,
                      year - ft->temp, como, got, want);
  }
  return !falta && k == r->n;
}

static void brcup_assentos(const brcup_regra_t* r, const brreg_t* c, const uint32_t* campo,
                           uint32_t out[BRREG_GROUPS][BRREG_GROUP_SIZE])
{
  memcpy(out, c->ids, sizeof c->ids);
  for (unsigned k = 0, g = 0, j = 0; k < r->n; k++) {
    if (r->potes) { g = k % c->ngroups; j = k / c->ngroups; }
    else while (j >= c->group_sizes[g]) { g++; j = 0; }
    out[g][j] = campo[k];
    if (!r->potes) j++;
  }
}

static int brcup_sorteada(const brreg_t* c, int year, uint32_t out[BRREG_GROUPS][BRREG_GROUP_SIZE], uint32_t* fase)
{
  const brreg_phase_t* st = &c->phases[0];
  unsigned char* rnd = ko_round(c->cup, brreg_phase_kind(c, 0));
  if (!orc_fresh(c->cup, rnd, year) || ko_slots(rnd) != st->count) return 0;
  unsigned seen = 0;
  for (int s = 0; s < st->count; s++) {
    const uint32_t* sl = ko_slot(rnd, s);
    unsigned t = (sl[3] >> 22) & 0x1f;
    uint32_t a = sl[0] >> 14, b = sl[1] >> 14;
    if (t >= st->count || (seen & (1u << t)) || !brcup_team(a) || !brcup_team(b)) return 0;
    seen |= 1u << t;
    for (int e = 0; e < 2; e++) {
      unsigned ref = st->ref[t][e], g = ref >> 8, j = (ref & 255u) - 1;
      if (g >= c->ngroups || j >= c->group_sizes[g]) return 0;
      out[g][j] = (e == (st->second != 0)) ? a : b;
    }
    fase[2 * s] = a; fase[2 * s + 1] = b;
  }
  return 1;
}

static int brcup_repetido(const brreg_t* c, uint32_t ids[BRREG_GROUPS][BRREG_GROUP_SIZE])
{
  uint32_t todos[BRREG_GROUP_SIZE];
  unsigned n = 0;
  for (int g = 0; g < c->ngroups; g++)
    for (int j = 0; j < c->group_sizes[g]; j++) {
      if (!brcup_team(ids[g][j]) || brcup_has(todos, n, ids[g][j]) || n == BRREG_GROUP_SIZE) return 1;
      todos[n++] = ids[g][j];
    }
  return 0;
}

static int brcup_mesmo_conjunto(const uint32_t* a, const uint32_t* b, unsigned n)
{
  for (unsigned i = 0; i < n; i++) if (!brcup_has(b, n, a[i])) return 0;
  return 1;
}

static void brcup_planos(const brreg_t* c, const void* ids, uint32_t* lista)
{
  const uint32_t (*m)[BRREG_GROUP_SIZE] = ids;
  unsigned n = 0;
  for (int g = 0; g < c->ngroups; g++) for (int j = 0; j < c->group_sizes[g]; j++) lista[n++] = m[g][j];
}

static void brcup_log(brcup_regra_t* r, const brreg_t* c, int year, const char* como, int mudou)
{
  int faltou = !r->ok || r->completadas;
  if (!mudou && !(faltou && (r->dito_ano != year || r->dito_tl != g_timeline))) return;
  if (faltou) { r->dito_ano = year; r->dito_tl = g_timeline; }
  uint32_t l[BRREG_GROUP_SIZE];
  char txt[BRREG_GROUP_SIZE * 8];
  int pos = 0;
  brcup_planos(c, c->ids, l);
  for (unsigned i = 0; i < r->n; i++) pos += snprintf(txt + pos, sizeof txt - pos, " %u", l[i]);
  logf("brcup_campo copa %u %d: campo (%s); %u vaga(s) completada(s) pela fonte seguinte%s; fontes: %s", r->copa, year,
       como, r->completadas, r->ok ? "" : " -- SEM CAMPO RENOVADO, fica o da receita", r->rel);
  logf("brcup_campo copa %u %d: clubes%s", r->copa, year, txt);
}

static void brcup_campo(brreg_t* c, int year, int inscrever)
{
  brcup_regra_t* r = brcup_nregras ? brcup_regra(c->cup) : 0;
  if (!r || year <= r->ano || year <= c->first_year || (c->active != BRREG_DIRECT && c->active != BRREG_STATE)) return;
  unsigned total = 0, iguais = 1;
  for (int g = 0; g < c->ngroups; g++) { total += c->group_sizes[g]; iguais &= c->group_sizes[g] == c->group_sizes[0]; }
  if (total != r->n || (r->potes && !iguais)) {
    if (r->dito_ano != year) logf("brcup_campo copa %u %d: a linha pede %u clubes%s, a copa tem %u -- campo da receita",
                                  r->copa, year, r->n, r->potes ? " em potes" : "", total);
    r->dito_ano = year;
    return;
  }
  int day = today(), played = 0;
  uint32_t next[BRREG_GROUPS][BRREG_GROUP_SIZE], fase[2 * BRREG_TIES], lista[BRREG_GROUP_SIZE], atual[BRREG_GROUP_SIZE];
  int games = c->active == BRREG_STATE ? br_reg_matches(c->league, year, &played) : 0;
  int montada = games || (c->active == BRREG_DIRECT && brcup_sorteada(c, year, next, fase));
  int chave = montada ? year * 512 + 511 : year * 512 + day;
  if (r->chave != chave || r->chave_tl != g_timeline) {
    r->ok = brcup_montar(r, year);
    r->chave = chave; r->chave_tl = g_timeline;
  }
  const char* como;
  brcup_planos(c, c->ids, atual);
  if (c->active == BRREG_STATE) {
    if (games) {
      unsigned char* rec = get_rec(c->league);
      if (!rec || rec_count(rec) != r->n) return;
      for (unsigned i = 0; i < r->n; i++) lista[i] = rec_clubs(rec)[i] >> 14;
      if (brcup_mesmo_conjunto(lista, atual, r->n)) return;
      if (r->ok && brcup_mesmo_conjunto(lista, r->campo, r->n)) { brcup_assentos(r, c, r->campo, next); como = "inscricao salva, campo do ano"; }
      else {
        memcpy(next, c->ids, sizeof next);
        for (unsigned k = 0, g = 0, j = 0; k < r->n; k++, j++) { while (j >= c->group_sizes[g]) { g++; j = 0; } next[g][j] = lista[k]; }
        como = "inscricao salva, assentos na ordem dela";
      }
      brcup_log(r, c, year, brreg_apply_field(c, next) ? como : "inscricao salva -- grade nao sincronizada", 1);
      return;
    }
    if (!inscrever || day > c->first) return;
    if (r->ok) brcup_assentos(r, c, r->campo, next); else memcpy(next, c->init_ids, sizeof next);
    como = r->ok ? "renovado" : "receita: dados insuficientes";
    if (!brreg_apply_field(c, next)) como = "grade nao sincronizada: fica o campo atual";
    uint32_t h[BRREG_GROUP_SIZE];
    brcup_planos(c, c->ids, lista);
    for (unsigned i = 0; i < r->n; i++)
      if (!((h[i] = br_registered_team(lista[i])) >> 14)) {
        logf("brcup_campo copa %u %d: clube %u sem registro de time -- edicao nao inscrita hoje", r->copa, year, lista[i]);
        return;
      }
    brcup_log(r, c, year, como, 1);
    br_temporada_anterior_sai(c->league, year, "brcup_campo");
    brcup_registrando = c->league;
    orc_list(c->league, h, r->n);
    br_rodadas_nova_edicao(c->league, year, "brcup_campo");
    start_stage(0, c->league);
    uint16_t id = c->league;
    struct { uint16_t* b; uint16_t* e; uint16_t* c; } rl = {&id, &id + 1, &id + 1};
    ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rl);
    run_flush();
    brcup_registrando = 0;
    logf("brcup_campo copa %u %d: liga %u inscrita no dia %d: %d partidas", r->copa, year, c->league, day,
         br_reg_matches(c->league, year, 0));
    return;
  }

  if (montada) {
    uint32_t sorteio[BRREG_GROUPS][BRREG_GROUP_SIZE];
    memcpy(sorteio, next, sizeof sorteio);
    const brreg_phase_t* st = &c->phases[0];
    for (int base = 0; base < 2; base++) {
      if (!base && !r->ok) continue;
      if (base) memcpy(next, c->init_ids, sizeof next); else brcup_assentos(r, c, r->campo, next);
      for (int t = 0; t < st->count; t++)
        for (int e = 0; e < 2; e++) next[st->ref[t][e] >> 8][(st->ref[t][e] & 255u) - 1] =
                                      sorteio[st->ref[t][e] >> 8][(st->ref[t][e] & 255u) - 1];
      if (!brcup_repetido(c, next)) break;
      if (base) return;
    }
    como = "edicao sorteada no ano (save)";
  } else if (r->ok) { brcup_assentos(r, c, r->campo, next); como = "renovado"; }
  else { memcpy(next, c->init_ids, sizeof next); como = "receita: dados insuficientes"; }
  int mudou = memcmp(next, c->ids, sizeof next) != 0;
  memcpy(c->ids, next, sizeof next);
  brcup_log(r, c, year, como, mudou);
}

static int brcup_campo_adia(uint16_t reg)
{
  if (!brcup_nregras || reg == brcup_registrando) return 0;
  int year = orc_cal_year();
  if (year < 2026) return 0;
  if (brreg_states_handoff_tl == g_timeline && brreg_states_handoff.year == (uint32_t)(year + 1)) year++;
  for (int i = 0; i < brreg_count; i++) {
    const brreg_t* c = &brreg[i];
    if (c->active != BRREG_STATE || c->league != reg || !brreg_in_year(c, year)) continue;
    const brcup_regra_t* r = brcup_regra(c->cup);
    if (!r || year <= r->ano || year <= c->first_year) continue;
    return !br_reg_matches(reg, year, 0);
  }
  return 0;
}
