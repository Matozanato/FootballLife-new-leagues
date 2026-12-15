#define BR_PICK_STATES 59
#define BR_PICK_BRAZIL 27
#define BR_PICK_CAP 143
typedef struct {
  uint32_t slot, n, after, flag, cid, ids[BR_PICK_CAP];
  char name[48];
} br_pick_state;
static br_pick_state br_pick_states[BR_PICK_STATES];
static int br_pick_n;
static unsigned char* br_pick_add_original;
static unsigned char* br_pick_label_original;
static _Thread_local const br_pick_state* br_pick_active;
static int br_pick_flags;
static _Thread_local uint32_t br_pick_flag_slot = UINT32_MAX;

__declspec(dllexport) void fl26_brasil_pick_flags(void)
{
  br_pick_flags = 1;
}

__declspec(dllexport) int fl26_brasil_pick_state(unsigned slot, const char* name,
                                                const uint32_t* ids, unsigned n)
{
  if (slot < 406 || slot >= 465 || !name || !name[0] || strlen(name) >= sizeof br_pick_states[0].name ||
      !ids || !n || n > BR_PICK_CAP || br_pick_n >= BR_PICK_STATES) return 0;
  for (int j = 0; j < br_pick_n; j++) if (br_pick_states[j].slot == slot) return 0;
  for (unsigned i = 0; i < n; i++) {
    if (!brcup_team(ids[i]) || brcup_has(ids, i, ids[i])) return 0;

    for (int j = 0; j < br_pick_n; j++)
      if (brcup_has(br_pick_states[j].ids, br_pick_states[j].n, ids[i])) return 0;
  }
  br_pick_state* state = &br_pick_states[br_pick_n++];
  state->slot = slot;
  state->n = n;
  state->after = 199;
  state->flag = 146;
  state->cid = 0;
  strcpy(state->name, name);
  memcpy(state->ids, ids, n * sizeof(*ids));
  return (int)n;
}

__declspec(dllexport) int fl26_brasil_pick_place(unsigned slot, unsigned after, unsigned flag)
{
  if (after >= 465 || flag >= 0xffff) return 0;
  for (int j = 0; j < br_pick_n; j++)
    if (br_pick_states[j].slot == slot) {
      br_pick_states[j].after = after;
      br_pick_states[j].flag = flag;
      return 1;
    }
  return 0;
}

__declspec(dllexport) int fl26_brasil_pick_cid(unsigned slot, unsigned cid)
{
  if (!cid || cid >= 0xffff) return 0;
  for (int j = BR_PICK_BRAZIL; j < br_pick_n; j++)
    if (br_pick_states[j].slot == slot) {
      br_pick_states[j].cid = cid;
      return 1;
    }
  return 0;
}

#define BR_PICK_EXCL_CAP BR_PICK_CAP
#define BR_PICK_SPLITS 4
typedef struct {
  uint32_t slot, n, keep, ids[BR_PICK_EXCL_CAP];
  char name[48];
} br_pick_excl_t;
static br_pick_excl_t br_pick_excl[BR_PICK_SPLITS];
static int br_pick_excl_count;
static const br_pick_excl_t* br_pick_excl_find(uint32_t slot)
{
  for (int i = 0; i < br_pick_excl_count; i++) if (br_pick_excl[i].slot == slot) return br_pick_excl + i;
  return NULL;
}
__declspec(dllexport) int fl26_brasil_pick_split(unsigned slot, const char* name, const uint32_t* ids, unsigned n)
{

  if (slot >= 465 || slot == 123 || !name || !name[0] || strlen(name) >= sizeof br_pick_excl[0].name || !ids ||
      !n || n > BR_PICK_EXCL_CAP || br_pick_excl_count >= BR_PICK_SPLITS || br_pick_excl_find(slot)) return 0;
  for (int j = 0; j < br_pick_n; j++) if (br_pick_states[j].slot == slot) return 0;
  for (unsigned i = 0; i < n; i++) if (!brcup_team(ids[i]) || brcup_has(ids, i, ids[i])) return 0;
  br_pick_excl_t* e = &br_pick_excl[br_pick_excl_count++];
  memcpy(e->ids, ids, n * sizeof(*ids));
  e->n = n;
  strcpy(e->name, name);
  e->slot = slot;
  e->keep = 0;
  return (int)n;
}

