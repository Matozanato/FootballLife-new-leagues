/* Reserva de bancada. As duas faixas conservam a distância nativa de 1024. */
#ifndef MEGAPACK_REGULAMENTOS_H
#define MEGAPACK_REGULAMENTOS_H

#define FL27_LAST_CUP (62u * 1024u)
#define FL27_EXT_FIRST (61u * 1024u + 512u)
#define FL27_EXT_COUNT 128u
#define FL27_EXT_EXTRA 63232u
#define FL27_REG_SLOTS (1024u + 62u + 4u * FL27_EXT_COUNT)

static int fl27_new_league(unsigned reg)
{
  return (reg < FL27_LAST_CUP && (reg & 2047u) == 1024u) ||
         (reg >= FL27_EXT_FIRST && reg < FL27_EXT_FIRST + FL27_EXT_COUNT) ||
         (reg >= FL27_EXT_EXTRA && reg < FL27_EXT_EXTRA + FL27_EXT_COUNT);
}

static int fl27_new_cup(unsigned reg)
{
  return (reg && reg <= FL27_LAST_CUP && !(reg & 2047u)) ||
         (reg >= FL27_EXT_FIRST + 1024u && reg < FL27_EXT_FIRST + 1024u + FL27_EXT_COUNT) ||
         (reg >= FL27_EXT_EXTRA + 1024u && reg < FL27_EXT_EXTRA + 1024u + FL27_EXT_COUNT);
}

static unsigned fl27_reg_slot(unsigned reg)
{
  if (reg < 1024u) return reg;
  if (reg <= FL27_LAST_CUP && !(reg & 1023u)) return 1023u + (reg >> 10);
  if (reg >= FL27_EXT_EXTRA && reg < FL27_EXT_EXTRA + FL27_EXT_COUNT)
    return 1086u + 2u*FL27_EXT_COUNT + reg - FL27_EXT_EXTRA;
  if (reg >= FL27_EXT_EXTRA + 1024u && reg < FL27_EXT_EXTRA + 1024u + FL27_EXT_COUNT)
    return 1086u + 3u*FL27_EXT_COUNT + reg - FL27_EXT_EXTRA - 1024u;
  if (fl27_new_league(reg)) return 1086u + reg - FL27_EXT_FIRST;
  if (fl27_new_cup(reg)) return 1086u + FL27_EXT_COUNT + reg - (FL27_EXT_FIRST + 1024u);
  return FL27_REG_SLOTS;
}

#endif
