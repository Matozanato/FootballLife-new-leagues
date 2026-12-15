/* FL27 Brasil: two adjacent null-parent encodings per independent competition. */
#ifndef MEGAPACK_REGULAMENTOS_H
#define MEGAPACK_REGULAMENTOS_H

#define FL27_LAST_CUP (62u * 1024u)
#define FL27_REG_SLOTS (1024u + 62u)

static int fl27_new_league(unsigned reg)
{
  return reg < FL27_LAST_CUP && (reg & 2047u) == 1024u;
}

static int fl27_new_cup(unsigned reg)
{
  return reg && reg <= FL27_LAST_CUP && !(reg & 2047u);
}

static unsigned fl27_reg_slot(unsigned reg)
{
  if (reg < 1024u) return reg;
  if (reg <= FL27_LAST_CUP && !(reg & 1023u)) return 1023u + (reg >> 10);
  return FL27_REG_SLOTS;
}

#endif