__declspec(dllexport) int fl26_brasil_pick_keep(unsigned slot, const char* name, const uint32_t* ids, unsigned n)
{
  int r = fl26_brasil_pick_split(slot, name, ids, n);
  if (r) br_pick_excl[br_pick_excl_count - 1].keep = 1;
  return r;
}

typedef void (*br_pick_add_fn)(void*, uint32_t, const void*);
typedef void* (*br_pick_ids_fn)(vec_t*, const uint32_t*);
typedef void (*br_pick_emblem_fn)(void*, void*, uint32_t, const void*);
static br_pick_emblem_fn br_pick_emblem_original;

static uint16_t br_pick_flag_value = 146;
static void br_pick_emblem(void* image, void* frame, uint32_t slot, const void* path)
{
  br_pick_flag_slot = UINT32_MAX;
  unsigned cid = 0;
  for (int i = 0; i < br_pick_n; i++) {
    if (br_pick_states[i].slot != slot) continue;
    const unsigned char* label = (const unsigned char*)path - 0x20;
    const char* name = *(const uint64_t*)(label + 24) < 16 ?
                       (const char*)label : *(const char* const*)label;
    if (name && (!strncmp(name, "+ Outros Brasil", 15) || !strcmp(name, "- Outros Brasil"))) {
      cid = 9920;
      br_pick_flag_slot = slot;
      br_pick_flag_value = 146;
    } else if (i >= BR_PICK_BRAZIL && name && (!strncmp(name, "+ Outros ", 9) || !strncmp(name, "- Outros ", 9) ||
                                             !strcmp(name, br_pick_states[i].name))) {

      if (br_pick_states[i].cid && !strcmp(name, br_pick_states[i].name)) {
        cid = br_pick_states[i].cid;

        if (br_pick_states[i].flag) {
          br_pick_flag_slot = slot;
          br_pick_flag_value = (uint16_t)br_pick_states[i].flag;
        }
      } else if (br_pick_states[i].flag) {
        br_pick_flag_slot = slot;
        br_pick_flag_value = (uint16_t)br_pick_states[i].flag;
      }
    } else if (name && !strcmp(name, br_pick_states[i].name)) {
      cid = 9921 + i;
    }
    break;
  }
  if (!cid || !image || !frame) {
    br_pick_emblem_original(image, frame, slot, path);
    return;
  }
  typedef void (*show_fn)(void*, unsigned, unsigned);
  show_fn show = (show_fn)(uintptr_t)(g_base + 0xe4c240);
  show(image, 1, 2);
  show(frame, 0, 2);
  *((unsigned char*)image + 0x1c4) = 1;
  unsigned size = ((unsigned(*)(void*, unsigned*))(uintptr_t)(g_base + 0xe77290))(image, &cid);
  ((void(*)(void*, unsigned, unsigned, unsigned))(uintptr_t)(g_base + 0xe5cb30))(image, cid, size, 0);
}

static uint16_t br_pick_mini_flag(uint32_t slot)
{
  if (slot == br_pick_flag_slot) {
    br_pick_flag_slot = UINT32_MAX;
    return br_pick_flag_value;
  }
  return ((uint16_t(*)(uint32_t))(uintptr_t)(g_base + 0xc950d0))(slot);
}

