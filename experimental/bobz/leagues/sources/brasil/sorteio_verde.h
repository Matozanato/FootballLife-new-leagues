/* REC e sorteio de 2026. RNF e RNC são as referências da abertura até nova publicação. */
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

static int br_verde_renovar(const brreg_states_t* st, const uint32_t* excluidos, unsigned ne,
                            int conferir_registro, uint32_t grupos[4][BRREG_GROUP_SIZE])
{
  static const uint16_t norte[]={1001,1005,1004,992,1013,1006};
  static const uint16_t centro_oeste[]={997,1000,1002,998,1016,1008};
  static const uint32_t para[]={73413,5145,76498,76500,76550,76555,76831};
  /* Iporá (122º no RNC de 2026) não tem Team ID na candidata. */
  static const uint32_t goias[]={2451,1933,2468,76471,73399,76478,76531,76446,76752,76912,76971};
  uint64_t hash=brreg_states_digest(st);
  uint32_t semente=(uint32_t)(hash^(hash>>32));
  if (!semente) semente=1;
  return br_verde_bloco(st,norte,para,sizeof para/sizeof *para,excluidos,ne,conferir_registro,&semente,grupos)
      && br_verde_bloco(st,centro_oeste,goias,sizeof goias/sizeof *goias,excluidos,ne,conferir_registro,
                        &semente,grupos+2);
}
