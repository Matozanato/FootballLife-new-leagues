static int br_verde_disponivel(uint32_t id, const uint32_t* excluidos, unsigned ne,
                              const uint32_t* inscritos, unsigned ni, int conferir_registro)
{
  return brcup_team(id) && !brcup_has(excluidos, ne, id) && !brcup_has(inscritos, ni, id) &&
         (!conferir_registro || (br_registered_team(id) >> 14) == id);
}

static uint32_t br_verde_sorteio(uint32_t* s)
{
  *s ^= *s << 13;
  *s ^= *s >> 17;
  *s ^= *s << 5;
  return *s;
}

static int br_verde_bloco(const brreg_states_t* st, const uint16_t ufs[6], const uint32_t* rnc,
                          unsigned nr, const uint32_t* excluidos, unsigned ne, int conferir_registro,
                          uint32_t* semente, uint32_t grupos[2][BRREG_GROUP_SIZE])
{
  uint32_t inscritos[12], extra = 0;
  unsigned total = 0;
  for (unsigned u=0; u<6; u++) {
    unsigned si=0, vagas=u==5 ? 1 : 2, inicio=total;
    while (si<BRREG_STATES && st->regs[si]!=ufs[u]) si++;
    if (si==BRREG_STATES) return 0;
    for (unsigned j=0; j<st->counts[si] && total-inicio<vagas; j++) {
      uint32_t id=st->ids[si][j];
      if (br_verde_disponivel(id,excluidos,ne,inscritos,total,conferir_registro))
        inscritos[total++]=id;
    }
    if (total-inicio!=vagas) return 0;
  }
  for (unsigned j=0; j<nr && !extra; j++)
    if (br_verde_disponivel(rnc[j],excluidos,ne,inscritos,total,conferir_registro)) extra=rnc[j];
  if (!extra) return 0;
  /* No pote 1 entram os dois mais bem ranqueados da UF líder entre os três classificados. */
  uint32_t lider[]={inscritos[0],inscritos[1],extra};
  unsigned pos[]={nr,nr,nr};
  for (unsigned i=0; i<3; i++)
    for (unsigned j=0; j<nr; j++)
      if (lider[i]==rnc[j]) { pos[i]=j; break; }
  for (unsigned i=1; i<3; i++)
    for (unsigned j=i; j && pos[j]<pos[j-1]; j--) {
      unsigned p=pos[j]; pos[j]=pos[j-1]; pos[j-1]=p;
      uint32_t c=lider[j]; lider[j]=lider[j-1]; lider[j-1]=c;
    }
  inscritos[0]=lider[0]; inscritos[1]=lider[1]; inscritos[11]=lider[2];
  /* As cinco duplas estaduais e a dupla avulsa (UF 6 e vaga RNC) nunca se encontram no grupo. */
  for (unsigned pote=0; pote<3; pote++) {
    unsigned ordem=br_verde_sorteio(semente)&1u;
    for (unsigned pos=0; pos<2; pos++) {
      unsigned indice=pote*4+2*(pos^ordem), lado=br_verde_sorteio(semente)&1u;
      grupos[0][pote*2+pos]=inscritos[indice+lado];
      grupos[1][pote*2+pos]=inscritos[indice+1-lado];
    }
  }
  return 1;
}

static uint64_t brcup_hash(uint64_t h, uint32_t value)
{
  return (h ^ value) * UINT64_C(1099511628211);
}
static uint64_t brreg_states_digest(const brreg_states_t* s)
{
  uint64_t v = brcup_hash(s->pyramid, s->year);
  for (unsigned i = 0; i < BRREG_STATES; i++) {
    v = brcup_hash(brcup_hash(v, s->regs[i]), s->counts[i]);
    for (unsigned j = 0; j < s->counts[i] && j < BRREG_STATE_MAX; j++)
      v = brcup_hash(v, s->ids[i][j]);
  }
  return v;
}

/* Caller supplies two ordered sets of six state keys and their leading-state rankings.
   Commit only a complete draw. The offline caller supplies already registered entrants. */
static int verde_draw(const brreg_states_t *st, const uint16_t states[12],
                      const uint32_t *north, unsigned nn, const uint32_t *west, unsigned nw,
                      const uint32_t *excluded, unsigned ne, uint32_t out[4][BRREG_GROUP_SIZE])
{
  if (!st || !states || !north || !west || !out || (ne && !excluded)) return 0;
  for (unsigned i=0; i<BRREG_STATES; i++)
    if (st->counts[i]>BRREG_STATE_MAX) return 0;
  for (unsigned i=0; i<12; i++) {
    if (!states[i]) return 0;
    for (unsigned j=0; j<i; j++) if (states[i]==states[j]) return 0;
  }
  uint64_t hash=brreg_states_digest(st);
  uint32_t seed=(uint32_t)(hash^(hash>>32));
  if (!seed) seed=1;
  uint32_t draw[4][BRREG_GROUP_SIZE]={{0}}, seen[24];
  if (!br_verde_bloco(st,states,north,nn,excluded,ne,0,&seed,draw) ||
      !br_verde_bloco(st,states+6,west,nw,excluded,ne,0,&seed,draw+2)) return 0;
  for (unsigned i=0; i<24; i++) {
    uint32_t id=draw[i/6][i%6];
    if (brcup_has(seen,i,id)) return 0;
    seen[i]=id;
  }
  memcpy(out,draw,sizeof draw);
  return 1;
}