static void* br_pick_slot_label(void* out, uint32_t slot)
{
  typedef void* (*label_fn)(void*, uint32_t);
  const br_pick_excl_t* excl = out ? br_pick_excl_find(slot) : NULL;
  if (excl)
    return ((sassign_fn)(uintptr_t)(g_base + STRASSIGN_RVA))(out, excl->name, strlen(excl->name));
  if (slot >= 406 && slot < 465 && out) {
    for (int i = 0; i < br_pick_n; i++) {
      const br_pick_state* state = &br_pick_states[i];
      if (state->slot == slot) {
        return ((sassign_fn)(uintptr_t)(g_base + STRASSIGN_RVA))(out, state->name, strlen(state->name));
      }
    }
  }
  return ((label_fn)(uintptr_t)br_pick_label_original)(out, slot);
}

#define BR_PICK_SRC 24
#define BR_PICK_XREG 40
typedef struct { uint32_t slot; uint16_t nsrc, nexcl, src[BR_PICK_SRC], excl[BR_PICK_XREG]; } br_pick_live_t;
static br_pick_live_t br_pick_live[BR_PICK_STATES];
static int br_pick_live_n;
static const br_pick_live_t* br_pick_live_find(uint32_t slot)
{
  for (int i = 0; i < br_pick_live_n; i++) if (br_pick_live[i].slot == slot) return br_pick_live + i;
  return NULL;
}
__declspec(dllexport) int fl26_brasil_pick_src(unsigned slot, const uint16_t* src, unsigned nsrc,
                                              const uint16_t* excl, unsigned nexcl)
{
  int known = br_pick_excl_find(slot) != NULL;
  for (int j = BR_PICK_BRAZIL; j < br_pick_n && !known; j++) known = br_pick_states[j].slot == slot;
  if (!known || br_pick_live_find(slot) || br_pick_live_n >= BR_PICK_STATES || nsrc > BR_PICK_SRC ||
      nexcl > BR_PICK_XREG || (nsrc && !src) || (nexcl && !excl) || !(nsrc + nexcl)) return 0;
  br_pick_live_t* l = &br_pick_live[br_pick_live_n++];
  l->slot = slot;
  l->nsrc = (uint16_t)nsrc;
  l->nexcl = (uint16_t)nexcl;
  if (nsrc) memcpy(l->src, src, nsrc * sizeof(*src));
  if (nexcl) memcpy(l->excl, excl, nexcl * sizeof(*excl));
  return 1;
}
static int br_pick_in_career(void)
{

  const uint32_t managed = user_club(orc_blk()) >> 14;
  return managed && br_registered_team(managed) != 0;
}
static int br_pick_listed(const uint16_t* regs, unsigned n, uint32_t id)
{
  for (unsigned i = 0; i < n; i++) {
    unsigned char* rec = get_rec(regs[i]);
    if (!rec) continue;
    uint32_t c = rec_count(rec), * h = rec_clubs(rec);
    for (uint32_t j = 0; j < c; j++) if ((h[j] >> 14) == id) return 1;
  }
  return 0;
}
static unsigned br_pick_live_ids(const br_pick_live_t* lv, uint32_t* out, unsigned cap)
{
  unsigned n = 0;
  for (unsigned i = 0; i < lv->nsrc; i++) {
    unsigned char* rec = get_rec(lv->src[i]);
    if (!rec) continue;
    uint32_t c = rec_count(rec), * h = rec_clubs(rec);
    for (uint32_t j = 0; j < c && n < cap; j++) {
      uint32_t id = h[j] >> 14;
      if (brcup_team(id) && !brcup_has(out, n, id)) out[n++] = id;
    }
  }
  return n;
}
static void br_pick_push(vec_t* out, const uint32_t* ids, unsigned n, const br_pick_live_t* lv, int in_career);

