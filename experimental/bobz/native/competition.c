/* BobZ96 native rules extracted from the FL Mod Studio extension. */
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#if defined(_MSC_VER) && !defined(__clang__)
#include <intrin.h>
static unsigned first_bit(uint32_t n) {
  unsigned long bit;
  _BitScanForward(&bit, n);
  return (unsigned)bit;
}
#define __builtin_ctz first_bit
#endif
#include "brasil_qualificacao.h"
#include "brasil_copa.h"
#include "brasil_grid.h"
#include "brasil_regional.h"
#include "brasil_engine.h"
#include "copa_peru_sorteio.h"
