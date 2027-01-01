/* 2026: a classificação usa pontos nos 90 minutos e pênaltis em caso de igualdade. */
#define PE_LAMBAYEQUE_PONTOS
#define PE_LAMB_LIGA 63063
#define PE_LAMB_CHAVE 64087

static int pe_lamb_resultado(const uint32_t* slot,uint32_t* vencedor)
{
  const uint16_t* ids=(const uint16_t*)(slot+2);
  const unsigned char* ida=ko_match(ids[0]);
  const unsigned char* volta=ids[1]==0xffff?NULL:ko_match(ids[1]);
  if (!ida || !volta || !(ida[7]&0x40) || !(volta[7]&0x40)) return 0;
  uint32_t a=*(const uint32_t*)(ida+0x14),b=*(const uint32_t*)(ida+0x18);
  if (!same_club(a,slot[0]) || !same_club(b,slot[1]) ||
      !same_club(a,*(const uint32_t*)(volta+0x18)) ||
      !same_club(b,*(const uint32_t*)(volta+0x14))) return 0;
  int x=ida[0x1c]-ida[0x1f],y=volta[0x1f]-volta[0x1c];
  int dif=(x>0)-(x<0)+(y>0)-(y<0);
  if (!dif) dif=volta[0x21]-volta[0x1e];
  if (!dif) return 0;
  *vencedor=canon_club(dif>0?a:b);
  return 1;
}