static _Thread_local uint32_t br_pick_projecao;
static int br_pick_plausivel(unsigned m, unsigned n) { return m * 4 >= n * 3 && m * 3 <= n * 4 + 6; }
static int br_pick_mostrado_vivo(uint32_t id, uint32_t self)
{
  for (int i = 0; i < br_pick_live_n; i++) {
    const br_pick_live_t* o = br_pick_live + i;
    if (o->slot == self || !o->nsrc) continue;
    unsigned base = 0;
    for (int j = 0; j < br_pick_n && !base; j++) if (br_pick_states[j].slot == o->slot) base = br_pick_states[j].n;
    const br_pick_excl_t* k = base ? NULL : br_pick_excl_find(o->slot);
    if (k && k->keep) base = k->n;
    if (!base || !br_pick_listed(o->src, o->nsrc, id) || br_pick_listed(o->excl, o->nexcl, id)) continue;
    uint32_t live[BR_PICK_CAP];
    if (br_pick_plausivel(br_pick_live_ids(o, live, BR_PICK_CAP), base)) return 1;
  }
  return 0;
}

static size_t br_pick_unico(uint32_t* h, size_t m)
{
  size_t k = 0;
  for (size_t i = 0; i < m; i++) {
    size_t j = 0;
    while (j < k && (h[j] >> 14) != (h[i] >> 14)) j++;
    if (j == k) h[k++] = h[i];
  }
  return k;
}

#define BR_VIVO_MIN 8u
#ifndef BR_VIVO_CAMPO_DE
#define BR_VIVO_CAMPO_DE(cid, n) ((const uint32_t*)0)
#endif
static int br_vivo_empate = 1;
#define BR_VIVO_IDS (1u << 18)
static uint8_t br_vivo_na_lista[BR_VIVO_IDS / 8], br_vivo_vivo[BR_VIVO_IDS / 8], br_vivo_outro[BR_VIVO_IDS / 8], br_vivo_visto[BR_VIVO_IDS / 8],
  br_vivo_grupo[BR_VIVO_IDS / 8];
#define BR_VIVO_TEM(b, id) ((b)[(id) >> 3] & (1u << ((id) & 7)))
#define BR_VIVO_POE(b, id) ((b)[(id) >> 3] |= (uint8_t)(1u << ((id) & 7)))

