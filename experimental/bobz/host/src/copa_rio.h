#define RIO_LIGA 1011u
#define RIO_COPA 78u
#define RIO_N 24
static const uint16_t rio_regs[4] = {RIO_LIGA, 841, 177, 63261};
static const uint8_t rio_cota[4] = {8, 8, 4, 4};
static const uint32_t rio_grandes[4] = {141214, 140379, 140300, 141147};

static int rio_config(const brreg_t* c)
{
  return c->league == RIO_LIGA && c->cup == RIO_COPA && c->active == BRREG_DIRECT &&
         c->ngroups == 1 && c->group_sizes[0] == RIO_N;
}

static unsigned rio_divisao(int d, int year, int merito, const uint32_t* vistos, unsigned nv, uint32_t* out)
{
  unsigned char* rec = get_rec(rio_regs[d]);
  if (!rec) return 0;
  const uint32_t* cl = rec_clubs(rec);
  unsigned n = rec_count(rec), k = 0;
  uint32_t ant[BRREG_GROUP_SIZE];
  int na = merito ? fl26_swiss_brstate_order(rio_regs[d], (uint32_t)(year - 1), ant, BRREG_GROUP_SIZE) : 0;
  for (int pass = na > 0 ? 0 : 1; pass < 2; pass++)
    for (unsigned i = 0; i < (pass ? n : (unsigned)na); i++) {
      uint32_t id = pass ? cl[i] >> 14 : ant[i];
      int inscrito = pass;
      for (unsigned j = 0; j < n && !inscrito; j++) inscrito = (cl[j] >> 14) == id;
      if (inscrito && brcup_team(id) && !brcup_has(rio_grandes, 4, id) && !brcup_has(vistos, nv, id) &&
          !brcup_has(out, k, id) && k < BRREG_GROUP_SIZE) out[k++] = id;
    }
  return k;
}

static int rio_campo_novo(int year, int merito, uint32_t ids[RIO_N], unsigned falta[4])
{
  uint32_t lista[4][BRREG_GROUP_SIZE], vistos[4 * BRREG_GROUP_SIZE], pega[4][8];
  unsigned n[4], cur[4] = {0}, got[4] = {0}, nv = 0;
  for (int d = 0; d < 4; d++) {
    n[d] = rio_divisao(d, year, merito && d, vistos, nv, lista[d]);
    memcpy(vistos + nv, lista[d], n[d] * sizeof *vistos);
    nv += n[d];
  }
  for (int d = 0; d < 4; d++)
    while (got[d] < rio_cota[d] && cur[d] < n[d]) pega[d][got[d]++] = lista[d][cur[d]++];
  for (int d = 0; d < 4; d++) {
    falta[d] = rio_cota[d] - got[d];
    for (int dist = 1; dist < 4; dist++)
      for (int s = 0; s < 2; s++) {
        int v = s ? d + dist : d - dist;
        while (v >= 0 && v < 4 && got[d] < rio_cota[d] && cur[v] < n[v]) pega[d][got[d]++] = lista[v][cur[v]++];
      }
    if (got[d] < rio_cota[d]) return 0;
  }
  for (int k = 0; k < 8; k++) {
    ids[2 * k] = pega[1][k];
    ids[2 * k + 1] = k < 4 ? pega[3][3 - k] : pega[2][7 - k];
    ids[16 + k] = pega[0][k];
  }
  return 1;
}

static int rio_rodada(const brreg_t* c, int year, uint32_t ids[16])
{
  unsigned char* rnd = ko_round(RIO_COPA, brreg_phase_kind(c, 0));
  if (!orc_fresh(RIO_COPA, rnd, year) || ko_slots(rnd) != 8) return 0;
  unsigned seen = 0;
  for (int s = 0; s < 8; s++) {
    const uint32_t* sl = ko_slot(rnd, s);
    unsigned t = (sl[3] >> 22) & 0x1f;
    if (t >= 8 || (seen & (1u << t)) || !brcup_team(sl[0] >> 14) || !brcup_team(sl[1] >> 14)) return 0;
    seen |= 1u << t;
    ids[2 * t] = sl[1] >> 14;
    ids[2 * t + 1] = sl[0] >> 14;
  }
  return 1;
}

static void rio_campo(brreg_t* c, int year)
{
  static int dito_ano, dito_tl = -1;
  if (!rio_config(c)) return;
  uint32_t novo[RIO_N], fase[16];
  unsigned falta[4] = {0};
  const char* como = "receita (2026)";
  int ok = 1, legado = 0;
  if (year <= c->first_year) memcpy(novo, c->init_ids[0], sizeof novo);
  else {
    int sorteada = rio_rodada(c, year, fase);
    ok = rio_campo_novo(year, !sorteada, novo, falta);
    if (sorteada) {
      legado = !ok;
      for (int k = 16; k < RIO_N && !legado; k++) legado = brcup_has(fase, 16, novo[k]);
      if (legado) memcpy(novo + 16, c->init_ids[0] + 16, 8 * sizeof *novo);
      memcpy(novo, fase, sizeof fase);
      como = legado ? "1a fase do save, isentos da receita" : "1a fase do save, isentos da Serie A";
    } else if (ok) como = "inscricoes do ano";
    else {
      memcpy(novo, c->init_ids[0], sizeof novo);
      como = "receita: inscricoes insuficientes";
    }
  }
  int mudou = memcmp(c->ids[0], novo, sizeof novo) != 0;
  int faltou = !ok || legado || falta[1] || falta[2] || falta[3] || falta[0];
  if (!mudou && !(faltou && (dito_ano != year || dito_tl != g_timeline))) return;
  memcpy(c->ids[0], novo, sizeof novo);
  if (faltou) { dito_ano = year; dito_tl = g_timeline; }
  logf("Copa Rio %d: campo (%s); faltas completadas pela vizinha A/A2/B1/B2 = %u/%u/%u/%u%s", year, como,
       falta[0], falta[1], falta[2], falta[3], ok ? "" : " -- SEM CAMPO RENOVADO");
  logf("Copa Rio %d: 1a fase %u-%u %u-%u %u-%u %u-%u %u-%u %u-%u %u-%u %u-%u; isentos %u %u %u %u %u %u %u %u", year,
       novo[0], novo[1], novo[2], novo[3], novo[4], novo[5], novo[6], novo[7], novo[8], novo[9], novo[10], novo[11],
       novo[12], novo[13], novo[14], novo[15], novo[16], novo[17], novo[18], novo[19], novo[20], novo[21], novo[22], novo[23]);
}