static uint32_t br_vivo_n(const unsigned char* rec)
{
  uint32_t n = (*(const uint32_t*)(rec + 0x308) >> 16) & 0x7f;
  return n > (0x308 - 0x170) / 4 ? (0x308 - 0x170) / 4 : n;
}
static size_t br_pick_vivos_core(uint32_t* h, size_t k, const unsigned char* regs, uint32_t nregs, size_t stride)
{
  if (k < 2 || !regs || !nregs) return k;
  memset(br_vivo_na_lista, 0, sizeof br_vivo_na_lista);
  memset(br_vivo_vivo, 0, sizeof br_vivo_vivo);
  memset(br_vivo_outro, 0, sizeof br_vivo_outro);
  memset(br_vivo_grupo, 0, sizeof br_vivo_grupo);
  for (size_t i = 0; i < k; i++) BR_VIVO_POE(br_vivo_na_lista, h[i] >> 14);
  const unsigned char* dono = NULL;
  uint32_t dono_hits = 0, vivo_hits = 0, grupo_hits = 0, grupo_n = 0;
  for (int passo = 0; passo < 4; passo++) {
    if (passo == 1) {
      if (!dono || dono_hits * 2 < k) return k;
      vivo_hits = dono_hits;
      const uint32_t* c = (const uint32_t*)(dono + 0x170);
      for (uint32_t j = 0, n = br_vivo_n(dono); j < n; j++) if (c[j] != 0xffffffffu) BR_VIVO_POE(br_vivo_vivo, c[j] >> 14);
      continue;
    }

    if (passo == 3 && (grupo_hits > vivo_hits || (br_vivo_empate && grupo_n >= 2 && grupo_hits == vivo_hits)))
      memcpy(br_vivo_vivo, br_vivo_grupo, sizeof br_vivo_vivo);
    for (uint32_t r = 0; r < nregs; r++) {
      const unsigned char* rec = regs + (size_t)r * stride;
      uint32_t fmt = (*(const uint32_t*)(rec + 0x308) >> 23) & 0x3f, n = br_vivo_n(rec);
      if (rec == dono || n < 2) continue;
      int liga = (fmt == 1 || fmt == 6 || fmt == 11 || fmt == 12) && n >= BR_VIVO_MIN;
      const uint32_t* c = (const uint32_t*)(rec + 0x170);
      uint32_t hits = 0, comum = 0, comum_g = 0, nd = 0;
      for (uint32_t j = 0; j < n; j++) {
        if (c[j] == 0xffffffffu || BR_VIVO_TEM(br_vivo_visto, c[j] >> 14)) continue;
        BR_VIVO_POE(br_vivo_visto, c[j] >> 14);
        nd++;
        hits += !!BR_VIVO_TEM(br_vivo_na_lista, c[j] >> 14);
        comum += !!BR_VIVO_TEM(br_vivo_vivo, c[j] >> 14);
        comum_g += !!BR_VIVO_TEM(br_vivo_grupo, c[j] >> 14);
      }
      for (uint32_t j = 0; j < n; j++) if (c[j] != 0xffffffffu) br_vivo_visto[(c[j] >> 14) >> 3] = 0;
      n = nd;
      if (passo == 0) {
        if (liga && hits * 4 >= n * 3 && hits > dono_hits) { dono = rec; dono_hits = hits; }
      } else if (passo == 2) {
        if (!liga || hits * 4 < n * 3 || *(const uint32_t*)(rec + 0x80) != *(const uint32_t*)(dono + 0x80)) continue;
        if (!comum) {
          for (uint32_t j = 0; j < n; j++) if (c[j] != 0xffffffffu) BR_VIVO_POE(br_vivo_vivo, c[j] >> 14);
          vivo_hits += hits;
        }

        if (!comum_g) {
          for (uint32_t j = 0; j < n; j++) if (c[j] != 0xffffffffu) BR_VIVO_POE(br_vivo_grupo, c[j] >> 14);
          grupo_hits += hits;
          grupo_n++;
        }
      } else {
        for (uint32_t j = 0; j < n; j++)
          if (c[j] != 0xffffffffu && !BR_VIVO_TEM(br_vivo_vivo, c[j] >> 14)) BR_VIVO_POE(br_vivo_outro, c[j] >> 14);
      }
    }
  }
  {
    uint32_t nf = 0;
    const uint32_t* f = BR_VIVO_CAMPO_DE(*(const uint32_t*)(dono + 0x80), &nf);
    for (uint32_t j = 0; f && j < nf; j++) if (f[j] && f[j] < BR_VIVO_IDS) BR_VIVO_POE(br_vivo_vivo, f[j]);
  }
#define BR_VIVO_FICA(id) (BR_VIVO_TEM(br_vivo_vivo, id) || !BR_VIVO_TEM(br_vivo_outro, id))
  size_t m = 0;
  for (size_t i = 0; i < k; i++) m += !!BR_VIVO_FICA(h[i] >> 14);
  if (m * 3 < k * 2) return k;
  m = 0;
  for (size_t i = 0; i < k; i++) if (BR_VIVO_FICA(h[i] >> 14)) h[m++] = h[i];
  return m;
}

static size_t br_pick_vivos(uint32_t* h, size_t k)
{
  const unsigned char* code = (const unsigned char*)(uintptr_t)(g_base + 0x14bb070);
  if (code[0] != 0 /* offline */ || code[1] != 0 /* offline */ || code[6] != 0 /* offline */ || code[7] != 0 /* offline */ || code[8] != 0 /* offline */) return k;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : NULL;
  if (!blk) return k;
  uint32_t n = *(const uint32_t*)(blk + *(const int32_t*)(code + 2));
  if (n > 4096) return k;
  br_vivo_empate = telas_lista_on();
  return br_pick_vivos_core(h, k, blk + *(const int32_t*)(code + 9), n, 0x314);
}
static void* br_pick_clubs(vec_t* out, const uint32_t* slot)
{
  const br_pick_state* state = br_pick_active;
  const br_pick_live_t* lv = slot ? br_pick_live_find(*slot) : NULL;

  const int in_career = (state || lv || (slot && br_pick_excl_find(*slot))) && br_pick_in_career();
  if (!in_career) lv = NULL;
  if (!state || !slot || *slot != state->slot) {
    void* r = ((br_pick_ids_fn)(uintptr_t)(g_base + 0x1518610))(out, slot);
    const br_pick_excl_t* excl = slot ? br_pick_excl_find(*slot) : NULL;
    if (excl && excl->keep && out) {
      uint32_t live[BR_PICK_CAP];
      unsigned m = lv && lv->nsrc ? br_pick_live_ids(lv, live, BR_PICK_CAP) : 0;
      out->e = out->b;
      if (m * 4 >= excl->n * 3 && m * 3 <= excl->n * 4 + 6) br_pick_push(out, live, m, lv, in_career);
      else { br_pick_projecao = *slot; br_pick_push(out, excl->ids, excl->n, lv, in_career); br_pick_projecao = 0; }
    } else if (out && out->b && out->e > out->b) {
      uint32_t* h = (uint32_t*)out->b;
      size_t m = (size_t)(out->e - out->b) / sizeof(*h), k = 0;
      for (size_t i = 0; i < m; i++)
        if (!excl || (!brcup_has(excl->ids, excl->n, h[i] >> 14) && !(lv && br_pick_listed(lv->excl, lv->nexcl, h[i] >> 14))))
          h[k++] = h[i];
      size_t u = br_pick_unico(h, k);
      if (!excl && !lv && br_pick_in_career()) u = br_pick_vivos(h, u);
      out->e = out->b + u * sizeof(*h);
    }
    return r;
  }
  uint32_t live[BR_PICK_CAP];
  unsigned m = lv && lv->nsrc ? br_pick_live_ids(lv, live, BR_PICK_CAP) : 0;
  if (m * 4 >= state->n * 3 && m * 3 <= state->n * 4 + 6) br_pick_push(out, live, m, lv, in_career);
  else { br_pick_projecao = *slot; br_pick_push(out, state->ids, state->n, lv, in_career); br_pick_projecao = 0; }
  return out;
}

static void br_pick_push(vec_t* out, const uint32_t* ids, unsigned n, const br_pick_live_t* lv, int in_career)
{
  typedef void (*push_id_fn)(void*, const uint32_t*);
  push_id_fn push = (push_id_fn)(uintptr_t)(g_base + 0x47be40);

  for (unsigned i = 0; i < n; i++) {
    uint32_t id = ids[i];

    if (lv && br_pick_listed(lv->excl, lv->nexcl, id)) continue;
    if (br_pick_projecao && in_career && br_pick_mostrado_vivo(id, br_pick_projecao)) continue;
    uint32_t handle = br_registered_team(id);

    if (!handle && in_career) continue;
    if (!handle) handle = id << 14;
    push(out, &handle);
  }
}

static unsigned char* br_pick_team_name(void* block, uint32_t handle)
{
  teamget_fn lookup = (teamget_fn)(uintptr_t)(g_base + TEAMGET_RVA);
  unsigned char* team = lookup(block, handle);
  uint32_t id = handle >> 14;
  if (brcup_team(id) && (!team || (*(const uint32_t*)team >> 14) != id)) {
    uint32_t registered = br_registered_team(id);
    if (registered) return lookup(block, registered);
  }
  return team;
}

static void br_pick_add(void* model, uint32_t slot, const void* eligibility)
{
  br_pick_add_fn add = (br_pick_add_fn)(uintptr_t)br_pick_add_original;
  add(model, slot, eligibility);
  if (br_pick_active || !model) return;
  for (int i = 0; i < br_pick_n; i++) {
    const br_pick_state* state = &br_pick_states[i];
    if (state->after != slot) continue;
    br_pick_active = state;
    add(model, state->slot, eligibility);
    br_pick_active = NULL;
  }
}
